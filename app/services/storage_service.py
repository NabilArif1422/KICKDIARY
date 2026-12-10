import hashlib
import os
import time
from typing import Optional
import httpx

from app.config import settings


def _get_cloudinary_creds() -> tuple[str, str, str]:
    cloud = (settings.CLOUDINARY_CLOUD_NAME or os.environ.get("CLOUDINARY_CLOUD_NAME") or "").strip()
    api_key = (settings.CLOUDINARY_API_KEY or os.environ.get("CLOUDINARY_API_KEY") or "").strip()
    api_secret = (settings.CLOUDINARY_API_SECRET or os.environ.get("CLOUDINARY_API_SECRET") or "").strip()
    return cloud, api_key, api_secret


def is_cloudinary_configured() -> bool:
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    cloud, api_key, api_secret = _get_cloudinary_creds()
    return bool(cloud and api_key and api_secret)


def _sign_cloudinary(params: dict[str, str], api_secret: str) -> str:
    to_sign = "&".join(f"{k}={params[k]}" for k in sorted(params.keys())) + api_secret
    return hashlib.sha1(to_sign.encode("utf-8")).hexdigest()


def upload_image_data_uri_to_cloudinary(data_uri: str, folder: str = "kickdiary/profiles") -> Optional[str]:
    """
    Mengunggah foto profil (data:image/... base64) ke Cloudinary dan mengembalikan secure_url HTTPS.
    Mengembalikan None jika Cloudinary tidak dikonfigurasi atau terjadi gangguan jaringan.
    """
    if not is_cloudinary_configured():
        return None
    cloud, api_key, api_secret = _get_cloudinary_creds()
    timestamp = str(int(time.time()))
    sig = _sign_cloudinary({"folder": folder, "timestamp": timestamp}, api_secret)

    try:
        url = f"https://api.cloudinary.com/v1_1/{cloud}/image/upload"
        resp = httpx.post(
            url,
            data={
                "file": data_uri,
                "folder": folder,
                "timestamp": timestamp,
                "api_key": api_key,
                "signature": sig,
            },
            timeout=20.0,
        )
        if 200 <= resp.status_code < 300:
            return resp.json().get("secure_url")
    except Exception as e:
        print(f"[CLOUDINARY IMAGE UPLOAD ERROR] {e}")
    return None


def upload_raw_bytes_to_cloudinary(
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    folder: str = "kickdiary/pdfs",
) -> Optional[str]:
    """
    Mengunggah file mentah (PDF hasil UC-024 atau HTML statis UC-025) ke Cloudinary (resource_type=raw)
    dan mengembalikan secure_url HTTPS.
    """
    if not is_cloudinary_configured():
        return None
    cloud, api_key, api_secret = _get_cloudinary_creds()
    timestamp = str(int(time.time()))
    public_id = filename.rsplit(".", 1)[0]
    sig_params = {
        "folder": folder,
        "overwrite": "true",
        "public_id": public_id,
        "timestamp": timestamp,
    }
    sig = _sign_cloudinary(sig_params, api_secret)

    try:
        url = f"https://api.cloudinary.com/v1_1/{cloud}/raw/upload"
        resp = httpx.post(
            url,
            data={
                **sig_params,
                "api_key": api_key,
                "signature": sig,
            },
            files={"file": (filename, file_bytes, mime_type)},
            timeout=20.0,
        )
        if 200 <= resp.status_code < 300:
            return resp.json().get("secure_url")
    except Exception as e:
        print(f"[CLOUDINARY RAW UPLOAD ERROR] {e}")
    return None
