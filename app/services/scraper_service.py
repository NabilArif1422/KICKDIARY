from datetime import date
import os
import re
import time
from html import unescape
from typing import List, Dict, Any, Tuple
from urllib.parse import quote
import httpx

from app.config import settings

TM_API_BASE = os.environ.get("TRANSFERMARKT_API_BASE", "https://transfermarkt-api.fly.dev").rstrip("/")
API_FOOTBALL_BASE = "https://v3.football.api-sports.io"


class ScrapingTimeoutError(Exception):
    """Dilempar ketika proses scraping ke sumber eksternal melebihi batas waktu."""
    pass


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def _clean_html_text(raw: str) -> str:
    """Membersihkan tag HTML dan spasi berlebih dari hasil parsing."""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _scrape_transfermarkt_players(query: str, timeout_sec: float) -> List[Dict[str, Any]]:
    """
    Mengambil daftar hasil pencarian pemain dari Transfermarkt.
    Mengembalikan list dict profil dasar pemain.
    """
    url = "https://www.transfermarkt.com/schnellsuche/ergebnis/schnellsuche"
    params = {"query": query}

    with httpx.Client(headers=HEADERS, timeout=timeout_sec, follow_redirects=True) as client:
        response = client.get(url, params=params)
        if response.status_code != 200:
            return []

        html = response.text

    results: List[Dict[str, Any]] = []
    # Cari link profil pemain pada hasil pencarian Transfermarkt
    pattern = re.compile(
        r'<a[^>]+href="(?P<href>/[^"]+/profil/spieler/\d+)"[^>]*title="(?P<name>[^"]+)"',
        re.IGNORECASE,
    )

    seen_urls = set()
    for match in pattern.finditer(html):
        href = match.group("href")
        name = _clean_html_text(match.group("name"))
        if not name or href in seen_urls:
            continue
        seen_urls.add(href)

        results.append({
            "name": name,
            "club": None,
            "position": None,
            "nationality": None,
            "age": None,
            "market_value": None,
            "photo_url": None,
            "transfermarkt_url": f"https://www.transfermarkt.com{href}",
            "fbref_url": None,
            "stats_json": {},
        })
        if len(results) >= 10:
            break

    return results


def _scrape_fbref_players(query: str, timeout_sec: float) -> List[Dict[str, Any]]:
    """
    Mengambil referensi pemain dari pencarian FBRef untuk melengkapi sumber data.
    """
    url = "https://fbref.com/en/search/search.fcgi"
    params = {"search": query}

    with httpx.Client(headers=HEADERS, timeout=timeout_sec, follow_redirects=True) as client:
        response = client.get(url, params=params)
        if response.status_code != 200:
            return []

        html = response.text

    results: List[Dict[str, Any]] = []
    pattern = re.compile(
        r'<a[^>]+href="(?P<href>/en/players/[a-zA-Z0-9]+/[^"]+)"[^>]*>(?P<name>[^<]+)</a>',
        re.IGNORECASE,
    )

    seen_urls = set()
    for match in pattern.finditer(html):
        href = match.group("href")
        name = _clean_html_text(match.group("name"))
        if not name or href in seen_urls:
            continue
        seen_urls.add(href)

        results.append({
            "name": name,
            "fbref_url": f"https://fbref.com{href}",
        })
        if len(results) >= 10:
            break

    return results


def _calc_age(date_born: str | None) -> int | None:
    if not date_born or len(date_born) < 10:
        return None
    try:
        y, m, d = int(date_born[0:4]), int(date_born[5:7]), int(date_born[8:10])
        today = date.today()
        return today.year - y - ((today.month, today.day) < (m, d))
    except Exception:
        return None


