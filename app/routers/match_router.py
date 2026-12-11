from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from typing import Dict, List, Optional
import os

from app.database import get_db
from app.models import User, CustomMetric, Match, MatchMetricValue, Story, ActivityLog
from app.schemas import (
    CustomMetricCreate, CustomMetricResponse,
    MatchCreate, MatchUpdate, MatchResponse, MetricValueResponse
)
from app.security import get_current_user
from app.services.football_validator import (
    suggest_football_metrics,
    validate_and_resolve_football_metric,
    format_club_name,
    is_same_club,
    validate_football_moment,
)

router = APIRouter(prefix="/api", tags=["Matches & Metrics"])

VALID_FOOTBALL_METRIC_KEYWORDS = (
    "pass", "umpan", "shot", "shoot", "tembak", "tendang", "dribel", "dribble",
    "gocek", "tekel", "tackle", "tackling", "intersep", "intercept", "duel",
    "udara", "aerial", "sprint", "lari", "jarak", "distance", "speed", "kecepatan",
    "cross", "crossing", "save", "penyelamatan", "tangkapan", "block", "blok",
    "sapuan", "clearance", "peluang", "chance", "xg", "xa", "assist", "gol", "goal",
    "offside", "foul", "pelanggaran", "corner", "pojok", "free kick", "penalti",
    "penalty", "sentuhan", "touch", "recovery", "rebut", "bola", "ball", "akurasi",
    "accuracy", "possession", "penguasaan", "clean sheet", "rating", "stamina",
    "pressing", "counter", "header", "sundulan", "progressive", "carry", "nutmeg",
    "sliding", "marking", "positioning", "refleks", "reflex", "kiper", "keeper",
    "defens", "bertahan", "serang", "attack", "kunci", "key", "efektif", "menang",
)


# Cache in-memory untuk hasil validasi metrik kustom agar hemat kuota & instan pada input berulang
_METRIC_VALIDATION_CACHE: Dict[str, bool] = {}


def _is_valid_football_metric_name(name: str) -> bool:
    """
    Validasi Hybrid Opsi A:
    1. Cek cepat ke daftar kata kunci sepakbola lokal (0 ms).
    2. Cek in-memory cache hasil validasi sebelumnya (0 ms).
    3. Jika istilah baru dan GEMINI_API_KEY aktif (di luar pytest), verifikasi otomatis
       apakah istilah tersebut relevan dengan statistik/performa sepakbola atau kebugaran atlet.
    """
    clean = (name or "").strip()
    lower = clean.lower()
    if len(lower) < 2:
        return False

    # Tahap 1: Cek cepat kamus kata kunci lokal
    if any(kw in lower for kw in VALID_FOOTBALL_METRIC_KEYWORDS):
        return True

    # Tahap 2: Cek cache hasil verifikasi sebelumnya
    if lower in _METRIC_VALIDATION_CACHE:
        return _METRIC_VALIDATION_CACHE[lower]

    # Tahap 3: Verifikasi otomatis via Gemini untuk istilah sepakbola baru di luar kamus lokal
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        api_key = get_active_gemini_key()
        if api_key and len(api_key) > 10:
            try:
                prompt = (
                    "Jawab HANYA dengan satu kata: YA atau TIDAK.\n"
                    f"Apakah '{clean}' merupakan istilah metrik, teknik, taktik, statistik pertandingan, "
                    "atau indikator fisik/kebugaran yang relevan dalam olahraga sepakbola?\n"
                    "Contoh YA: Overlap, Trivela, Lemparan Jauh, VO2 Max, Detak Jantung, Kontrol Bola, Nutmeg, Rabona, Kalori Terbakar.\n"
                    "Contoh TIDAK: Makan Bakso, Tidur Siang, asdfgh, Harga Bensin, Main Game."
                )
                reply, _ = _call_gemini_flash(prompt)
                answer = (reply or "").strip().upper()
                is_valid = answer.startswith("YA") or answer.startswith("YES")
                _METRIC_VALIDATION_CACHE[lower] = is_valid
                return is_valid
            except Exception:
                # Fallback aman jika jaringan/API sedang gangguan
                return False

    return False


