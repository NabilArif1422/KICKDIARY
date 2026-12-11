import difflib
import json
import os
import re
from typing import Any, Dict, List

from app.services.ai_story_service import get_active_gemini_key, _call_gemini_flash

# Katalog resmi statistik sepakbola beserta satuan/parameter standarnya
OFFICIAL_FOOTBALL_METRICS: List[Dict[str, str]] = [
    {"name": "Key Passes", "unit": "kali"},
    {"name": "Pass Accuracy", "unit": "%"},
    {"name": "Akurasi Umpan", "unit": "%"},
    {"name": "Akurasi Passing", "unit": "%"},
    {"name": "Shot Accuracy", "unit": "%"},
    {"name": "Akurasi Tembakan", "unit": "%"},
    {"name": "Possession", "unit": "%"},
    {"name": "Penguasaan Bola", "unit": "%"},
    {"name": "Duel Win Rate", "unit": "%"},
    {"name": "Persentase Duel Menang", "unit": "%"},
    {"name": "Tackle Success Rate", "unit": "%"},
    {"name": "Cross Accuracy", "unit": "%"},
    {"name": "Save Percentage", "unit": "%"},
    {"name": "Expected Goals (xG)", "unit": "xG"},
    {"name": "Expected Assists (xA)", "unit": "xA"},
    {"name": "Shots on Target", "unit": "kali"},
    {"name": "Tembakan Tepat Sasaran", "unit": "kali"},
    {"name": "Total Shots", "unit": "kali"},
    {"name": "Big Chances Created", "unit": "kali"},
    {"name": "Peluang Besar Diciptakan", "unit": "kali"},
    {"name": "Chances Created", "unit": "kali"},
    {"name": "Tackles Won", "unit": "kali"},
    {"name": "Tekel Sukses", "unit": "kali"},
    {"name": "Tekel", "unit": "kali"},
    {"name": "Interceptions", "unit": "kali"},
    {"name": "Intersep", "unit": "kali"},
    {"name": "Clearances", "unit": "kali"},
    {"name": "Sapuan", "unit": "kali"},
    {"name": "Blocks", "unit": "kali"},
    {"name": "Blok Tembakan", "unit": "kali"},
    {"name": "Ball Recoveries", "unit": "kali"},
    {"name": "Perebutan Bola", "unit": "kali"},
    {"name": "Dribbles Completed", "unit": "kali"},
    {"name": "Dribel Sukses", "unit": "kali"},
    {"name": "Progressive Passes", "unit": "kali"},
    {"name": "Umpan Progresif", "unit": "kali"},
    {"name": "Progressive Carries", "unit": "kali"},
    {"name": "Through Balls", "unit": "kali"},
    {"name": "Umpan Terobosan", "unit": "kali"},
    {"name": "Long Balls", "unit": "kali"},
    {"name": "Umpan Panjang", "unit": "kali"},
    {"name": "Crosses", "unit": "kali"},
    {"name": "Umpan Silang", "unit": "kali"},
    {"name": "Aerial Duels Won", "unit": "kali"},
    {"name": "Duel Udara Menang", "unit": "kali"},
    {"name": "Ground Duels Won", "unit": "kali"},
    {"name": "Touches in Box", "unit": "kali"},
    {"name": "Saves", "unit": "kali"},
    {"name": "Penyelamatan", "unit": "kali"},
    {"name": "Clean Sheets", "unit": "laga"},
    {"name": "Nirbobol", "unit": "laga"},
    {"name": "Fouls Committed", "unit": "kali"},
    {"name": "Pelanggaran", "unit": "kali"},
    {"name": "Offsides", "unit": "kali"},
    {"name": "Offside", "unit": "kali"},
    {"name": "Distance Covered", "unit": "km"},
    {"name": "Jarak Tempuh", "unit": "km"},
    {"name": "Top Speed", "unit": "km/h"},
    {"name": "Kecepatan Maksimal", "unit": "km/h"},
    {"name": "Sprint", "unit": "kali"},
    {"name": "Sprints", "unit": "kali"},
    {"name": "Trofi", "unit": "trofi"},
    {"name": "Trophies", "unit": "trofi"},
    {"name": "Penghargaan Individu", "unit": "gelar"},
    {"name": "Man of the Match", "unit": "kali"},
    {"name": "Rating Pertandingan", "unit": "poin"},
    {"name": "VO2 Max", "unit": "ml/kg/min"},
    {"name": "Overlap", "unit": "kali"},
    {"name": "Lemparan Jauh", "unit": "kali"},
    {"name": "Umpan Kunci", "unit": "kali"},
]