def _search_thesportsdb_players(query: str, timeout_sec: float) -> List[Dict[str, Any]]:
    """
    Mengambil data pemain sepakbola secara live melalui TheSportsDB Public API (gratis & legal)
    sebagai sumber utama karena Transfermarkt/FBRef memblokir scraper otomatis (403/405).
    """
    url = "https://www.thesportsdb.com/api/v1/json/123/searchplayers.php"
    with httpx.Client(headers=HEADERS, timeout=timeout_sec, follow_redirects=True) as client:
        response = client.get(url, params={"p": query})
        if response.status_code != 200:
            return []
        data = response.json()

    players = data.get("player") or []
    results: List[Dict[str, Any]] = []
    seen = set()
    for p in players:
        if not isinstance(p, dict):
            continue
        sport = (p.get("strSport") or "").strip().lower()
        if sport and sport != "soccer":
            continue
        name = (p.get("strPlayer") or "").strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())

        club = (p.get("strTeam") or "").strip() or None
        if club and club.startswith("_"):
            club = club.lstrip("_").strip() or None
        pos = (p.get("strPosition") or "").strip() or "Footballer"
        nat = (p.get("strNationality") or "").strip() or None
        photo = (p.get("strCutout") or p.get("strThumb") or "").strip() or None
        signing = (p.get("strSigning") or "").strip() or "-"

        results.append({
            "name": name,
            "club": club,
            "position": pos,
            "nationality": nat,
            "age": _calc_age(p.get("dateBorn")),
            "market_value": signing,
            "photo_url": photo,
            "transfermarkt_url": None,
            "fbref_url": None,
            "stats_json": {
                "source_api": "TheSportsDB",
                "seasons": [],
            },
        })
        if len(results) >= 10:
            break

    return results


def _format_market_value(raw_mv: Any) -> str:
    """Memformat nilai pasar angka euro (mis. 25000000) menjadi format rapi (€25.00m)."""
    if raw_mv is None:
        return "-"
    if isinstance(raw_mv, str):
        clean = raw_mv.strip()
        if not clean or clean == "-":
            return "-"
        if clean.startswith("€") or clean.startswith("$"):
            return clean
        try:
            raw_mv = float(clean)
        except Exception:
            return clean
    try:
        val = float(raw_mv)
        if val <= 0:
            return "-"
        if val >= 1_000_000:
            return f"€{val / 1_000_000:.2f}m"
        if val >= 1_000:
            return f"€{int(val // 1_000)}k"
        return f"€{int(val)}"
    except Exception:
        return "-"


def _format_season_label(season_id: Any) -> str:
    """Mengubah seasonId Transfermarkt ('2025') menjadi label musim ('2025/2026')."""
    s = str(season_id or "").strip()
    if s.isdigit() and len(s) == 4:
        yr = int(s)
        return f"{yr}/{yr + 1}"
    return s or "Unknown"


def _aggregate_tm_seasons(
    raw_stats: List[Dict[str, Any]],
    default_club: str | None = None,
    club_map: Dict[str, str] | None = None,
) -> List[Dict[str, Any]]:
    """
    Merekap statistik lintas kompetisi per musim dari Transfermarkt API
    menjadi format tabel musim KICKDIARY dengan nama klub historis yang akurat per musim
    (berdasarkan pemetaan clubId dari /players/{id}/transfers).
    """
    cmap = club_map or {}
    by_season: Dict[str, Dict[str, Any]] = {}
    season_clubs: Dict[str, List[str]] = {}
    for row in raw_stats:
        if not isinstance(row, dict):
            continue
        season_label = _format_season_label(row.get("seasonId"))
        if season_label == "Unknown":
            continue
        cid = str(row.get("clubId") or "").strip()
        resolved_club = cmap.get(cid)
        if resolved_club:
            clist = season_clubs.setdefault(season_label, [])
            if resolved_club not in clist:
                clist.append(resolved_club)

        entry = by_season.setdefault(
            season_label,
            {
                "season": season_label,
                "club": default_club or "-",
                "appearances": 0,
                "goals": 0,
                "assists": 0,
                "minutes": 0,
                "yellow_cards": 0,
                "red_cards": 0,
                "clean_sheets": 0,
                "goals_conceded": 0,
            },
        )
        entry["appearances"] += int(row.get("appearances") or 0)
        entry["goals"] += int(row.get("goals") or 0)
        entry["assists"] += int(row.get("assists") or 0)
        entry["minutes"] += int(row.get("minutesPlayed") or 0)
        entry["yellow_cards"] += int(row.get("yellowCards") or 0)
        entry["red_cards"] += int(row.get("redCards") or 0) + int(row.get("secondYellowCards") or 0)
        entry["clean_sheets"] += int(row.get("cleanSheets") or 0)
        entry["goals_conceded"] += int(row.get("goalsConceded") or 0)

    for s_label, entry in by_season.items():
        clubs = season_clubs.get(s_label)
        if clubs:
            entry["club"] = " / ".join(clubs)

    seasons = [v for v in by_season.values() if v["appearances"] > 0 or v["minutes"] > 0]
    seasons.sort(key=lambda item: item["season"], reverse=True)
    return seasons