# Metrik kustom
@router.get("/metrics", response_model=List[CustomMetricResponse])

def get_user_metrics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mendapatkan seluruh daftar metrik kustom aktif milik pengguna untuk form pertandingan baru."""
    return db.query(CustomMetric).filter(
        CustomMetric.user_id == current_user.id,
        CustomMetric.is_active == 1
    ).all()


@router.get("/metrics/suggest")
def suggest_metrics(
    q: str = "",
    current_user: User = Depends(get_current_user),
):
    """Memberikan daftar rekomendasi statistik sepakbola resmi + satuan otomatis (termasuk koreksi typo)."""
    return {"suggestions": suggest_football_metrics(q, limit=6)}


@router.post("/metrics", response_model=CustomMetricResponse, status_code=status.HTTP_201_CREATED)
def add_custom_metric(
    metric_in: CustomMetricCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-018 Menambahkan Metrik Kustom.
    Memvalidasi istilah statistik sepakbola resmi (anti-typo + AI) dan menyesuaikan satuan secara otomatis (NFR-005).
    """
    clean_name = metric_in.name.strip()
    validation = validate_and_resolve_football_metric(clean_name)
    if not validation["valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=validation["reason"] or "Nama metrik harus berupa statistik sepakbola yang valid (contoh: Akurasi Passing, Dribel Sukses, Tekel, Intersep, Sprint, Jarak Tempuh)."
        )

    canonical_name = validation["canonical_name"]
    auto_unit = validation["unit"]

    existing = db.query(CustomMetric).filter(
        CustomMetric.user_id == current_user.id,
        CustomMetric.is_active == 1,
        CustomMetric.name.ilike(canonical_name)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nama metrik sudah digunakan."
        )

    new_metric = CustomMetric(
        user_id=current_user.id,
        name=canonical_name,
        unit=auto_unit,
        is_active=1
    )
    db.add(new_metric)
    db.commit()
    db.refresh(new_metric)
    return new_metric