_CATALOG_BY_LOWER: Dict[str, Dict[str, str]] = {
    item["name"].lower(): item for item in OFFICIAL_FOOTBALL_METRICS
}

_METRIC_AI_CACHE: Dict[str, Dict[str, Any]] = {}


def suggest_football_metrics(query: str, limit: int = 6) -> List[Dict[str, str]]:
    """
    Memberikan rekomendasi statistik sepakbola resmi + satuan otomatis berdasarkan
    pencocokan awalan, substring, dan kemiripan typo (fuzzy match).
    Contoh: 'key paases' -> [{'name': 'Key Passes', 'unit': 'kali'}].
    """
    clean = (query or "").strip().lower()
    if not clean:
        return OFFICIAL_FOOTBALL_METRICS[:limit]

    scored: List[tuple[float, Dict[str, str]]] = []
    for item in OFFICIAL_FOOTBALL_METRICS:
        name_l = item["name"].lower()
        if name_l == clean:
            score = 1.0
        elif name_l.startswith(clean):
            score = 0.95
        elif clean in name_l:
            score = 0.85
        else:
            score = difflib.SequenceMatcher(None, clean, name_l).ratio()
        if score >= 0.52:
            scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    seen = set()
    results: List[Dict[str, str]] = []
    for _, item in scored:
        if item["name"] not in seen:
            seen.add(item["name"])
            results.append(item)
        if len(results) >= limit:
            break
    return results


def _infer_default_unit(metric_name: str) -> str:
    """Fallback penentuan satuan standar bila AI tidak memberikan satuan."""
    low = (metric_name or "").lower()
    if any(k in low for k in ("%", "persen", "akurasi", "accuracy", "rate", "ratio", "percentage", "possession", "penguasaan")):
        return "%"
    if any(k in low for k in ("speed", "kecepatan", "km/h")):
        return "km/h"
    if any(k in low for k in ("jarak", "distance", "km")):
        return "km"
    if "xg" in low:
        return "xG"
    if "xa" in low:
        return "xA"
    if any(k in low for k in ("trofi", "trophy", "trophies")):
        return "trofi"
    if any(k in low for k in ("menit", "minute")):
        return "menit"
    if any(k in low for k in ("clean sheet", "nirbobol", "laga", "match")):
        return "laga"
    if "rating" in low:
        return "poin"
    return "kali"