def _get_api_football_key() -> str:
    return (settings.API_FOOTBALL_KEY or os.environ.get("API_FOOTBALL_KEY") or "").strip()


def _fetch_api_football_tactical_stats(
    player_name: str,
    club_hint: str | None = None,
    timeout_sec: float = 10.0,
) -> Dict[str, Dict[str, Any]]:
    """
    Melengkapi statistik taktis mendalam per posisi (Rating, Key Passes, Tackles,
    Interceptions, Shots on Target, Dribbles, Saves) dari API-Football (v3.football.api-sports.io).
    Hanya memakai 2 request (profiles -> player stats 2024/2025) lalu hasilnya disimpan ke Neon cache.
    """
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return {}
    api_key = _get_api_football_key()
    if not api_key or len(api_key) < 10:
        return {}

    tokens = [t for t in re.split(r"\s+", (player_name or "").strip()) if len(t) >= 3]
    if not tokens:
        return {}
    surname = tokens[-1]
    full_lower = (player_name or "").strip().lower()
    first_token = tokens[0].lower()

    headers = {"x-apisports-key": api_key}
    try:
        with httpx.Client(headers=headers, timeout=timeout_sec) as client:
            r1 = client.get(f"{API_FOOTBALL_BASE}/players/profiles", params={"search": surname})
            if r1.status_code != 200:
                return {}
            profiles = r1.json().get("response") or []
            if not profiles:
                return {}

            # Pilih kandidat yang paling cocok nama lengkap / nama depan
            best_pid = None
            for item in profiles:
                pl = item.get("player") or {}
                pname = (pl.get("name") or "").lower()
                fname = (pl.get("firstname") or "").lower()
                lname = (pl.get("lastname") or "").lower()
                combined = f"{fname} {lname}".strip()
                if full_lower == combined or full_lower == pname:
                    best_pid = pl.get("id")
                    break
                if first_token in fname or first_token in pname:
                    best_pid = pl.get("id")
                    break
            if not best_pid:
                best_pid = (profiles[0].get("player") or {}).get("id")
            if not best_pid:
                return {}

            r2 = client.get(f"{API_FOOTBALL_BASE}/players", params={"id": best_pid, "season": 2024})
            if r2.status_code != 200:
                return {}
            resp_list = r2.json().get("response") or []
            if not resp_list:
                return {}

            stat_blocks = resp_list[0].get("statistics") or []
            if not stat_blocks:
                return {}

            # Agregasi lintas kompetisi musim 2024/2025
            ratings: List[float] = []
            key_passes = 0
            tackles = 0
            interceptions = 0
            shots_on = 0
            dribbles_ok = 0
            saves = 0
            conceded = 0
            apps = 0
            goals = 0
            assists = 0
            minutes = 0
            team_name = club_hint or ""

            for sb in stat_blocks:
                games = sb.get("games") or {}
                if games.get("rating"):
                    try:
                        ratings.append(float(games["rating"]))
                    except Exception:
                        pass
                apps += int(games.get("appearences") or 0)
                minutes += int(games.get("minutes") or 0)
                if not team_name and isinstance(sb.get("team"), dict):
                    team_name = sb["team"].get("name") or ""

                g_obj = sb.get("goals") or {}
                goals += int(g_obj.get("total") or 0)
                assists += int(g_obj.get("assists") or 0)
                saves += int(g_obj.get("saves") or 0)
                conceded += int(g_obj.get("conceded") or 0)

                p_obj = sb.get("passes") or {}
                key_passes += int(p_obj.get("key") or 0)

                t_obj = sb.get("tackles") or {}
                tackles += int(t_obj.get("total") or 0)
                interceptions += int(t_obj.get("interceptions") or 0)

                s_obj = sb.get("shots") or {}
                shots_on += int(s_obj.get("on") or 0)

                d_obj = sb.get("dribbles") or {}
                dribbles_ok += int(d_obj.get("success") or 0)

            avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
            return {
                "2024/2025": {
                    "season": "2024/2025",
                    "club": team_name or club_hint or "-",
                    "appearances": apps,
                    "goals": goals,
                    "assists": assists,
                    "minutes": minutes,
                    "rating": avg_rating,
                    "key_passes": key_passes if key_passes > 0 else None,
                    "tackles": tackles if tackles > 0 else None,
                    "interceptions": interceptions if interceptions > 0 else None,
                    "shots_on_target": shots_on if shots_on > 0 else None,
                    "dribbles_success": dribbles_ok if dribbles_ok > 0 else None,
                    "saves": saves if saves > 0 else None,
                    "goals_conceded": conceded if conceded > 0 else None,
                }
            }
    except Exception:
        return {}