@router.delete("/metrics/{metric_id}")
def delete_custom_metric(
    metric_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-019 Menghapus Metrik Kustom.
    Menonaktifkan metrik kustom agar tidak muncul di form pertandingan baru,
    tanpa mempengaruhi data pertandingan lama yang sudah menggunakan metrik tersebut (FR-021).
    """
    metric = db.query(CustomMetric).filter(
        CustomMetric.id == metric_id,
        CustomMetric.user_id == current_user.id,
        CustomMetric.is_active == 1
    ).first()
    if not metric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Metrik kustom tidak ditemukan."
        )

    metric.is_active = 0
    db.commit()
    return {"message": "Metrik kustom berhasil dihapus."}


# Data pertandingan
@router.post("/matches", response_model=MatchResponse, status_code=status.HTTP_201_CREATED)

def add_match(
    match_in: MatchCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-014 Menambahkan Data Pertandingan.
    Menyimpan field default pertandingan beserta nilai metrik kustom dinamis (FR-013, FR-014).
    """
    ui_lang = (request.headers.get("X-App-Lang") or "id").lower()
    is_en = ui_lang.startswith("en")

    if match_in.goals > match_in.score_home:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Personal goals cannot exceed your team's score." if is_en else "Jumlah gol pribadi tidak boleh melebihi skor tim."
        )
    if match_in.assists > match_in.score_home:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assists cannot exceed your team's score." if is_en else "Jumlah assist tidak boleh melebihi skor tim."
        )
    if (match_in.goals + match_in.assists) > match_in.score_home:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Total goals ({match_in.goals}) + assists ({match_in.assists}) cannot exceed your team's score ({match_in.score_home})."
                if is_en
                else f"Total gol ({match_in.goals}) + assist ({match_in.assists}) tidak boleh melebihi skor tim ({match_in.score_home}), karena pemain tidak dapat memberi assist untuk golnya sendiri."
            )
        )

    formatted_team = format_club_name(match_in.team_name) or "Tim Anda"
    formatted_opp = format_club_name(match_in.opponent)
    if is_same_club(formatted_team, formatted_opp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Opponent team cannot be the same as your current team."
                if is_en
                else "Tim lawan tidak boleh sama dengan tim yang sedang Anda bela."
            )
        )

    target_narr_lang = match_in.narrative_language or ("English" if is_en else "Indonesia")
    moment_check = validate_football_moment(
        match_in.memorable_moment,
        target_language=target_narr_lang,
        ui_lang=ui_lang,
    )
    if not moment_check["valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=moment_check["reason"],
        )

    new_match = Match(
        user_id=current_user.id,
        match_date=match_in.match_date,
        match_time=match_in.match_time or "15:30",
        team_name=formatted_team,
        opponent=formatted_opp,
        score_home=match_in.score_home,
        score_away=match_in.score_away,

        position=match_in.position,
        minutes_played=match_in.minutes_played,
        goals=match_in.goals,
        assists=match_in.assists,
        yellow_cards=match_in.yellow_cards,
        red_cards=match_in.red_cards,
        memorable_moment=match_in.memorable_moment
    )
    db.add(new_match)
    db.flush()  # Dapatkan new_match.id

    # Simpan nilai metrik kustom jika ada
    custom_metrics_res = []
    if match_in.custom_metrics:
        for mv in match_in.custom_metrics:
            metric_def = db.query(CustomMetric).filter(
                CustomMetric.id == mv.metric_id,
                CustomMetric.user_id == current_user.id
            ).first()
            if metric_def:
                val_record = MatchMetricValue(
                    match_id=new_match.id,
                    metric_id=mv.metric_id,
                    value=mv.value
                )
                db.add(val_record)
                custom_metrics_res.append(
                    MetricValueResponse(
                        metric_id=metric_def.id,
                        metric_name=metric_def.name,
                        unit=metric_def.unit,
                        value=mv.value
                    )
                )

    db.commit()
    db.refresh(new_match)

    res = MatchResponse.model_validate(new_match)
    res.custom_metrics = custom_metrics_res
    return res