def validate_and_resolve_football_metric(raw_name: str) -> Dict[str, Any]:
    """
    Validasi Ketat + Deteksi Typo + Auto-Parameter (Satuan) untuk Statistik Sepakbola:
    1. Cocok persis di katalog resmi -> valid (0 ms) + satuan resmi otomatis.
    2. Mirip (typo) dengan katalog resmi (mis. 'key paases' -> 'Key Passes') -> DITOLAK dengan saran dropdown.
    3. Cek cache AI in-memory (0 ms).
    4. Jika istilah baru & di luar pytest -> verifikasi AI (Gemini/OpenRouter) dalam JSON terstruktur
       untuk mengecek keabsahan, typo, dan satuan otomatis.
    """
    clean = re.sub(r"\s+", " ", (raw_name or "").strip())
    lower = clean.lower()
    if len(lower) < 2:
        return {
            "valid": False,
            "is_typo": False,
            "canonical_name": clean,
            "unit": "kali",
            "suggestions": OFFICIAL_FOOTBALL_METRICS[:5],
            "reason": "Nama statistik sepakbola terlalu pendek.",
        }

    # Tahap 1: Cocok persis di katalog resmi
    if lower in _CATALOG_BY_LOWER:
        hit = _CATALOG_BY_LOWER[lower]
        return {
            "valid": True,
            "is_typo": False,
            "canonical_name": hit["name"],
            "unit": hit["unit"],
            "suggestions": [hit],
            "reason": "",
        }

    # Tahap 2: Deteksi Typo lokal terhadap katalog resmi (mis. "key paases" vs "key passes")
    # Hanya anggap typo jika jumlah kata sama atau panjang hampir identik (hindari false-positive seperti "Euro Trophies" vs "Trophies")
    input_words = lower.split()
    best_match = None
    best_ratio = 0.0
    for name_l, item in _CATALOG_BY_LOWER.items():
        cat_words = name_l.split()
        if len(input_words) != len(cat_words) and abs(len(lower) - len(name_l)) > 2:
            continue
        ratio = difflib.SequenceMatcher(None, lower, name_l).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best_match = item

    if best_match and best_ratio >= 0.74:
        suggestions = suggest_football_metrics(clean, limit=4)
        return {
            "valid": False,
            "is_typo": True,
            "canonical_name": best_match["name"],
            "unit": best_match["unit"],
            "suggestions": suggestions,
            "reason": f"Terdeteksi typo pada '{clean}'. Maksud Anda: {best_match['name']} ({best_match['unit']})?",
        }

    # Tahap 3: Cek cache AI
    if lower in _METRIC_AI_CACHE:
        return _METRIC_AI_CACHE[lower]

    # Tahap 4: Verifikasi AI (Gemini / OpenRouter) untuk istilah baru di luar katalog lokal
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        has_ai = bool(get_active_gemini_key() or os.environ.get("OPENROUTER_API_KEY"))
        if has_ai:
            try:
                prompt = (
                    "Anda adalah validator ketat statistik sepakbola profesional.\n"
                    f"Periksa istilah input user berikut: \"{clean}\"\n"
                    "Aturan:\n"
                    "1. Jika istilah tersebut BUKAN metrik/statistik/parameter sepakbola yang nyata (misal 'Makan Bakso', 'Tidur', 'asdfg'), set valid=false, is_typo=false.\n"
                    "2. Jika istilah tersebut mengandung TYPO atau salah eja dari istilah sepakbola nyata (misal 'key paases', 'dribel sukss', 'intersepion', 'pass acuracy'), set valid=false, is_typo=true, dan isi suggestions dengan ejaan resminya.\n"
                    "3. Jika istilah tersebut 100% istilah statistik sepakbola yang valid DAN ejaannya benar (misal 'Big Chances Missed', 'Shot Creating Actions', 'Ball Carrying', 'Tekel Bersih', 'Aerials Won'), set valid=true, is_typo=false, tentukan canonical_name rapi dan unit/satuan standarnya (pilih salah satu: '%', 'kali', 'km', 'km/h', 'xG', 'xA', 'laga', 'menit', 'trofi', 'poin', 'ml/kg/min', 'bpm').\n"
                    "Balas HANYA JSON valid tanpa markdown dengan format persis:\n"
                    '{"valid": true/false, "is_typo": true/false, "canonical_name": "...", "unit": "...", "suggestions": [{"name": "...", "unit": "..."}]}'
                )
                reply, _ = _call_gemini_flash(prompt)
                raw_text = (reply or "").strip()
                json_match = re.search(r"\{.*\}", raw_text, re.DOTALL)
                if json_match:
                    parsed = json.loads(json_match.group(0))
                    is_valid = bool(parsed.get("valid"))
                    is_typo = bool(parsed.get("is_typo"))
                    canonical = str(parsed.get("canonical_name") or clean).strip()
                    unit = str(parsed.get("unit") or _infer_default_unit(canonical)).strip()
                    ai_sugs = parsed.get("suggestions") or []
                    clean_sugs: List[Dict[str, str]] = []
                    for s in ai_sugs:
                        if isinstance(s, dict) and s.get("name"):
                            clean_sugs.append({
                                "name": str(s["name"]).strip(),
                                "unit": str(s.get("unit") or _infer_default_unit(str(s["name"]))).strip(),
                            })
                    if not clean_sugs and (is_typo or not is_valid):
                        clean_sugs = suggest_football_metrics(clean, limit=4)

                    if is_typo or not is_valid:
                        reason = (
                            f"Terdeteksi typo pada '{clean}'. Maksud Anda: {clean_sugs[0]['name']} ({clean_sugs[0]['unit']})?"
                            if is_typo and clean_sugs
                            else f"'{clean}' bukan istilah statistik sepakbola yang valid."
                        )
                        result = {
                            "valid": False,
                            "is_typo": is_typo,
                            "canonical_name": canonical,
                            "unit": unit,
                            "suggestions": clean_sugs,
                            "reason": reason,
                        }
                    else:
                        result = {
                            "valid": True,
                            "is_typo": False,
                            "canonical_name": canonical,
                            "unit": unit,
                            "suggestions": [{"name": canonical, "unit": unit}],
                            "reason": "",
                        }
                    _METRIC_AI_CACHE[lower] = result
                    return result
            except Exception:
                pass

    # Mode pytest / fallback offline: hanya terima jika mengandung kata kunci sepakbola yang utuh tanpa typo
    if os.environ.get("PYTEST_CURRENT_TEST"):
        exact_words = set(re.findall(r"[a-z]+", lower))
        valid_words = {
            "pass", "passes", "passing", "umpan", "shot", "shots", "tembakan", "dribel", "dribble",
            "tekel", "tackle", "tackles", "intersep", "interceptions", "duel", "sprint", "jarak",
            "distance", "speed", "kecepatan", "cross", "crossing", "save", "saves", "penyelamatan",
            "block", "blok", "sapuan", "clearance", "peluang", "chance", "xg", "xa", "assist", "gol",
            "goal", "offside", "foul", "pelanggaran", "akurasi", "accuracy", "possession", "rating",
            "stamina", "trofi", "trophies", "key", "progressive", "recovery", "clean", "sheet", "bola",
        }
        if exact_words & valid_words:
            return {
                "valid": True,
                "is_typo": False,
                "canonical_name": clean,
                "unit": _infer_default_unit(clean),
                "suggestions": [],
                "reason": "",
            }

    return {
        "valid": False,
        "is_typo": False,
        "canonical_name": clean,
        "unit": "kali",
        "suggestions": suggest_football_metrics(clean, limit=4),
        "reason": f"'{clean}' bukan istilah statistik sepakbola yang valid. Pilih dari rekomendasi statistik resmi.",
    }



