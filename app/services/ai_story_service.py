import os
import re
from typing import Dict, Any, List
from app.config import settings

def _clean_natural_text(text: str) -> str:
    """
    Menghilangkan format robot AI yang kaku (tanda hubung/em-dash sembarangan,
    bullet point tanda strip, tanda kurung kaku),
    tetapi tetap mempertahankan kata ulang alami seperti 'teman-teman' atau 'hati-hati'.
    """
    if not text:
        return ""
    # Hapus em-dash atau en-dash panjang yang sering dihasilkan AI
    text = text.replace("—", ", ").replace("–", ", ")
    
    # Ganti tanda strip yang berdiri sendiri atau diapit spasi (" - ") menjadi koma
    text = re.sub(r'\s+-\s+', ', ', text)
    
    # Hapus tanda strip di awal kalimat / baris baru (seperti bullet points robot)
    text = re.sub(r'^\s*-\s*', '', text, flags=re.MULTILINE)
    
    # Bersihkan markdown formatting yang bocor seperti **, ##, *
    text = text.replace("**", "").replace("##", "").replace("*", "")
    
    # Rapikan spasi berlebih
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def _generate_fallback_narrative(
    player_name: str,
    match_data: Dict[str, Any],
    custom_metrics_data: List[Dict[str, Any]],
    style: str,
    language: str
) -> Dict[str, str]:
    """
    Mesin Narasi Sintesis Cerdas (Fallback Engine)
    Menghasilkan cerita sepakbola berstandar jurnalisme olahraga jika Gemini API
    sedang offline atau belum memiliki API Key. Menjamin demo presentasi 100% mulus.
    """
    team_name = match_data.get("team_name", "Tim Anda")
    opponent = match_data.get("opponent", "Lawan")
    score_home = match_data.get("score_home", 0)
    score_away = match_data.get("score_away", 0)

    position = match_data.get("position", "Pemain")
    goals = match_data.get("goals", 0)
    assists = match_data.get("assists", 0)
    yellow_cards = match_data.get("yellow_cards", 0)
    red_cards = match_data.get("red_cards", 0)
    minutes = match_data.get("minutes_played", 90)
    moment = match_data.get("memorable_moment") or "Pertandingan yang memeras seluruh keringat dan determinasi di lapangan hijau."
    
    # Menentukan hasil pertandingan
    if score_home > score_away:
        result_id = f"Kemenangan gemilang {score_home}-{score_away}"
        result_en = f"A glorious {score_home}-{score_away} victory"
    elif score_home < score_away:
        result_id = f"Pertarungan sengit yang berakhir {score_home}-{score_away}"
        result_en = f"A hard-fought {score_home}-{score_away} clash"
    else:
        result_id = f"Hasil imbang penuh tensi {score_home}-{score_away}"
        result_en = f"A tense {score_home}-{score_away} deadlock"

    # Format metrik kustom
    metrics_str_id = ""
    metrics_str_en = ""
    if custom_metrics_data:
        items_id = [f"{m['name']}: {m['value']} {m.get('unit', '')}" for m in custom_metrics_data]
        items_en = [f"{m['name']}: {m['value']} {m.get('unit', '')}" for m in custom_metrics_data]
        metrics_str_id = f" Dalam catatan statistik khusus, sang pemain mencatatkan " + ", ".join(items_id) + "."
        metrics_str_en = f" In the specialized tracking metrics, the player registered " + ", ".join(items_en) + "."

    if language.lower() == "english":
        if style.lower() == "dramatis":
            title = f"The Battle of Will: {player_name} vs {opponent}"
            content = (
                f"Under the blinding stadium lights, {player_name} stepped onto the pitch as a {position}, "
                f"carrying the entire team's dreams. The showdown against {opponent} was not just another match; "
                f"it was a war of endurance and character. {result_en}.\n\n"
                f"Across {minutes} grueling minutes, {player_name} fought for every loose ball, recording {goals} goal(s) "
                f"and {assists} decisive assist(s). Disciplinary records logged {yellow_cards} yellow and {red_cards} red card(s).{metrics_str_en}\n\n"
                f"The climax came during that unforgettable instant: \"{moment}\". When the final whistle blew, "
                f"it wasn't just numbers on a scoreboard—it was a chronicle of grit etched into football folklore."
            )
        elif style.lower() == "santai":
            title = f"Matchday Diary: Taking On {opponent}"
            content = (
                f"What a game day! {player_name} lined up as {position} against {opponent}, and right from the kickoff, "
                f"the banter and energy were unreal. The scoreboard sealed {result_en}.\n\n"
                f"Cruising through {minutes} minutes on the turf, {player_name} put on a show with {goals} goal(s) "
                f"and {assists} assist(s). Aside from {yellow_cards} yellow card(s), the highlight of the day was definitely: "
                f"\"{moment}\".{metrics_str_en}\n\n"
                f"Days like this remind us why we love weekend football. On to the next match!"
            )
        else: # Formal
            title = f"Post-Match Tactical Report: {player_name} vs {opponent}"
            content = (
                f"This report outlines the competitive fixture featuring {player_name} deployed as {position} "
                f"against {opponent}. The official match outcome concluded with {result_en}.\n\n"
                f"During the {minutes}-minute appearance, tactical metrics indicate significant involvement with {goals} goal(s) "
                f"and {assists} assist(s) contributed to the squad's offensive output. Disciplinary review indicates {yellow_cards} yellow and {red_cards} red card(s).{metrics_str_en}\n\n"
                f"Critical event documentation highlights: \"{moment}\". The aggregate performance demonstrates consistent strategic adherence."
            )
    else: # Bahasa Indonesia (Default)
        if style.lower() == "santai":
            title = f"Catatan Lapangan: Seru-seruan Lawan {opponent}"
            content = (
                f"Pertandingan kali ini beneran seru dan penuh tensi! Turun sebagai {position}, {player_name} langsung tancap gas "
                f"menghadapi {opponent}. Pertandingan akhirnya ditutup dengan {result_id}.\n\n"
                f"Main penuh determinasi selama {minutes} menit, {player_name} berhasil ngasih kontribusi nyata lewat {goals} gol "
                f"dan {assists} assist ciamik. Walaupun sempat kena {yellow_cards} kartu kuning, momen paling pecah di lapangan tetap saat: "
                f"\"{moment}\".{metrics_str_id}\n\n"
                f"Sepakbola emang soal keringat bareng kawan dan cerita yang nggak bakal lupa. Sampai jumpa di laga berikutnya!"
            )
        elif style.lower() == "formal":
            title = f"Laporan Taktikal Pertandingan: {player_name} Menghadapi {opponent}"
            content = (
                f"Dokumentasi resmi laga antara tim yang diperkuat oleh {player_name} (posisi: {position}) "
                f"menghadapi {opponent}. Pertandingan berakhir dengan {result_id}.\n\n"
                f"Berdasarkan analisis statistik performa selama {minutes} menit pertandingan, pemain mencatatkan kontribusi {goals} gol "
                f"dan {assists} assist. Aspek kedisiplinan mencatat {yellow_cards} kartu kuning dan {red_cards} kartu merah.{metrics_str_id}\n\n"
                f"Peristiwa penting yang terekam dalam pertandingan ini meliputi: \"{moment}\". Data ini tersimpan resmi dalam histori evaluasi berkala."
            )
        else: # Dramatis (Default UC-020)
            title = f"Gema Lapangan Hijau: Perjuangan {player_name} Bersama {team_name} Melawan {opponent}"
            content = (
                f"Di bawah gemuruh atmosfer lapangan dan sorotan lampu stadion, {player_name} melangkah tegap mengemban peran sebagai {position} "
                f"bersama skuad {team_name}. Pertarungan menghadapi {opponent} bukan sekadar laga 90 menit biasa, melainkan panggung pembuktian harga diri. "
                f"{result_id}.\n\n"
                f"Sepanjang {minutes} menit berpeluh keringat dan beradu fisik di setiap jengkal rumput, {player_name} mengukir sumbangsih {goals} gol "
                f"serta {assists} umpan matang penentu. Catatan tensi laga menorehkan {yellow_cards} kartu kuning.{metrics_str_id}\n\n"
                f"Detik paling menggetarkan jiwa meledak pada momen krusial: \"{moment}\". Peluit panjang wasit boleh saja menyudahi pertandingan, "
                f"namun semangat juang membela {team_name} ini akan abadi dalam catatan sejarah KickDiary."
            )


    return {"title": title, "content": content, "engine": "Smart Fallback Engine"}