@router.get("/matches", response_model=List[MatchResponse])
def get_matches(
    opponent: Optional[str] = None,
    period: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-015 Melihat Daftar Data Pertandingan.
    Mengambil seluruh pertandingan milik pengguna secara kronologis terbaru,
    mendukung filter berdasarkan periode (bulan/tanggal) atau nama lawan (FR-013, SDD Hal. 48).
    """
    query = db.query(Match).filter(Match.user_id == current_user.id)

    if opponent and opponent.strip():
        query = query.filter(Match.opponent.ilike(f"%{opponent.strip()}%"))
    if period and period.strip():
        query = query.filter(Match.match_date.like(f"{period.strip()}%"))

    matches = query.order_by(Match.match_date.desc(), Match.created_at.desc()).all()

    result = []
    for m in matches:
        metrics_list = []
        for mv in m.metric_values:
            if mv.metric:
                metrics_list.append(
                    MetricValueResponse(
                        metric_id=mv.metric.id,
                        metric_name=mv.metric.name,
                        unit=mv.metric.unit,
                        value=mv.value
                    )
                )
        res = MatchResponse.model_validate(m)
        res.custom_metrics = metrics_list
        result.append(res)

    return result


@router.put("/matches/{match_id}", response_model=MatchResponse)
def update_match(
    match_id: int,
    match_in: MatchUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-016 Mengubah Data Pertandingan.
    Memperbarui data statistik pertandingan yang telah diinput pengguna (FR-013).
    """
    match = db.query(Match).filter(
        Match.id == match_id,
        Match.user_id == current_user.id
    ).first()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data pertandingan tidak ditemukan."
        )

    next_score_home = match_in.score_home if match_in.score_home is not None else match.score_home
    next_goals = match_in.goals if match_in.goals is not None else match.goals
    next_assists = match_in.assists if match_in.assists is not None else match.assists
    if next_goals > next_score_home:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Jumlah gol pribadi tidak boleh melebihi skor tim."
        )
    if next_assists > next_score_home:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Jumlah assist tidak boleh melebihi skor tim."
        )
    if (next_goals + next_assists) > next_score_home:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Total gol ({next_goals}) + assist ({next_assists}) tidak boleh melebihi skor tim ({next_score_home}), karena pemain tidak dapat memberi assist untuk golnya sendiri."
        )

    next_team = format_club_name(match_in.team_name) if match_in.team_name is not None else (match.team_name or "Tim Anda")
    next_opp = format_club_name(match_in.opponent) if match_in.opponent is not None else match.opponent
    if is_same_club(next_team, next_opp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tim lawan tidak boleh sama dengan tim yang sedang Anda bela."
        )
    if match_in.memorable_moment is not None:
        m_check = validate_football_moment(
            match_in.memorable_moment,
            target_language=match_in.narrative_language or "Indonesia",
            ui_lang="id",
        )
        if not m_check["valid"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=m_check["reason"],
            )

    if match_in.match_date is not None:
        match.match_date = match_in.match_date
    if match_in.match_time is not None:
        match.match_time = match_in.match_time
    if match_in.team_name is not None:
        match.team_name = next_team
    if match_in.opponent is not None:
        match.opponent = next_opp
    if match_in.score_home is not None:
        match.score_home = match_in.score_home
    if match_in.score_away is not None:
        match.score_away = match_in.score_away
    if match_in.position is not None:
        match.position = match_in.position
    if match_in.minutes_played is not None:
        match.minutes_played = match_in.minutes_played
    if match_in.goals is not None:
        match.goals = match_in.goals
    if match_in.assists is not None:
        match.assists = match_in.assists
    if match_in.yellow_cards is not None:
        match.yellow_cards = match_in.yellow_cards
    if match_in.red_cards is not None:
        match.red_cards = match_in.red_cards
    if match_in.memorable_moment is not None:
        match.memorable_moment = match_in.memorable_moment

    if match_in.custom_metrics is not None:
        db.query(MatchMetricValue).filter(MatchMetricValue.match_id == match.id).delete()
        for mv in match_in.custom_metrics:
            metric_def = db.query(CustomMetric).filter(
                CustomMetric.id == mv.metric_id,
                CustomMetric.user_id == current_user.id
            ).first()
            if metric_def:
                db.add(MatchMetricValue(
                    match_id=match.id,
                    metric_id=mv.metric_id,
                    value=mv.value
                ))

    log = ActivityLog(
        user_id=current_user.id,
        activity_type="UPDATE_MATCH",
        description=f"Mengubah data pertandingan #{match.id} vs {match.opponent}."
    )
    db.add(log)
    db.commit()
    db.refresh(match)

    metrics_list = []
    for mv in match.metric_values:
        if mv.metric:
            metrics_list.append(
                MetricValueResponse(
                    metric_id=mv.metric.id,
                    metric_name=mv.metric.name,
                    unit=mv.metric.unit,
                    value=mv.value
                )
            )
    res = MatchResponse.model_validate(match)
    res.custom_metrics = metrics_list
    return res


@router.delete("/matches/{match_id}")
def delete_match(
    match_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-017 Menghapus Data Pertandingan.
    Menghapus catatan pertandingan beserta match story yang terkait dari database (SRS Hal. 34, SDD Hal. 50).
    """
    match = db.query(Match).filter(
        Match.id == match_id,
        Match.user_id == current_user.id
    ).first()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data pertandingan tidak ditemukan."
        )

    opponent_name = match.opponent
    # Hapus match story yang terkait dengan pertandingan ini sesuai SRS UC-017 Langkah 7
    db.query(Story).filter(Story.match_id == match.id).delete()
    db.delete(match)

    log = ActivityLog(
        user_id=current_user.id,
        activity_type="DELETE_MATCH",
        description=f"Menghapus data pertandingan #{match_id} vs {opponent_name} beserta match story terkait."
    )
    db.add(log)
    db.commit()

    return {"message": "Data pertandingan berhasil dihapus."}