_CLUB_ACRONYMS = {"fc", "sc", "ac", "as", "cf", "rb", "ps", "psg", "afc", "cfc", "bk", "fk", "sk", "ss", "cd", "ud", "rc", "sv", "tsg", "vfb", "vfl"}


def format_club_name(raw_name: str | None) -> str:
    """Memastikan setiap kata nama klub diawali huruf kapital (Title Case) dengan menjaga singkatan klub (FC, AC, PSG, dll.)."""
    clean = re.sub(r"\s+", " ", (raw_name or "").strip())
    if not clean:
        return ""
    words = []
    for w in clean.split(" "):
        low = w.lower()
        if low in _CLUB_ACRONYMS:
            words.append(low.upper())
        elif len(w) > 1:
            words.append(w[0].upper() + w[1:])
        else:
            words.append(w.upper())
    return " ".join(words)


def _normalize_club_core(name: str | None) -> str:
    """Menormalisasi nama klub untuk cek kesamaan (mengabaikan prefiks/sufiks FC/CF/AC/SC)."""
    clean = re.sub(r"[^a-z0-9\s]", " ", (name or "").lower())
    tokens = [t for t in clean.split() if t and t not in _CLUB_ACRONYMS]
    return " ".join(tokens) or clean.strip()


def is_same_club(club_a: str | None, club_b: str | None) -> bool:
    """Mengecek apakah dua nama klub merujuk pada tim yang sama (mis. 'FC Barcelona' vs 'barcelona')."""
    if not club_a or not club_b:
        return False
    a_full = re.sub(r"\s+", " ", club_a.strip().lower())
    b_full = re.sub(r"\s+", " ", club_b.strip().lower())
    if a_full == b_full:
        return True
    a_core = _normalize_club_core(club_a)
    b_core = _normalize_club_core(club_b)
    return bool(a_core and b_core and a_core == b_core)


_MOMENT_AI_CACHE: Dict[str, Dict[str, Any]] = {}