def _merge_tactical_stats_into_seasons(
    seasons: List[Dict[str, Any]],
    tactical_by_season: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Menggabungkan statistik taktis API-Football ke baris musim yang sesuai (tanpa menimpa laga/gol Transfermarkt)."""
    if not tactical_by_season:
        return seasons
    by_label = {str(s.get("season")): dict(s) for s in seasons if isinstance(s, dict) and s.get("season")}
    for label, tac in tactical_by_season.items():
        if label in by_label:
            row = by_label[label]
            for field in ("rating", "key_passes", "tackles", "interceptions", "shots_on_target", "dribbles_success", "saves"):
                if tac.get(field) is not None:
                    row[field] = tac[field]
            if row.get("goals_conceded") in (None, 0) and tac.get("goals_conceded"):
                row["goals_conceded"] = tac["goals_conceded"]
        else:
            by_label[label] = tac
    merged = list(by_label.values())
    merged.sort(key=lambda item: str(item.get("season") or ""), reverse=True)
    return merged


def _fetch_transfermarkt_club_map(
    tm_player_id: str,
    timeout_sec: float = 10.0,
) -> Dict[str, str]:
    """Mengambil riwayat transfer pemain untuk memetakan setiap clubId ke nama klub historis yang akurat."""
    if not tm_player_id or os.environ.get("PYTEST_CURRENT_TEST"):
        return {}
    url = f"{TM_API_BASE}/players/{quote(str(tm_player_id))}/transfers"
    try:
        with httpx.Client(headers=HEADERS, timeout=timeout_sec, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return {}
            transfers = resp.json().get("transfers") or []
        cmap: Dict[str, str] = {}
        for tr in transfers:
            if not isinstance(tr, dict):
                continue
            for key in ("clubFrom", "clubTo"):
                cobj = tr.get(key)
                if isinstance(cobj, dict) and cobj.get("id") and cobj.get("name"):
                    cmap[str(cobj["id"]).strip()] = str(cobj["name"]).strip()
        return cmap
    except Exception:
        return {}


def _fetch_transfermarkt_api_stats(
    tm_player_id: str,
    default_club: str | None = None,
    timeout_sec: float = 10.0,
    with_club_history: bool = True,
) -> List[Dict[str, Any]]:
    """Mengambil statistik per musim pemain dari Transfermarkt API beserta nama klub historis per musim."""
    if not tm_player_id:
        return []
    url = f"{TM_API_BASE}/players/{quote(str(tm_player_id))}/stats"
    with httpx.Client(headers=HEADERS, timeout=timeout_sec, follow_redirects=True) as client:
        resp = client.get(url)
        if resp.status_code != 200:
            return []
        payload = resp.json()
    raw_stats = payload.get("stats") or []

    club_map: Dict[str, str] = {}
    if with_club_history and raw_stats and not os.environ.get("PYTEST_CURRENT_TEST"):
        # Jeda sopan 1.6 detik agar patuh rate limit 2 req/3 detik Transfermarkt API
        time.sleep(1.6)
        club_map = _fetch_transfermarkt_club_map(tm_player_id, timeout_sec=timeout_sec)

    return _aggregate_tm_seasons(raw_stats, default_club=default_club, club_map=club_map)


def _search_transfermarkt_api_players(query: str, timeout_sec: float = 10.0) -> List[Dict[str, Any]]:
    """
    Prioritas 1: Mengambil profil, harga pasar, dan statistik per musim nyata
    dari Transfermarkt API (felipeall/transfermarkt-api).
    Hanya mengambil stats langsung untuk hasil teratas (total 2 request) agar patuh rate limit 2 req/3 detik;
    hasil lainnya menyimpan tm_player_id untuk lazy-load saat profil dibuka.
    """
    encoded_q = quote(query.strip())
    search_url = f"{TM_API_BASE}/players/search/{encoded_q}"
    with httpx.Client(headers=HEADERS, timeout=timeout_sec, follow_redirects=True) as client:
        resp = client.get(search_url)
        if resp.status_code != 200:
            return []
        data = resp.json()

    raw_results = data.get("results") or []
    if not raw_results:
        return []

    # Coba ambil foto dari TheSportsDB secara ringan (domain terpisah, tidak memakan kuota TM API)
    photo_map: Dict[str, str] = {}
    try:
        tsdb_items = _search_thesportsdb_players(query, timeout_sec=4.0)
        for item in tsdb_items:
            if item.get("name") and item.get("photo_url"):
                photo_map[item["name"].lower()] = item["photo_url"]
    except Exception:
        pass

    results: List[Dict[str, Any]] = []
    for idx, p in enumerate(raw_results[:8]):
        if not isinstance(p, dict):
            continue
        pid = str(p.get("id") or "").strip()
        name = (p.get("name") or "").strip()
        if not name:
            continue

        club_obj = p.get("club")
        club_name = club_obj.get("name") if isinstance(club_obj, dict) else (str(club_obj) if club_obj else None)
        nats = p.get("nationalities") or []
        nationality = nats[0] if isinstance(nats, list) and nats else None
        age_raw = p.get("age")
        try:
            age_val = int(age_raw) if age_raw is not None else None
        except Exception:
            age_val = None

        seasons: List[Dict[str, Any]] = []
        if idx == 0 and pid:
            try:
                seasons = _fetch_transfermarkt_api_stats(pid, default_club=club_name, timeout_sec=timeout_sec)
                tactical = _fetch_api_football_tactical_stats(name, club_hint=club_name, timeout_sec=timeout_sec)
                seasons = _merge_tactical_stats_into_seasons(seasons, tactical)
            except Exception:
                seasons = []

        results.append({
            "name": name,
            "club": club_name,
            "position": (p.get("position") or "").strip() or "Footballer",
            "nationality": nationality,
            "age": age_val,
            "market_value": _format_market_value(p.get("marketValue")),
            "photo_url": photo_map.get(name.lower()),
            "transfermarkt_url": f"https://www.transfermarkt.com/profil/spieler/{pid}" if pid else None,
            "fbref_url": None,
            "stats_json": {
                "source_api": "Transfermarkt API",
                "tm_player_id": pid,
                "seasons": seasons,
            },
        })

    return results


def enrich_player_stats_live(player_name: str, tm_player_id: str | None = None, default_club: str | None = None) -> Dict[str, Any]:
    """
    Melengkapi statistik per musim & market value pemain yang sudah ada di cache
    tetapi belum memiliki data musim (misal hasil cache lama TheSportsDB atau hasil urutan ke-2+).
    """
    try:
        if tm_player_id:
            seasons = _fetch_transfermarkt_api_stats(tm_player_id, default_club=default_club, timeout_sec=10.0)
            tactical = _fetch_api_football_tactical_stats(player_name, club_hint=default_club, timeout_sec=10.0)
            seasons = _merge_tactical_stats_into_seasons(seasons, tactical)
            return {"seasons": seasons, "tm_player_id": tm_player_id}

        items = _search_transfermarkt_api_players(player_name, timeout_sec=10.0)
        if not items:
            return {}
        top = items[0]
        return {
            "club": top.get("club"),
            "position": top.get("position"),
            "nationality": top.get("nationality"),
            "age": top.get("age"),
            "market_value": top.get("market_value"),
            "transfermarkt_url": top.get("transfermarkt_url"),
            "tm_player_id": (top.get("stats_json") or {}).get("tm_player_id"),
            "seasons": (top.get("stats_json") or {}).get("seasons") or [],
        }
    except Exception:
        return {}


def search_clubs_external(query: str, timeout_sec: float = 10.0) -> List[Dict[str, Any]]:
    """
    Pencarian klub sepakbola global secara live via Transfermarkt API (UC-013 Studio Klub).
    Mengambil hasil pencarian + detail profil (liga, stadion, komposisi skuad, nilai pasar)
    untuk klub teratas (total 2 request) agar patuh rate limit 2 req/3 detik.
    """
    clean_q = (query or "").strip()
    if len(clean_q) < 2:
        return []
    search_url = f"{TM_API_BASE}/clubs/search/{quote(clean_q)}"
    try:
        with httpx.Client(headers=HEADERS, timeout=timeout_sec, follow_redirects=True) as client:
            resp = client.get(search_url)
            if resp.status_code != 200:
                return []
            raw_results = resp.json().get("results") or []
            if not raw_results:
                return []

            clubs: List[Dict[str, Any]] = []
            for idx, item in enumerate(raw_results[:6]):
                if not isinstance(item, dict):
                    continue
                cid = str(item.get("id") or "").strip()
                name = (item.get("name") or "").strip()
                if not name:
                    continue

                country = (item.get("country") or "").strip() or "International"
                league_name = "Kompetisi Resmi"
                stadium = "-"
                founded_year = None
                mv_text = _format_market_value(item.get("marketValue"))
                squad_size = item.get("squad")
                key_squad = f"Skuad {squad_size} pemain" if squad_size else ""
                history_summary = f"{name} merupakan klub sepakbola profesional asal {country} dengan nilai pasar skuad {mv_text}."

                if idx == 0 and cid:
                    try:
                        p_resp = client.get(f"{TM_API_BASE}/clubs/{quote(cid)}/profile")
                        if p_resp.status_code == 200:
                            prof = p_resp.json()
                            lg = prof.get("league")
                            if isinstance(lg, dict) and lg.get("name"):
                                league_name = str(lg["name"])
                            if prof.get("stadiumName"):
                                seats = prof.get("stadiumSeats")
                                stadium = f"{prof['stadiumName']} ({seats:,} kursi)" if isinstance(seats, int) and seats > 0 else str(prof["stadiumName"])
                            founded_raw = str(prof.get("foundedOn") or "")
                            if len(founded_raw) >= 4 and founded_raw[:4].isdigit():
                                founded_year = int(founded_raw[:4])
                            sq = prof.get("squad")
                            if isinstance(sq, dict) and sq.get("size"):
                                avg_age = sq.get("averageAge")
                                nat_players = sq.get("nationalTeamPlayers")
                                key_squad = f"Skuad {sq['size']} pemain (rata-rata usia {avg_age or '-'} thn, {nat_players or 0} pemain timnas)"
                            official = prof.get("officialName") or name
                            history_summary = (
                                f"{official} berkompetisi di {league_name} ({country}), "
                                f"bermarkas di {stadium}, dengan total nilai pasar skuad {mv_text}."
                            )
                    except Exception:
                        pass

                clubs.append({
                    "name": name,
                    "league": league_name,
                    "country": country,
                    "founded_year": founded_year,
                    "stadium": stadium,
                    "history_summary": history_summary,
                    "trophies": "",
                    "key_moments": "",
                    "key_squad": key_squad,
                    "season_record": f"Nilai pasar skuad: {mv_text}",
                })
            return clubs
    except Exception:
        return []


def search_players_external(
    query: str,
    timeout_sec: float = 8.0,
) -> Tuple[List[Dict[str, Any]], bool]:
    """
    Mencari pemain sepakbola secara live:
    1. Prioritas Utama: Transfermarkt API (biodata + harga pasar + statistik per musim nyata).
    2. Fallback 1: TheSportsDB Public API (biodata + foto).
    3. Fallback 2: Direct scraping Transfermarkt & FBRef.
    """
    try:
        tm_api_results = _search_transfermarkt_api_players(query, timeout_sec=max(timeout_sec, 8.0))
        if tm_api_results:
            return tm_api_results, False

        tsdb_results = _search_thesportsdb_players(query, timeout_sec=timeout_sec)
        if tsdb_results:
            return tsdb_results, False

        tm_results = _scrape_transfermarkt_players(query, timeout_sec=timeout_sec)
        fb_results = _scrape_fbref_players(query, timeout_sec=timeout_sec)
    except httpx.TimeoutException as exc:
        raise ScrapingTimeoutError("Waktu scraping ke sumber eksternal habis.") from exc
    except httpx.HTTPError:
        # Fallback aman jika jaringan/situs eksternal menolak atau down
        return [], False

    # Gabungkan URL FBRef ke hasil Transfermarkt jika namanya cocok
    fb_by_name = {item["name"].lower(): item["fbref_url"] for item in fb_results}
    merged: List[Dict[str, Any]] = []

    for player in tm_results:
        fb_url = fb_by_name.get(player["name"].lower())
        if fb_url:
            player["fbref_url"] = fb_url
        merged.append(player)

    # Jika Transfermarkt kosong tapi FBRef menemukan hasil, tetap sertakan
    if not merged and fb_results:
        for fb in fb_results:
            merged.append({
                "name": fb["name"],
                "club": None,
                "position": None,
                "nationality": None,
                "age": None,
                "market_value": None,
                "photo_url": None,
                "transfermarkt_url": None,
                "fbref_url": fb["fbref_url"],
                "stats_json": {},
            })

    return merged, False