from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from datetime import datetime, time, timedelta

from app.database import get_db
from app.models import User, ActivityLog
from app.schemas import AdminUserResponse, AdminActivityLogResponse
from app.security import get_current_admin

router = APIRouter(prefix="/api/admin", tags=["Admin & Monitoring"])


# ==============================================================================
# UC-026: MELIHAT DAFTAR USER (SRS Hal. 45, FR-022, NFR-004)
# ==============================================================================

@router.get("/users", response_model=List[AdminUserResponse])
def get_user_list(
    tier: Optional[str] = Query(None, description="Filter berdasarkan tier (Free, Premium, Tim)"),
    search: Optional[str] = Query(None, description="Cari berdasarkan nama atau email"),
    role: Optional[str] = Query(None, description="Filter berdasarkan role (User, Admin)"),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    UC-026 Melihat Daftar User (Khusus Admin).
    
    Alur Normal:
    1. Admin mengakses menu Manajemen User.
    2. Sistem memuat seluruh pengguna yang terdaftar di database.
    3. Menampilkan informasi akun lengkap (Email, Nama, Role, Tier, Status, Tanggal Dibuat).
    
    Alur Alternatif 4.1a:
    - Filter berdasarkan Tier (Free/Premium/Tim) atau pencarian Nama/Email.
    
    Keamanan (NFR-004):
    - Wajib memiliki role == 'Admin'. Jika User biasa mengakses, kembalikan HTTP 403 Forbidden.
    """
    query = db.query(User)

    # Filter Tier jika diberikan (Alur Alternatif 4.1a)
    if tier:
        query = query.filter(User.tier.ilike(tier.strip()))

    # Filter Role jika diberikan
    if role:
        query = query.filter(User.role.ilike(role.strip()))

    # Pencarian Nama / Email (Alur Alternatif 4.1a)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(or_(User.full_name.ilike(term), User.email.ilike(term)))

    users = query.order_by(User.id.asc()).all()
    return users


# ==============================================================================
# UC-027: MELIHAT LOG AKTIVITAS SISTEM (SRS Hal. 46, FR-022, NFR-004, NFR-013, NFR-015)
# ==============================================================================

@router.get("/logs", response_model=List[AdminActivityLogResponse])
def get_activity_logs(
    activity_type: Optional[str] = Query(None, description="Filter berdasarkan tipe aktivitas (REGISTER, LOGIN, LOGOUT, GENERATE_STORY, SHARE_STORY, dll.)"),
    date: Optional[str] = Query(None, description="Filter tanggal aktivitas (format YYYY-MM-DD)"),
    search: Optional[str] = Query(None, description="Pencarian kata kunci pada deskripsi log"),
    limit: int = Query(100, ge=1, le=1000, description="Batas maksimal baris log yang ditampilkan"),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    UC-027 Melihat Log Aktivitas Sistem (Khusus Admin).
    
    Alur Normal:
    1. Admin mengakses menu Log Aktivitas.
    2. Sistem mengambil data log aktivitas sistem dari database secara kronologis.
    3. Menampilkan riwayat aksi pengguna secara transparan (Timestamp, User, Aktivitas, Deskripsi).
    
    Alur Alternatif 4.1a:
    - Filter berdasarkan Tipe Aktivitas atau Tanggal spesifik.
    
    Integritas Audit (NFR-013, NFR-015):
    - Bersifat Read-Only (tidak ada endpoint penghapusan log aktivitas).
    """
    query = db.query(ActivityLog)

    # Filter berdasarkan Tipe Aktivitas (Alur Alternatif 4.1a)
    if activity_type and activity_type.strip():
        query = query.filter(ActivityLog.activity_type.ilike(activity_type.strip()))

    # Filter berdasarkan Tanggal YYYY-MM-DD (Alur Alternatif 4.1a)
    if date and date.strip():
        try:
            target_date = datetime.strptime(date.strip(), "%Y-%m-%d").date()
            start_datetime = datetime.combine(target_date, time.min)
            end_datetime = datetime.combine(target_date, time.max)
            query = query.filter(ActivityLog.timestamp >= start_datetime, ActivityLog.timestamp <= end_datetime)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Format parameter date tidak valid. Gunakan format YYYY-MM-DD (contoh: 2026-11-15)."
            )

    # Pencarian kata kunci deskripsi
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(ActivityLog.description.ilike(term))

    # Urutkan secara kronologis terbalik (paling baru terlebih dahulu)
    logs = query.order_by(ActivityLog.timestamp.desc()).limit(limit).all()

    # Bentuk respons dengan detail identitas user
    response_items = []
    for item in logs:
        user_email = item.user.email if item.user else None
        user_name = item.user.full_name if item.user else None
        response_items.append(
            AdminActivityLogResponse(
                id=item.id,
                user_id=item.user_id,
                user_email=user_email,
                user_name=user_name,
                activity_type=item.activity_type,
                description=item.description,
                timestamp=item.timestamp
            )
        )

    return response_items