def get_active_gemini_key() -> str:
    """
    Membaca GEMINI_API_KEY secara dinamis dari file .env terlebih dahulu
    sehingga perubahan di file .env langsung terbaca tanpa perlu restart server.
    """
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line_s = line.strip()
                    if line_s.startswith("GEMINI_API_KEY="):
                        val = line_s.split("=", 1)[1].strip().strip('"').strip("'")
                        if val:
                            return val
        except Exception:
            pass
    if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
        return settings.GEMINI_API_KEY.strip()
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    return ""


def get_active_openrouter_key() -> str:
    if settings.OPENROUTER_API_KEY and settings.OPENROUTER_API_KEY.strip():
        return settings.OPENROUTER_API_KEY.strip()
    env_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if env_key:
        return env_key
    return ""


def _call_openrouter_chain(prompt: str, timeout_sec: float = 15.0) -> tuple[str, str]:
    """
    Cadangan Multi-Model Gratis melalui OpenRouter (Opsi 2 + Opsi 3A).
    Mencoba daftar model berurutan dari OPENROUTER_MODELS di .env (misal Llama 3.3 70B -> Gemma 3 27B -> openrouter/free).
    """
    import urllib.request
    import urllib.error
    import json

    or_key = get_active_openrouter_key()
    if not or_key:
        raise RuntimeError("OPENROUTER_API_KEY belum dikonfigurasi.")

    raw_models = (settings.OPENROUTER_MODELS or os.environ.get("OPENROUTER_MODELS") or "").strip()
    models = [m.strip() for m in raw_models.split(",") if m.strip()] or [
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "openrouter/free",
    ]

    last_err = None
    for model_name in models:
        payload = json.dumps({
            "model": model_name,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.85,
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {or_key}",
                "HTTP-Referer": "http://localhost:3000",
                "X-Title": "KICKDIARY 26",
                "User-Agent": "KickDiary/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                choices = body.get("choices") or []
                if choices:
                    content = (choices[0].get("message") or {}).get("content") or ""
                    if content.strip():
                        used_model = body.get("model") or model_name
                        return content.strip(), f"openrouter:{used_model}"
        except urllib.error.HTTPError as he:
            err_body = he.read().decode("utf-8", errors="ignore")
            last_err = f"{model_name} -> HTTP {he.code}: {err_body[:180]}"
            continue
        except Exception as e:
            last_err = f"{model_name} -> {e}"
            continue

    raise RuntimeError(f"OpenRouter rantai model gagal ({last_err})")


def _call_gemini_flash(prompt: str) -> tuple[str, str]:
    """
    Memanggil REST API resmi dari Gemini API (utama sesuai SRS/SDD) dengan fallback otomatis
    ke OpenRouter Multi-Model Free Chain apabila Gemini terkena rate-limit/timeout/error.
    """
    import urllib.request
    import urllib.error
    import json

    api_key = get_active_gemini_key()

    # Dukungan cadangan jika menggunakan API Key pengujian alternatif
    if api_key.startswith("gsk_"):
        url = "https://api.groq.com/openai/v1/chat/completions"
        payload = json.dumps({
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": "Anda adalah jurnalis sepakbola profesional KICKDIARY."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.75
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                "User-Agent": "KickDiary/1.0"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"].strip(), "gemini-compatible-llm"

    candidate_models = [
        "gemini-3-flash-preview",
        "gemini-3.1-flash-lite",
        "gemini-3.1-flash-lite-preview",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
    ]

    last_err = None
    if api_key:
        for model_name in candidate_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            payload = json.dumps({
                "contents": [
                    {
                        "parts": [{"text": prompt}]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.95
                }
            }).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    candidates = body.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts and parts[0].get("text"):
                            return parts[0]["text"].strip(), model_name
            except urllib.error.HTTPError as he:
                err_body = he.read().decode("utf-8", errors="ignore")
                try:
                    err_msg = json.loads(err_body).get("error", {}).get("message", err_body)
                except Exception:
                    err_msg = err_body
                last_err = f"HTTP {he.code}: {err_msg}"
                if "free tier is not available for this project" in err_msg.lower() or "api_key_invalid" in err_msg.lower() or "api key not valid" in err_msg.lower():
                    break
                continue
            except Exception as e:
                last_err = str(e)
                continue

    # Prioritas 2: Fallback otomatis ke OpenRouter Multi-Model Free Chain jika dikonfigurasi
    if get_active_openrouter_key() and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            return _call_openrouter_chain(prompt, timeout_sec=15.0)
        except Exception as or_err:
            last_err = f"Gemini: {last_err} | OpenRouter: {or_err}"

    raise RuntimeError(f"LLM API menolak request ({last_err})")


def generate_match_story_narrative(
    player_name: str,
    match_data: Dict[str, Any],
    custom_metrics_data: List[Dict[str, Any]],
    narrative_style: str = "Dramatis",
    language: str = "Indonesia"
) -> Dict[str, str]:
    """
    Eksekutor AI Narasi (Gemini API dengan fallback cerdas).
    Sesuai FR-015, UC-020, NFR-002 (waktu < 60 detik), NFR-014 (akurasi gaya narasi & bahasa).
    """
    # Coba hubungkan ke Gemini API jika GEMINI_API_KEY tersedia
    if get_active_gemini_key() and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            import random
            angles = [
                "Soroti atmosfer stadion, ketegangan sejak peluit awal, dan ledakan emosi pada momen puncak.",
                "Soroti sudut pandang perjuangan personal, kerja keras di tiap lini, serta determinasi tanpa henti.",
                "Soroti jalannya laga layaknya liputan eksklusif majalah sepakbola dunia dengan diksi yang segar dan orisinal.",
                "Soroti kontribusi krusial sang pemain dalam mematahkan perlawanan lawan dan mengunci hasil akhir.",
            ]
            chosen_angle = random.choice(angles)
            lang_instruction = (
                "Write the ENTIRE title and story 100% in ENGLISH (translate any Indonesian phrases in Memorable Moment naturally into English)."
                if language.lower() == "english"
                else "Tuliskan SELURUH judul dan isi cerita 100% dalam BAHASA INDONESIA."
            )
            prompt = f"""
            Anda adalah seorang jurnalis olahraga manusia yang menulis ulasan pertandingan sepakbola untuk pembaca umum.
            
            TUGAS:
            Tuliskan kisah pertandingan ini seperti tulisan reportase majalah olahraga manusia asli, bukan bahasa mesin atau robot.
            
            DATA PERTANDINGAN:
            Nama Pemain: {player_name}
            Tim Pemain: {match_data.get('team_name', 'Tim Anda')}
            Posisi Bermain: {match_data.get('position')}
            Lawan: {match_data.get('opponent')}
            Waktu Pertandingan: {match_data.get('match_date')} pukul {match_data.get('match_time', '15:30')}
            Skor Akhir: {match_data.get('score_home')} lawan {match_data.get('score_away')}
            Menit Bermain: {match_data.get('minutes_played')} menit
            Statistik: {match_data.get('goals')} gol, {match_data.get('assists')} assist
            Kartu Pelanggaran: {match_data.get('yellow_cards')} kuning, {match_data.get('red_cards')} merah
            Catatan Momen Menarik: {match_data.get('memorable_moment')}
            Metrik Tambahan: {custom_metrics_data}
            
            PANDUAN GAYA PENULISAN MANUSIA:
            1. Gaya Narasi: {narrative_style} (Dramatis/Formal/Santai)
            2. Bahasa: {language} — {lang_instruction}
            3. Fokus Cerita: {chosen_angle}
            4. HINDARI gaya bahasa klise robotik. Jangan pakai frasa kaku seperti "ini bukan sekadar angka", "terukir dalam catatan sejarah", "di bawah sorotan lampu stadion". Tulislah dengan kalimat yang luwes dan dinamis seperti reporter manusia.
            5. HINDARI penggunaan tanda hubung strip "-" untuk menyambung anak kalimat atau tanda em-dash (—). Gunakan koma atau titik. Tanda hubung strip "-" HANYA boleh dipakai untuk kata ulang bahasa Indonesia seperti "teman-teman", "laga-laga", atau "mati-matian".
            6. Jangan buat daftar poin (bullet points). Tulis dalam 2 sampai 3 paragraf narasi mengalir yang enak dibaca.
            7. Tulis judul di baris pertama diawali kata "JUDUL: " (tanpa tanda kutip, tanpa tanda strip), lalu lanjutkan dengan isi cerita di baris berikutnya.
            """
            
            text, used_model = _call_gemini_flash(prompt)
            
            lines = text.split("\n", 1)
            raw_title = lines[0].replace("JUDUL:", "").replace("TITLE:", "").replace("**", "").replace("#", "").strip().strip('"').strip("'")
            raw_title = _clean_natural_text(raw_title)
            title = raw_title if raw_title else f"Pertandingan Menghadapi {match_data.get('opponent')}"
            
            raw_content = lines[1] if len(lines) > 1 else text
            content = _clean_natural_text(raw_content)
            
            return {"title": title, "content": content, "engine": f"Gemini AI ({used_model})"}
        except Exception as e:
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                raise RuntimeError("Gagal generate story, silakan coba lagi") from e
            return _generate_fallback_narrative(player_name, match_data, custom_metrics_data, narrative_style, language)

    # Jika belum ada API key, gunakan langsung narrative fallback engine
    return _generate_fallback_narrative(player_name, match_data, custom_metrics_data, narrative_style, language)


def generate_season_review_narrative(
    player_name: str,
    season_name: str,
    matches_list: List[Dict[str, Any]],
    narrative_style: str = "Dramatis",
    language: str = "Indonesia"
) -> Dict[str, str]:
    """
    UC-021 Generate Season Review.
    Merangkum seluruh data pertandingan dalam satu musim menjadi narasi kilas balik karir (FR-016).
    """
    total_matches = len(matches_list)
    total_goals = sum(m.get("goals", 0) for m in matches_list)
    total_assists = sum(m.get("assists", 0) for m in matches_list)
    total_minutes = sum(m.get("minutes_played", 0) for m in matches_list)
    wins = sum(1 for m in matches_list if m.get("score_home", 0) > m.get("score_away", 0))
    draws = sum(1 for m in matches_list if m.get("score_home", 0) == m.get("score_away", 0))
    losses = sum(1 for m in matches_list if m.get("score_home", 0) < m.get("score_away", 0))
    opponents = ", ".join(list(dict.fromkeys(m.get("opponent", "Lawan") for m in matches_list))[:5])

    if get_active_gemini_key() and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            prompt = f"""
            Anda adalah seorang jurnalis olahraga manusia yang menulis artikel kilas balik musim (Season Review) sepakbola.
            
            Tuliskan artikel ini dengan bahasa manusia asli yang mengalir hangat, berwawasan, dan tidak kaku seperti robot.
            
            DATA MUSIM:
            Nama Pemain: {player_name}
            Label Musim: {season_name}
            Catatan Pertandingan: Total {total_matches} laga (Menang: {wins}, Imbang: {draws}, Tumbang: {losses})
            Menit Bermain: {total_minutes} menit di lapangan
            Kontribusi: {total_goals} gol dan {total_assists} assist
            Lawan-lawan yang Pernah Dihadapi: {opponents}
            
            PANDUAN GAYA PENULISAN:
            1. Gaya Narasi: {narrative_style} (Dramatis/Formal/Santai)
            2. Bahasa: {language}
            3. HINDARI bahasa robotik dan klise AI. Gunakan alur penceritaan yang natural.
            4. HINDARI simbol tanda hubung strip "-" untuk menyambung kalimat atau em-dash (—). Gunakan koma atau titik. Tanda strip HANYA boleh dipakai untuk kata ulang bahasa Indonesia seperti "rekan-rekan", "laga-laga".
            5. Tuliskan judul di baris pertama diawali kata "JUDUL: ", lalu lanjutkan dengan 2 sampai 3 paragraf narasi di baris berikutnya.
            """
            text, used_model = _call_gemini_flash(prompt)
            lines = text.split("\n", 1)
            raw_title = lines[0].replace("JUDUL:", "").replace("**", "").strip() if len(lines) > 0 else f"Kilas Balik {season_name}: {player_name}"
            raw_title = _clean_natural_text(raw_title)
            title = raw_title if raw_title else f"Kilas Balik {season_name}: {player_name}"
            
            raw_content = lines[1] if len(lines) > 1 else text
            content = _clean_natural_text(raw_content)
            return {"title": title, "content": content, "engine": f"Gemini AI ({used_model})"}
        except Exception as e:
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                raise RuntimeError("Gagal generate season review, silakan coba lagi") from e

    style_lower = narrative_style.lower()
    if language.lower() == "english":
        if style_lower == "formal":
            title = f"Annual Performance Evaluation ({season_name}): {player_name}"
            content = (
                f"This comprehensive seasonal review documents the active involvement of {player_name} "
                f"across {total_matches} official fixtures, accumulating {total_minutes} minutes on the pitch during {season_name}. "
                f"Competing against opponents including {opponents}, the squad recorded {wins} win(s), {draws} draw(s), and {losses} defeat(s).\n\n"
                f"In terms of offensive output, {player_name} contributed {total_goals} goal(s) and {total_assists} assist(s) "
                f"(averaging {(total_goals + total_assists) / max(total_matches, 1):.1f} goal contributions per appearance). "
                f"This tactical consistency establishes the player as a key pillar of the squad throughout the campaign."
            )
        elif style_lower == "santai":
            title = f"Season Rewind ({season_name}): Unforgettable Football Days with {player_name}!"
            content = (
                f"What a ride {season_name} has been! Throughout the campaign, {player_name} laced up the boots "
                f"for {total_matches} matches ({total_minutes} total minutes) going toe-to-toe against {opponents}.\n\n"
                f"The team wrapped up the run with {wins} win(s), {draws} draw(s), and {losses} loss(es). Up front, "
                f"{player_name} delivered {total_goals} goal(s) and {total_assists} assist(s)! Thanks for all the sweat, great goals, and memories this season—onward to the next!"
            )
        else:
            title = f"Chronicles of Glory ({season_name}): The Footsteps of {player_name}"
            content = (
                f"A true football season is never measured by how easy the journey feels, but by the resilience shown every matchday. "
                f"Across {season_name}, {player_name} carved an unforgettable chapter through {total_matches} heroic appearances and {total_minutes} minutes of relentless devotion.\n\n"
                f"Facing fierce rivals such as {opponents}, the campaign yielded {wins} memorable victory(ies), {draws} tense draw(s), and {losses} hard lesson(s). "
                f"With {total_goals} goal(s) and {total_assists} decisive assist(s), {player_name} stood as the heartbeat of the attack—etching {season_name} permanently into the KickDiary Hall of Fame."
            )
    else:
        if style_lower == "formal":
            title = f"Evaluasi Performa Tahunan ({season_name}): {player_name}"
            content = (
                f"Laporan komprehensif evaluasi musim {season_name} mencatat keterlibatan aktif {player_name} "
                f"dalam {total_matches} pertandingan resmi dengan akumulasi waktu bermain mencapai {total_minutes} menit. "
                f"Sepanjang periode kompetisi menghadapi {opponents}, tim membukukan rekor {wins} kemenangan, {draws} hasil imbang, dan {losses} kekalahan.\n\n"
                f"Dari sisi produktivitas lini serang, {player_name} menyumbangkan total {total_goals} gol dan {total_assists} assist "
                f"(rata-rata {(total_goals + total_assists) / max(total_matches, 1):.1f} kontribusi gol per laga). "
                f"Konsistensi taktikal ini menempatkan sang pemain sebagai pilar utama skuad sepanjang musim."
            )
        elif style_lower == "santai":
            title = f"Kilas Balik {season_name}: Musim Penuh Cerita Bareng {player_name}!"
            content = (
                f"Tak terasa {season_name} sudah lewat dengan segudang cerita seru! Sepanjang musim ini, {player_name} sudah turun merumput "
                f"sebanyak {total_matches} kali ({total_minutes} menit) melawan tim-tim tangguh seperti {opponents}.\n\n"
                f"Rekornya pun mantap: {wins} kali menang, {draws} seri, dan {losses} kalah. Soal urusan bobol gawang lawan, "
                f"{player_name} sukses mengemas {total_goals} gol plus {total_assists} assist! Terima kasih untuk semua keringat dan gol indah musim ini, saatnya menatap musim depan!"
            )
        else:
            title = f"Kronik Kejayaan {season_name}: Jejak Langkah {player_name} Sepanjang Musim"
            content = (
                f"Sebuah musim bukan diukur dari seberapa mudah perjalanan dilalui, melainkan dari ketangguhan bangkit di setiap pekan pertandingan. "
                f"Sepanjang {season_name}, {player_name} telah menorehkan tinta emas lewat {total_matches} penampilan heroik dengan total {total_minutes} menit perjuangan tanpa lelah.\n\n"
                f"Menghadapi rival-rival sengit seperti {opponents}, sang pemain mengantarkan tim meraih {wins} kemenangan bersejarah, {draws} hasil imbang, dan {losses} pelajaran berharga. "
                f"Torehan {total_goals} gol serta {total_assists} assist menjadi bukti nyata betapa krusialnya peran {player_name} sebagai motor serangan. "
                f"Musim {season_name} kini resmi terpatri abadi di dalam arsip kehormatan KickDiary."
            )

    return {"title": title, "content": content, "engine": "Smart Fallback Engine"}


def generate_football_diary_narrative(
    player_profile: dict,
    season_stats: list,
    custom_stats: list,
    season_label: str = "Semua Musim",
    narrative_style: str = "Dramatis",
    language: str = "Indonesia",
) -> dict:
    """
    Menghasilkan narasi AI untuk UC-012 Generate Football Diary Pemain (SRS Hal. 29-30, FR-011).
    Menggabungkan identitas Transfermarkt, statistik performa FBRef, dan data tambahan manual (D8).
    """
    player_name = player_profile.get("name", "Pemain Profesional")
    club = player_profile.get("club") or "Klub Profesional"
    position = player_profile.get("position") or "Pemain"
    nationality = player_profile.get("nationality") or "-"
    age = player_profile.get("age")
    market_value = player_profile.get("market_value") or "-"

    total_apps = sum(int(s.get("appearances", 0) or 0) for s in season_stats)
    total_goals = sum(int(s.get("goals", 0) or 0) for s in season_stats)
    total_assists = sum(int(s.get("assists", 0) or 0) for s in season_stats)
    seasons_text = ", ".join(
        f"{s.get('season')} ({s.get('club') or club}: {s.get('appearances', 0)} laga, {s.get('goals', 0)} gol, {s.get('assists', 0)} assist, rating {s.get('rating', '-')})"
        for s in season_stats
    ) or "Belum ada catatan statistik musim eksternal"

    custom_text = ", ".join(
        f"{c.get('metric_name')}: {c.get('metric_value')} ({c.get('season')})"
        for c in custom_stats
    ) or "Tidak ada data tambahan manual"

    api_key = get_active_gemini_key()
    if api_key and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            prompt = (
                f"Anda adalah jurnalis sepakbola profesional untuk platform KICKDIARY.\n"
                f"Tuliskan artikel Football Diary perjalanan karir pemain profesional berikut dalam bahasa {language} "
                f"dengan gaya narasi {narrative_style}.\n"
                f"Format output: Baris pertama adalah JUDUL singkat menarik (tanpa simbol # atau *), "
                f"lalu baris kosong, diikuti 3 paragraf narasi utuh yang mengalir alami.\n\n"
                f"DATA PROFIL PEMAIN:\n"
                f"- Nama: {player_name}\n"
                f"- Klub: {club}\n"
                f"- Posisi: {position}\n"
                f"- Kebangsaan: {nationality}\n"
                f"- Usia: {age or '-'}\n"
                f"- Nilai Pasar: {market_value}\n"
                f"- Fokus Musim: {season_label}\n"
                f"- Statistik Performa Per Musim: {seasons_text}\n"
                f"- Data Tambahan Manual Pengguna: {custom_text}\n"
            )
            full_text, used_model = _call_gemini_flash(prompt)
            lines = [ln.strip() for ln in full_text.split("\n") if ln.strip()]
            title = _clean_natural_text(lines[0]) if lines else f"Football Diary: {player_name}"
            raw_content = "\n\n".join(lines[1:]) if len(lines) > 1 else full_text
            content = _clean_natural_text(raw_content)
            return {"title": title, "content": content, "engine": f"Gemini AI ({used_model})"}
        except Exception as e:
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                raise RuntimeError("Gagal generate story, coba lagi") from e

    style_lower = (narrative_style or "dramatis").lower()
    extra_note_id = f" Catatan tambahan yang turut disorot meliputi {custom_text}." if custom_stats else ""
    extra_note_en = f" Additional highlighted metrics include {custom_text}." if custom_stats else ""

    if (language or "indonesia").lower() == "english":
        if style_lower == "formal":
            title = f"Career Dossier & Football Diary: {player_name} ({season_label})"
            content = (
                f"This official Football Diary documents the professional trajectory of {player_name}, "
                f"a {position} representing {club} and hailing from {nationality} with an estimated market valuation of {market_value}.\n\n"
                f"Across the recorded period ({season_label}), {player_name} registered {total_apps} appearance(s), "
                f"contributing {total_goals} goal(s) and {total_assists} assist(s). Detailed seasonal records show: {seasons_text}.{extra_note_en}\n\n"
                f"The consistent statistical output underscores {player_name}'s tactical value and enduring influence on the pitch."
            )
        elif style_lower == "santai":
            title = f"Football Diary: The Awesome Journey of {player_name}!"
            content = (
                f"Let's talk about {player_name}! Playing as a {position} for {club} and representing {nationality}, "
                f"this star carries a market value of {market_value} and keeps fans on the edge of their seats.\n\n"
                f"Looking at the numbers for {season_label}, {player_name} clocked {total_apps} match(es) with {total_goals} goal(s) and {total_assists} assist(s). "
                f"Season breakdown: {seasons_text}.{extra_note_en}\n\n"
                f"Every time {player_name} steps onto the grass, you know something special is about to happen!"
            )
        else:
            title = f"Echoes of Greatness: The Football Diary of {player_name}"
            content = (
                f"Under the dazzling stadium floodlights, few names command the pitch quite like {player_name}. "
                f"Carrying the pride of {nationality} in the colours of {club}, the {position} valued at {market_value} has forged a legacy written in grit and brilliance.\n\n"
                f"Throughout {season_label}, every touch told a story: {total_apps} fierce appearance(s), {total_goals} electrifying goal(s), and {total_assists} decisive assist(s). "
                f"The campaign chronicle records: {seasons_text}.{extra_note_en}\n\n"
                f"From roaring crowds to unforgettable milestones, {player_name}'s journey stands etched forever in the annals of modern football."
            )
    else:
        if style_lower == "formal":
            title = f"Profil & Football Diary Resmi: {player_name} ({season_label})"
            content = (
                f"Dokumen Football Diary ini merangkum perjalanan karier profesional {player_name}, pemain berposisi {position} "
                f"yang membela {club} berkebangsaan {nationality} dengan estimasi nilai pasar {market_value}.\n\n"
                f"Pada periode evaluasi ({season_label}), {player_name} mencatatkan total {total_apps} penampilan "
                f"dengan kontribusi {total_goals} gol dan {total_assists} assist. Rincian statistik musim meliputi: {seasons_text}.{extra_note_id}\n\n"
                f"Konsistensi performa tersebut menegaskan peran krusial {player_name} dalam skema taktik tim di level kompetitif."
            )
        elif style_lower == "santai":
            title = f"Football Diary: Cerita Seru Perjalanan Karier {player_name}!"
            content = (
                f"Siapa yang tidak kenal {player_name}? Pemain {position} andalan {club} asal {nationality} ini "
                f"punya nilai pasar {market_value} dan selalu sukses bikin penonton terpukau di lapangan.\n\n"
                f"Kalau kita intip statistiknya di {season_label}, {player_name} tampil dalam {total_apps} laga dengan torehan {total_goals} gol dan {total_assists} assist! "
                f"Rekam jejak per musimnya: {seasons_text}.{extra_note_id}\n\n"
                f"Dengan gaya main yang konsisten dan penuh determinasi, kisah {player_name} memang selalu seru buat diikuti!"
            )
        else:
            title = f"Jejak Sang Bintang: Football Diary Perjalanan {player_name}"
            content = (
                f"Di bawah sorot lampu stadion dan gemuruh ribuan suporter, nama {player_name} berdiri sebagai simbol dedikasi di lapangan hijau. "
                f"Membawa kebanggaan {nationality} bersama {club}, sosok {position} bernilai pasar {market_value} ini terus mengukir babak demi babak yang tak terlupakan.\n\n"
                f"Sepanjang periode {season_label}, setiap menit perjuangan berbuah nyata lewat {total_apps} penampilan penuh determinasi, {total_goals} gol gemilang, serta {total_assists} assist penentu. "
                f"Catatan sejarah musim merekam: {seasons_text}.{extra_note_id}\n\n"
                f"Perjalanan ini bukan sekadar deretan angka statistik, melainkan kisah nyata ketangguhan {player_name} yang kini abadi di arsip KickDiary."
            )

    return {"title": title, "content": content, "engine": "Smart Fallback Engine"}


def generate_club_story_narrative(
    club_data: dict,
    season_name: str = "Musim 2025/2026",
    aggregated_matches: list | None = None,
    narrative_style: str = "Formal",
    language: str = "Indonesia",
) -> dict:
    """
    Menghasilkan narasi AI untuk UC-013 Generate Club Story (SRS Hal. 30-31, FR-012, Paket Tim).
    Mendukung data klub dari Data Klub Cache (D7) maupun agregasi 1 musim penuh dari Match Router klub.
    """
    club_name = club_data.get("name", "Klub Sepakbola")
    league = club_data.get("league") or "-"
    country = club_data.get("country") or "-"
    stadium = club_data.get("stadium") or "-"
    history_summary = club_data.get("history_summary") or ""
    trophies = club_data.get("trophies") or ""
    key_moments = club_data.get("key_moments") or ""
    key_squad = club_data.get("key_squad") or ""
    season_record = club_data.get("season_record") or ""

    match_agg_text = ""
    if aggregated_matches:
        total_m = len(aggregated_matches)
        wins = sum(1 for m in aggregated_matches if m.get("score_home", 0) > m.get("score_away", 0))
        draws = sum(1 for m in aggregated_matches if m.get("score_home", 0) == m.get("score_away", 0))
        losses = total_m - wins - draws
        gf = sum(int(m.get("score_home", 0) or 0) for m in aggregated_matches)
        ga = sum(int(m.get("score_away", 0) or 0) for m in aggregated_matches)
        opponents = ", ".join(sorted(list({m.get("opponent", "-") for m in aggregated_matches}))[:6])
        match_agg_text = (
            f"Agregasi {total_m} pertandingan klub ({wins} menang, {draws} seri, {losses} kalah; "
            f"selisih gol {gf}-{ga}) menghadapi antara lain {opponents}."
        )

    api_key = get_active_gemini_key()
    if api_key and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            prompt = (
                f"Anda adalah jurnalis sepakbola dan penulis naskah media klub resmi untuk platform KICKDIARY.\n"
                f"Tuliskan narasi Club Story untuk {club_name} ({season_name}) dalam bahasa {language} "
                f"dengan gaya narasi {narrative_style} (siap dipublikasikan di website resmi klub atau dijadikan naskah video rekap musim).\n"
                f"Format output: Baris pertama adalah JUDUL artikel menarik (tanpa simbol # atau *), "
                f"diikuti baris kosong, lalu 3 paragraf narasi lengkap yang utuh.\n\n"
                f"DATA KLUB:\n"
                f"- Nama Klub: {club_name} ({league}, {country})\n"
                f"- Stadion: {stadium}\n"
                f"- Sejarah: {history_summary}\n"
                f"- Trofi: {trophies}\n"
                f"- Momen Penting: {key_moments}\n"
                f"- Skuad Inti: {key_squad}\n"
                f"- Rekor Musim: {season_record}\n"
                f"- Agregasi Match Klub 1 Musim: {match_agg_text or 'Tidak disertakan'}\n"
            )
            full_text, used_model = _call_gemini_flash(prompt)
            lines = [ln.strip() for ln in full_text.split("\n") if ln.strip()]
            title = _clean_natural_text(lines[0]) if lines else f"Club Story: {club_name}"
            raw_content = "\n\n".join(lines[1:]) if len(lines) > 1 else full_text
            content = _clean_natural_text(raw_content)
            return {"title": title, "content": content, "engine": f"Gemini AI ({used_model})"}
        except Exception as e:
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                raise RuntimeError("Gagal generate story") from e

    style_lower = (narrative_style or "formal").lower()
    agg_suffix_id = f" Berdasarkan rekapitulasi pertandingan klub: {match_agg_text}" if match_agg_text else ""
    agg_suffix_en = f" Season match aggregation summary: {match_agg_text}" if match_agg_text else ""

    if (language or "indonesia").lower() == "english":
        if style_lower == "formal":
            title = f"Official Club Chronicle ({season_name}): {club_name}"
            content = (
                f"Competing in {league} ({country}) from their home ground at {stadium}, {club_name} continues to build upon a distinguished football heritage. "
                f"{history_summary or 'The club stands as a formidable institution in competitive football.'}\n\n"
                f"Across {season_name}, key squad pillars including {key_squad or 'the core first-team roster'} drove the campaign with a seasonal record of {season_record or 'strong competitive consistency'}. "
                f"Honours and defining milestones feature: {trophies or 'major domestic honours'} and {key_moments or 'memorable matchday triumphs'}.{agg_suffix_en}\n\n"
                f"This official Club Story serves as a documented editorial archive ready for club publications and season recap media."
            )
        elif style_lower == "santai":
            title = f"Club Story: The Unforgettable Season of {club_name} ({season_name})!"
            content = (
                f"What a season for {club_name} fans! Representing {league} ({country}) at {stadium}, "
                f"this club proved once again why supporters never stop singing.\n\n"
                f"Led by stars like {key_squad or 'an energetic squad'}, {club_name} delivered {season_record or 'plenty of thrilling matches'} "
                f"and added unforgettable chapters alongside {trophies or 'proud club silverware'} — especially {key_moments or 'those huge comeback wins'}.{agg_suffix_en}\n\n"
                f"Ready for the season recap video? {club_name} has given football media plenty to talk about!"
            )
        else:
            title = f"Roar of the Crest: The Epic Club Story of {club_name} ({season_name})"
            content = (
                f"Echoing through the stands of {stadium}, the emblem of {club_name} represents more than eleven players on grass—it embodies generations of passion across {country}. "
                f"{history_summary or 'Forged through decades of rivalry and triumph.'}\n\n"
                f"In {season_name}, warriors such as {key_squad or 'the fearless starting eleven'} carried the banner through {season_record or 'fierce battles'}, "
                f"illuminating the campaign with {key_moments or 'breathtaking nights'} and the legacy of {trophies or 'historic trophies'}.{agg_suffix_en}\n\n"
                f"The chronicle of {club_name} lives on—ready to inspire every supporter watching the season's final curtain call."
            )
    else:
        if style_lower == "formal":
            title = f"Laporan Jurnalistik & Club Story Resmi ({season_name}): {club_name}"
            content = (
                f"Berlaga di kompetisi {league} ({country}) dengan markas kebanggaan {stadium}, {club_name} kembali menegaskan identitasnya sebagai institusi sepakbola yang disegani. "
                f"{history_summary or 'Klub ini memiliki tradisi kompetitif yang kuat sepanjang sejarahnya.'}\n\n"
                f"Sepanjang {season_name}, tulang punggung skuad yang diperkuat {key_squad or 'para pemain inti'} mencatatkan performa {season_record or 'konsisten di berbagai pekan pertandingan'}. "
                f"Jejak prestasi dan momen krusial klub ditandai oleh raihan {trophies or 'berbagai gelar bergengsi'} serta {key_moments or 'kemenangan penting sepanjang musim'}.{agg_suffix_id}\n\n"
                f"Narasi resmi Club Story ini disusun sebagai dokumentasi editorial yang siap dipublikasikan pada situs resmi klub maupun naskah rekap media massa."
            )
        elif style_lower == "santai":
            title = f"Club Story: Perjalanan Seru {club_name} Sepanjang {season_name}!"
            content = (
                f"Musim {season_name} benar-benar penuh warna buat pendukung {club_name}! Bermain di {league} ({country}) dari markas {stadium}, "
                f"klub ini sukses menyuguhkan banyak laga tak terlupakan.\n\n"
                f"Digawangi nama-nama seperti {key_squad or 'skuad solid penuh semangat'}, {club_name} membukukan catatan {season_record or 'penampilan impresif'} "
                f"dan menambah cerita seru di balik koleksi {trophies or 'prestasi klub'}, terutama momen {key_moments or 'kemenangan dramatis'}.{agg_suffix_id}\n\n"
                f"Cocok banget buat dijadikan bahan konten artikel atau naskah video rekap perjalanan {club_name} musim ini!"
            )
        else:
            title = f"Gema Kebesaran Lambang di Dada: Club Story {club_name} ({season_name})"
            content = (
                f"Dari tribun megah {stadium} hingga sorak-sorai pendukung di seluruh penjuru {country}, nama {club_name} selalu menyalakan bara kebanggaan. "
                f"{history_summary or 'Dibangun di atas keringat, sejarah panjang, dan ambisi juara.'}\n\n"
                f"Di panggung {season_name} ({league}), barisan pilar utama seperti {key_squad or 'skuad terbaik klub'} bertarung habis-habisan menorehkan {season_record or 'rekor penuh determinasi'}. "
                f"Koleksi {trophies or 'trofi bersejarah'} dan detik-detik magis seperti {key_moments or 'kebangkitan heroik'} menjadi denyut nadi perjalanan mereka.{agg_suffix_id}\n\n"
                f"Inilah kisah abadi {club_name}—sebuah narasi epik yang siap menggetarkan setiap penonton di artikel resmi maupun video rekap akhir musim."
            )

    return {"title": title, "content": content, "engine": "Smart Fallback Engine"}



def _fallback_video_script_scenes(
    story_title: str,
    story_content: str,
    story_type: str,
    target_duration: int,
    video_style: str,
    language: str,
) -> List[Dict[str, Any]]:
    """
    Fallback terstruktur 5 scene untuk Naskah Video (Remotion JSON)
    ketika API AI sedang offline/limit atau saat berjalan di bawah pytest.
    """
    paragraphs = [p.strip() for p in re.split(r"\n+", story_content or "") if p.strip()]
    sentences: List[str] = []
    for p in paragraphs:
        for s in re.split(r"(?<=[.!?])\s+", p):
            if s.strip():
                sentences.append(s.strip())

    s1 = sentences[0] if len(sentences) > 0 else story_title
    s2 = sentences[1] if len(sentences) > 1 else s1
    s3 = sentences[2] if len(sentences) > 2 else s2
    s4 = sentences[3] if len(sentences) > 3 else (sentences[-1] if sentences else s1)

    total = max(20, min(120, int(target_duration or 60)))
    d1 = max(4, round(total * 0.12))
    d2 = max(6, round(total * 0.23))
    d3 = max(6, round(total * 0.25))
    d4 = max(6, round(total * 0.24))
    d5 = max(4, total - (d1 + d2 + d3 + d4))

    short_title = story_title.strip()
    if len(short_title) > 58:
        short_title = short_title[:55].rsplit(" ", 1)[0] + "..."

    if (language or "").lower() == "english":
        return [
            {
                "scene_number": 1,
                "scene_title": "HOOK",
                "duration_sec": d1,
                "on_screen_text": short_title.upper(),
                "voiceover": s1,
                "visual_cue": "Fast zoom-in stadium intro with bold gold headline kinetic text.",
            },
            {
                "scene_number": 2,
                "scene_title": "BUILD-UP",
                "duration_sec": d2,
                "on_screen_text": f"{story_type.upper()} • THE STORY BEGINS",
                "voiceover": s2,
                "visual_cue": "Smooth slide transition with dark stadium spotlight and lower-third label.",
            },
            {
                "scene_number": 3,
                "scene_title": "KEY STATS",
                "duration_sec": d3,
                "on_screen_text": "NUMBERS THAT DEFINE THE PITCH",
                "voiceover": s3,
                "visual_cue": "Animated football stat cards popping in sync with voiceover highlights.",
            },
            {
                "scene_number": 4,
                "scene_title": "CLIMAX",
                "duration_sec": d4,
                "on_screen_text": "THE DEFINING MOMENT",
                "voiceover": s4,
                "visual_cue": "Dramatic slow-motion B-roll cue with high-contrast gold subtitle bar.",
            },
            {
                "scene_number": 5,
                "scene_title": "OUTRO & CTA",
                "duration_sec": d5,
                "on_screen_text": "WHAT DO YOU THINK? COMMENT BELOW!",
                "voiceover": "Drop your thoughts in the comments and follow for more football stories!",
                "visual_cue": "Fade to KICKDIARY end-card with call-to-action prompt.",
            },
        ]

    return [
        {
            "scene_number": 1,
            "scene_title": "HOOK",
            "duration_sec": d1,
            "on_screen_text": short_title.upper(),
            "voiceover": s1,
            "visual_cue": "Zoom-in cepat latar stadion gelap dengan judul emas besar di tengah layar.",
        },
        {
            "scene_number": 2,
            "scene_title": "BUILD-UP",
            "duration_sec": d2,
            "on_screen_text": f"{story_type.upper()} • AWAL CERITA",
            "voiceover": s2,
            "visual_cue": "Transisi slide halus dengan sorotan lampu stadion dan badge kategori cerita.",
        },
        {
            "scene_number": 3,
            "scene_title": "STATISTIK KUNCI",
            "duration_sec": d3,
            "on_screen_text": "ANGKA YANG BICARA DI LAPANGAN",
            "voiceover": s3,
            "visual_cue": "Kartu angka & sorotan statistik muncul bergantian mengikuti ritme voiceover.",
        },
        {
            "scene_number": 4,
            "scene_title": "KLIMAKS",
            "duration_sec": d4,
            "on_screen_text": "MOMEN PENENTU",
            "voiceover": s4,
            "visual_cue": "Cuplikan B-Roll slow-motion dengan kontras tinggi dan subtitle tegas di bawah.",
        },
        {
            "scene_number": 5,
            "scene_title": "OUTRO & CTA",
            "duration_sec": d5,
            "on_screen_text": "SETUJU? TULIS DI KOMENTAR!",
            "voiceover": "Bagaimana menurut kamu soal kisah sepakbola ini? Tulis pendapatmu di kolom komentar dan ikuti untuk cerita berikutnya!",
            "visual_cue": "Fade out ke layar penutup KICKDIARY dengan ajakan komentar & follow.",
        },
    ]


def generate_video_script_from_story(
    story_title: str,
    story_content: str,
    story_type: str,
    aspect_ratio: str = "9:16",
    target_duration: int = 60,
    video_style: str = "Dramatis",
    language: str = "Indonesia",
) -> Dict[str, Any]:
    """
    Mengubah narasi cerita KICKDIARY menjadi Naskah Video Terstruktur (5 Scene JSON siap-Remotion).
    Hemat token (~300-500 token): AI hanya menghasilkan JSON scene, bukan kode HTML/React.
    Prioritas: Gemini -> OpenRouter Free Chain -> Smart Fallback lokal.
    """
    import json as _json

    fallback_scenes = _fallback_video_script_scenes(
        story_title=story_title,
        story_content=story_content,
        story_type=story_type,
        target_duration=target_duration,
        video_style=video_style,
        language=language,
    )

    if not os.environ.get("PYTEST_CURRENT_TEST"):
        has_ai = bool(get_active_gemini_key() or os.environ.get("OPENROUTER_API_KEY"))
        if has_ai:
            lang_label = "Bahasa Inggris (English)" if (language or "").lower() == "english" else "Bahasa Indonesia"
            platform_hint = "TikTok / Instagram Reels / YouTube Shorts (vertikal 9:16)" if aspect_ratio == "9:16" else "YouTube (horizontal 16:9)"
            prompt = (
                f"Anda adalah sutradara & penulis naskah video sepakbola profesional untuk {platform_hint}.\n"
                f"Ubah narasi cerita berikut menjadi tepat 5 adegan (scene) naskah video siap produksi "
                f"dengan total durasi sekitar {target_duration} detik, gaya {video_style}, dalam {lang_label}.\n\n"
                f"Judul Cerita: {story_title}\n"
                f"Jenis Cerita: {story_type}\n"
                f"Isi Narasi:\n{story_content[:2000]}\n\n"
                "Aturan ketat:\n"
                "- Buat tepat 5 scene berurutan: HOOK, BUILD-UP, STATISTIK KUNCI, KLIMAKS, OUTRO & CTA.\n"
                "- on_screen_text harus singkat, tajam, maksimal 8 kata (untuk teks animasi besar di layar).\n"
                "- voiceover harus alami, enak dibaca keras oleh kreator (1-2 kalimat per scene).\n"
                "- visual_cue berisi arahan B-Roll / animasi singkat.\n"
                "- Balas HANYA JSON valid tanpa markdown dengan format persis:\n"
                '{"scenes": [{"scene_number": 1, "scene_title": "HOOK", "duration_sec": 5, "on_screen_text": "...", "voiceover": "...", "visual_cue": "..."}]}'
            )
            try:
                reply, engine_used = _call_gemini_flash(prompt)
                m = re.search(r"\{.*\}", (reply or "").strip(), re.DOTALL)
                if m:
                    parsed = _json.loads(m.group(0))
                    raw_scenes = parsed.get("scenes") or []
                    cleaned: List[Dict[str, Any]] = []
                    for i, sc in enumerate(raw_scenes[:6], 1):
                        if not isinstance(sc, dict):
                            continue
                        vo = _clean_natural_text(str(sc.get("voiceover") or ""))
                        ost = _clean_natural_text(str(sc.get("on_screen_text") or ""))
                        vc = _clean_natural_text(str(sc.get("visual_cue") or ""))
                        stitle = str(sc.get("scene_title") or f"SCENE {i}").strip().upper()[:30]
                        try:
                            dur = max(3, min(30, int(sc.get("duration_sec") or 8)))
                        except Exception:
                            dur = 8
                        if vo and ost:
                            cleaned.append({
                                "scene_number": len(cleaned) + 1,
                                "scene_title": stitle,
                                "duration_sec": dur,
                                "on_screen_text": ost,
                                "voiceover": vo,
                                "visual_cue": vc or "Transisi stadion gelap dengan animasi teks emas.",
                            })
                    if len(cleaned) >= 3:
                        return {"scenes": cleaned, "engine": engine_used}
            except Exception:
                pass

    return {"scenes": fallback_scenes, "engine": "Smart Fallback Engine"}



def generate_player_match_spotlight_narrative(
    player_profile: Dict[str, Any],
    spotlight_data: Dict[str, Any],
    style: str = "Formal",
    language: str = "Indonesia",
) -> Dict[str, str]:
    """
    Menghasilkan ulasan/berita performa pemain profesional pada 1 pertandingan spesifik
    (Match Spotlight) untuk media massa & konten kreator (Bab 6.20).
    """
    player_name = player_profile.get("name", "Pemain")
    club = player_profile.get("club") or "Klubnya"
    position = player_profile.get("position") or "Pemain"
    opponent = spotlight_data.get("opponent", "Lawan")
    venue = (spotlight_data.get("venue") or "Home").strip()
    is_away = venue.lower() == "away"
    venue_desc_id = f"bermain tandang di markas {opponent}" if is_away else f"bermain kandang di stadion kebanggaan {club}"
    venue_desc_en = f"playing away at {opponent}'s home stadium" if is_away else f"playing at home in front of {club}'s supporters"
    competition = spotlight_data.get("competition") or "Kompetisi Resmi"
    match_date = spotlight_data.get("match_date") or "laga terbaru"
    score_team = int(spotlight_data.get("score_team") or 0)
    score_opp = int(spotlight_data.get("score_opponent") or 0)
    minutes = int(spotlight_data.get("minutes_played") or 90)
    goals = int(spotlight_data.get("goals") or 0)
    assists = int(spotlight_data.get("assists") or 0)
    key_moment = (spotlight_data.get("key_moment") or "").strip()

    if not os.environ.get("PYTEST_CURRENT_TEST"):
        has_ai = bool(get_active_gemini_key() or os.environ.get("OPENROUTER_API_KEY"))
        if has_ai:
            lang_label = "Bahasa Inggris (English)" if (language or "").lower() == "english" else "Bahasa Indonesia"
            prompt = (
                f"Anda adalah jurnalis olahraga profesional. Tulis ulasan berita performa 1 laga (Player Match Spotlight) "
                f"dengan gaya {style} dalam {lang_label} (3 paragraf padat siap tayang untuk media massa / naskah konten).\n\n"
                f"Pemain: {player_name} ({position}, {club})\n"
                f"Pertandingan: {club} {score_team}-{score_opp} {opponent} ({competition}, {match_date})\n"
                f"Status Lokasi: {'Tandang (Away) di markas ' + opponent if is_away else 'Kandang (Home) di stadion markas ' + club}\n"
                f"Statistik Laga: {minutes} menit bermain, {goals} gol, {assists} assist.\n"
                f"Momen Kunci: {key_moment or 'Kontribusi krusial sepanjang pertandingan.'}\n\n"
                "Aturan: Sesuaikan latar atmosfer stadion dengan status Kandang/Tandang di atas. Tanpa markdown (** atau ##), tanpa bullet point, bahasa alami jurnalisme olahraga.\n"
                "Format balasan:\nJUDUL: <judul berita tajam>\nISI:\n<3 paragraf ulasan>"
            )
            try:
                reply, engine_used = _call_gemini_flash(prompt)
                text = (reply or "").strip()
                if "JUDUL:" in text and "ISI:" in text:
                    parts = text.split("ISI:", 1)
                    title = _clean_natural_text(parts[0].replace("JUDUL:", "").strip())
                    content = _clean_natural_text(parts[1].strip())
                    if title and len(content) > 60:
                        return {"title": title, "content": content, "engine": engine_used}
            except Exception:
                pass

    # Fallback cerdas
    if (language or "").lower() == "english":
        title = f"Match Spotlight: {player_name} vs {opponent} ({score_team}-{score_opp})"
        moment_line = f" The standout highlight arrived when {key_moment}." if key_moment else ""
        content = (
            f"In the {competition} fixture on {match_date}, {player_name} lined up as a {position} for {club}, "
            f"{venue_desc_en} against {opponent}, with the match finishing {score_team}-{score_opp}.\n\n"
            f"Across {minutes} minutes on the pitch, {player_name} made a decisive impact by registering "
            f"{goals} goal(s) and {assists} assist(s).{moment_line}\n\n"
            f"This single-match spotlight captures {player_name}'s immediate influence and offers a ready-to-publish "
            f"angle for post-match media coverage and creator breakdown videos."
        )
    else:
        title = f"Sorotan Laga: Performa {player_name} Saat {club} Hadapi {opponent} ({score_team}-{score_opp})"
        moment_line = f" Momen paling mencuri perhatian terjadi saat {key_moment}." if key_moment else ""
        content = (
            f"Pada laga {competition} ({match_date}), {player_name} turun memperkuat {club} di posisi {position}, "
            f"{venue_desc_id} menghadapi {opponent} yang berakhir dengan skor {score_team}-{score_opp}.\n\n"
            f"Tampil selama {minutes} menit, {player_name} mencatatkan kontribusi nyata lewat {goals} gol "
            f"dan {assists} assist untuk timnya.{moment_line}\n\n"
            f"Ulasan cepat satu laga ini merangkum dampak langsung {player_name} di atas lapangan, siap diolah "
            f"menjadi artikel berita pasca-laga maupun naskah video analisis cepat."
        )

    return {"title": title, "content": content, "engine": "Smart Fallback Engine"}