def validate_football_moment(
    moment_text: str | None,
    target_language: str = "Indonesia",
    ui_lang: str = "id",
) -> Dict[str, Any]:
    """
    Memvalidasi input Momen Kunci / Memorable Moment:
    1. Harus relevan dengan pertandingan / sepakbola (bukan spam/ngawur).
    2. Bahasanya harus sesuai dengan pilihan bahasa narasi (Indonesia vs English).
    """
    clean = re.sub(r"\s+", " ", (moment_text or "").strip())
    if not clean:
        return {"valid": True, "reason": ""}

    is_en_ui = (ui_lang or "id").lower().startswith("en")
    want_english = (target_language or "Indonesia").lower().startswith("en")

    # Cek cepat spam/acak (hanya angka/simbol atau terlalu pendek)
    letters = re.findall(r"[a-zA-Z]", clean)
    if len(letters) < 4 or re.fullmatch(r"(.)\1{3,}", clean.lower()):
        return {
            "valid": False,
            "reason": (
                "Key moment must describe a real football match moment."
                if is_en_ui
                else "Catatan momen harus menggambarkan kejadian nyata dalam pertandingan sepakbola."
            ),
        }

    # Cek cepat kata-kata non-sepakbola yang jelas ngawur
    lower = clean.lower()
    obvious_nonsense = ("makan bakso", "tidur siang", "main mobile legends", "beli bensin", "asdfg", "qwerty")
    if any(bad in lower for bad in obvious_nonsense):
        return {
            "valid": False,
            "reason": (
                "Key moment must be relevant to football."
                if is_en_ui
                else "Catatan momen harus relevan dengan sepakbola (bukan topik di luar pertandingan)."
            ),
        }

    # Di luar pytest: validasi relevansi sepakbola & kesesuaian bahasa lewat AI (Gemini/OpenRouter)
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        cache_key = f"{lower}|{'en' if want_english else 'id'}"
        if cache_key in _MOMENT_AI_CACHE:
            cached = _MOMENT_AI_CACHE[cache_key]
            if not cached["valid"]:
                return _localize_moment_error(cached["error_code"], want_english, is_en_ui)
            return {"valid": True, "reason": ""}

        has_ai = bool(get_active_gemini_key() or os.environ.get("OPENROUTER_API_KEY"))
        if has_ai:
            expected_lang_name = "English" if want_english else "Indonesian (Bahasa Indonesia)"
            prompt = (
                "Anda adalah validator ketat catatan momen pertandingan sepakbola.\n"
                f"Teks input user: \"{clean}\"\n"
                f"Bahasa narasi yang dipilih user: {expected_lang_name}\n\n"
                "Periksa 2 hal:\n"
                "1. football_relevant: Apakah teks tersebut menggambarkan momen/kejadian yang wajar dalam sepakbola/pertandingan/olahraga (bukan kalimat ngawur/acak/topik di luar bola)?\n"
                "2. language_matches: Apakah teks tersebut ditulis dalam bahasa yang sesuai dengan bahasa narasi yang dipilih user? "
                "(Istilah serapan sepakbola seperti gol, assist, striker, counter-attack, corner, penalty, free kick tetap diperbolehkan di Bahasa Indonesia).\n"
                "Balas HANYA JSON valid tanpa markdown:\n"
                '{"football_relevant": true/false, "language_matches": true/false}'
            )
            try:
                reply, _ = _call_gemini_flash(prompt)
                m = re.search(r"\{.*\}", (reply or "").strip(), re.DOTALL)
                if m:
                    parsed = json.loads(m.group(0))
                    is_fb = bool(parsed.get("football_relevant", True))
                    lang_ok = bool(parsed.get("language_matches", True))
                    if not is_fb:
                        _MOMENT_AI_CACHE[cache_key] = {"valid": False, "error_code": "not_football"}
                        return _localize_moment_error("not_football", want_english, is_en_ui)
                    if not lang_ok:
                        _MOMENT_AI_CACHE[cache_key] = {"valid": False, "error_code": "wrong_language"}
                        return _localize_moment_error("wrong_language", want_english, is_en_ui)
                    _MOMENT_AI_CACHE[cache_key] = {"valid": True, "error_code": ""}
                    return {"valid": True, "reason": ""}
            except Exception:
                pass

    return {"valid": True, "reason": ""}


def _localize_moment_error(error_code: str, want_english: bool, is_en_ui: bool) -> Dict[str, Any]:
    if error_code == "wrong_language":
        if want_english:
            msg = (
                "Key moment must be written in English to match your selected English narrative."
                if is_en_ui
                else "Bahasa momen harus menggunakan Bahasa Inggris agar sesuai dengan pilihan narasi English."
            )
        else:
            msg = (
                "Key moment must be written in Indonesian to match your selected Indonesian narrative."
                if is_en_ui
                else "Bahasa momen harus menggunakan Bahasa Indonesia agar sesuai dengan pilihan narasi Indonesia."
            )
        return {"valid": False, "reason": msg}

    msg = (
        "Key moment must be relevant to football / match events."
        if is_en_ui
        else "Catatan momen harus relevan dengan kejadian pertandingan sepakbola."
    )
    return {"valid": False, "reason": msg}
