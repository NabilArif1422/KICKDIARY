"use client";

import React, { useEffect, useRef, useState } from "react";
import {
    apiFetch,
    ClubItem,
    ClubMatchItem,
    CustomMetric,
    MatchItem,
    PlayerProfileDetail,
    PlayerSearchItem,
    PlayerSearchResponse,
    StoryItem,
} from "@/lib/api";
import {
    FOOTBALL_METRICS_CATALOG,
    FOOTBALL_POSITIONS,
} from "@/lib/footballOptions";

interface PlayViewProps {
    subMode: "amatir" | "pro";
    onChangeSubMode: (mode: "amatir" | "pro") => void;
    userPosition: string;
    matches: MatchItem[];
    metrics: CustomMetric[];
    lang: "id" | "en";
    onNotify: (msg: string, type: "success" | "error" | "info") => void;
    onRefreshData: () => Promise<void>;
    onStoryCreated: (story: StoryItem) => void;
}

export default function PlayView({
    subMode,
    onChangeSubMode,
    userPosition,
    matches,
    metrics,
    lang,
    onNotify,
    onRefreshData,
    onStoryCreated,
}: PlayViewProps) {
    // --- STATE KARIR AMATIR (PERTANDINGAN & METRIK) ---
    const [editingId, setEditingId] = useState<number | null>(null);
    const [matchDate, setMatchDate] = useState(
        new Date().toISOString().split("T")[0]
    );
    const [matchTime, setMatchTime] = useState("15:30");
    const [teamName, setTeamName] = useState("Garuda FC");
    const [opponent, setOpponent] = useState("");
    const [scoreHome, setScoreHome] = useState("0");
    const [scoreAway, setScoreAway] = useState("0");
    const [positionChange, setPositionChange] = useState("");
    const [minutesPlayed, setMinutesPlayed] = useState("90");
    const [goals, setGoals] = useState("0");
    const [assists, setAssists] = useState("0");
    const [yellowCards, setYellowCards] = useState("0");
    const [redCards, setRedCards] = useState("0");
    const [memorableMoment, setMemorableMoment] = useState("");
    const [metricInputs, setMetricInputs] = useState<Record<number, string>>({});
    const [savingMatch, setSavingMatch] = useState(false);

    // Filter daftar pertandingan (UC-015: Filter lawan & periode bulan)
    const [filterOpponent, setFilterOpponent] = useState("");
    const [filterPeriod, setFilterPeriod] = useState("");
    const [confirmDeleteMatchId, setConfirmDeleteMatchId] = useState<number | null>(null);

    // Kelola Metrik Kustom
    const [showMetricModal, setShowMetricModal] = useState(false);
    const [selectedCatalogMetric, setSelectedCatalogMetric] = useState(
        FOOTBALL_METRICS_CATALOG[0].name
    );
    const [newMetricName, setNewMetricName] = useState(FOOTBALL_METRICS_CATALOG[0].name);
    const [newMetricUnit, setNewMetricUnit] = useState(FOOTBALL_METRICS_CATALOG[0].unit);
    const [metricSuggestions, setMetricSuggestions] = useState<Array<{ name: string; unit: string }>>([]);
    const [showMetricSuggestions, setShowMetricSuggestions] = useState(false);
    const [confirmDeleteMetricId, setConfirmDeleteMetricId] = useState<number | null>(null);

    // Generate Story & Season Review
    const [narrativeStyle, setNarrativeStyle] = useState<"Dramatis" | "Formal" | "Santai">("Dramatis");
    const [storyLanguage, setStoryLanguage] = useState<"Indonesia" | "English">("Indonesia");
    const [generatingId, setGeneratingId] = useState<number | null>(null);
    const [showSeasonModal, setShowSeasonModal] = useState(false);
    const [seasonName, setSeasonName] = useState("Musim 2026");
    const [seasonStart, setSeasonStart] = useState("");
    const [seasonEnd, setSeasonEnd] = useState("");
    const [generatingSeason, setGeneratingSeason] = useState(false);

    // --- STATE PEMAIN PROFESIONAL ---
    const [scoutQuery, setScoutQuery] = useState("");
    const [scoutLoading, setScoutLoading] = useState(false);
    const [scoutStatusMsg, setScoutStatusMsg] = useState<string | null>(null);
    const [scoutResults, setScoutResults] = useState<PlayerSearchItem[]>([]);
    const [showManualForm, setShowManualForm] = useState(false);
    const [manualName, setManualName] = useState("");
    const [manualClub, setManualClub] = useState("");
    const [manualPosition, setManualPosition] = useState<string>("ST - Striker");
    const [manualNationality, setManualNationality] = useState("Indonesia");
    const [manualMarketValue, setManualMarketValue] = useState("-");
    const [savingManual, setSavingManual] = useState(false);

    // --- STATE PROFIL LENGKAP PEMAIN (UC-010) & DATA TAMBAHAN INLINE (UC-011) ---
    const playerProfileRef = useRef<HTMLDivElement | null>(null);
    const [selectedPlayerProfile, setSelectedPlayerProfile] = useState<PlayerProfileDetail | null>(null);
    const [loadingPlayerProfile, setLoadingPlayerProfile] = useState(false);
    const [selectedPlayerSeason, setSelectedPlayerSeason] = useState<string>("all");
    const [showInlineStatForm, setShowInlineStatForm] = useState(false);
    const [inlineStatName, setInlineStatName] = useState("");
    const [inlineStatUnit, setInlineStatUnit] = useState<string | null>(null);
    const [inlineStatSuggestions, setInlineStatSuggestions] = useState<Array<{ name: string; unit: string }>>([]);
    const [showInlineSuggestions, setShowInlineSuggestions] = useState(false);
    const [inlineStatValue, setInlineStatValue] = useState("");
    const [savingInlineStat, setSavingInlineStat] = useState(false);

    // Fetch live typo & recommendation dropdown for Pemain Pro inline stat
    useEffect(() => {
        if (!showInlineStatForm) return;
        const q = inlineStatName.trim();
        const timer = setTimeout(async () => {
            try {
                const res = await apiFetch<{ suggestions: Array<{ name: string; unit: string }> }>(
                    `/api/metrics/suggest?q=${encodeURIComponent(q)}`
                );
                setInlineStatSuggestions(res.suggestions || []);
                const exact = (res.suggestions || []).find(
                    (s) => s.name.toLowerCase() === q.toLowerCase()
                );
                setInlineStatUnit(exact ? exact.unit : null);
            } catch {
                setInlineStatSuggestions([]);
            }
        }, 180);
        return () => clearTimeout(timer);
    }, [inlineStatName, showInlineStatForm]);

    // Fetch live typo & recommendation dropdown for Custom Metric modal (UC-018)
    useEffect(() => {
        if (!showMetricModal || selectedCatalogMetric !== "__custom__") return;
        const q = newMetricName.trim();
        const timer = setTimeout(async () => {
            try {
                const res = await apiFetch<{ suggestions: Array<{ name: string; unit: string }> }>(
                    `/api/metrics/suggest?q=${encodeURIComponent(q)}`
                );
                setMetricSuggestions(res.suggestions || []);
                const exact = (res.suggestions || []).find(
                    (s) => s.name.toLowerCase() === q.toLowerCase()
                );
                if (exact) {
                    setNewMetricUnit(exact.unit);
                } else {
                    setNewMetricUnit("Otomatis");
                }
            } catch {
                setMetricSuggestions([]);
            }
        }, 180);
        return () => clearTimeout(timer);
    }, [newMetricName, showMetricModal, selectedCatalogMetric]);

    // --- STATE GENERATE FOOTBALL DIARY PEMAIN (UC-012) & ULASAN 1 LAGA (MATCH SPOTLIGHT) ---
    const [diaryStyle, setDiaryStyle] = useState<"Dramatis" | "Formal" | "Santai">("Dramatis");
    const [diaryLanguage, setDiaryLanguage] = useState<"Indonesia" | "English">("Indonesia");
    const [generatingDiary, setGeneratingDiary] = useState(false);
    const [refreshingPlayerStats, setRefreshingPlayerStats] = useState(false);
    const [proStoryTab, setProStoryTab] = useState<"diary" | "spotlight">("diary");
    const [spotOpponent, setSpotOpponent] = useState("");
    const [spotVenue, setSpotVenue] = useState<"Home" | "Away">("Home");
    const [spotCompetition, setSpotCompetition] = useState("Liga");
    const [spotDate, setSpotDate] = useState(new Date().toISOString().split("T")[0]);
    const [spotScoreTeam, setSpotScoreTeam] = useState("2");
    const [spotScoreOpp, setSpotScoreOpp] = useState("1");
    const [spotMinutes, setSpotMinutes] = useState("90");
    const [spotGoals, setSpotGoals] = useState("1");
    const [spotAssists, setSpotAssists] = useState("0");
    const [spotMoment, setSpotMoment] = useState("");
    const [spotStyle, setSpotStyle] = useState<"Formal" | "Dramatis" | "Santai">("Formal");
    const [spotLanguage, setSpotLanguage] = useState<"Indonesia" | "English">("Indonesia");
    const [generatingSpotlight, setGeneratingSpotlight] = useState(false);

    // --- STATE STUDIO KLUB / GENERATE CLUB STORY (UC-013 - PAKET TIM) ---
    const [showClubStudio, setShowClubStudio] = useState(false);
    const [clubsList, setClubsList] = useState<ClubItem[]>([]);
    const [clubSearch, setClubSearch] = useState("");
    const [loadingClubs, setLoadingClubs] = useState(false);
    const [selectedClub, setSelectedClub] = useState<ClubItem | null>(null);
    const [clubSeasonName, setClubSeasonName] = useState("Musim 2025/2026");
    const [includeClubMatches, setIncludeClubMatches] = useState(false);
    const [clubStyle, setClubStyle] = useState<"Dramatis" | "Formal" | "Santai">("Formal");
    const [clubLanguage, setClubLanguage] = useState<"Indonesia" | "English">("Indonesia");
    const [generatingClubStory, setGeneratingClubStory] = useState(false);
    const [showAddClubForm, setShowAddClubForm] = useState(false);
    const [newClubName, setNewClubName] = useState("");
    const [newClubLeague, setNewClubLeague] = useState("");
    const [newClubRecord, setNewClubRecord] = useState("");
    const [newClubHistory, setNewClubHistory] = useState("");
    const [savingClub, setSavingClub] = useState(false);
    const [clubMatches, setClubMatches] = useState<ClubMatchItem[]>([]);
    const [clubMatchDate, setClubMatchDate] = useState(new Date().toISOString().split("T")[0]);
    const [clubMatchOpponent, setClubMatchOpponent] = useState("");
    const [clubMatchScoreHome, setClubMatchScoreHome] = useState("0");
    const [clubMatchScoreAway, setClubMatchScoreAway] = useState("0");
    const [savingClubMatch, setSavingClubMatch] = useState(false);

    function sanitizeIntInput(raw: string): string {
        const cleaned = raw.replace(/\D/g, "");
        if (cleaned.length > 1 && cleaned.startsWith("0")) {
            return cleaned.replace(/^0+/, "") || "0";
        }
        return cleaned;
    }

    function resetMatchForm() {
        setEditingId(null);
        setMatchDate(new Date().toISOString().split("T")[0]);
        setMatchTime("15:30");
        setTeamName("Garuda FC");
        setOpponent("");
        setScoreHome("0");
        setScoreAway("0");
        setPositionChange("");
        setMinutesPlayed("90");
        setGoals("0");
        setAssists("0");
        setYellowCards("0");
        setRedCards("0");
        setMemorableMoment("");
        setMetricInputs({});
    }

    function startEditMatch(m: MatchItem) {
        setEditingId(m.id);
        setMatchDate(m.match_date);
        setMatchTime(m.match_time || "15:30");
        setTeamName(m.team_name || "Garuda FC");
        setOpponent(m.opponent);
        setScoreHome(String(m.score_home));
        setScoreAway(String(m.score_away));
        setPositionChange(m.position && m.position !== userPosition ? m.position : "");
        setMinutesPlayed(String(m.minutes_played));
        setGoals(String(m.goals));
        setAssists(String(m.assists));
        setYellowCards(String(m.yellow_cards));
        setRedCards(String(m.red_cards));
        setMemorableMoment(m.memorable_moment || "");
        const mvMap: Record<number, string> = {};
        (m.metric_values || []).forEach((mv) => {
            mvMap[mv.metric_id] = String(mv.value);
        });
        setMetricInputs(mvMap);
    }

    async function handleSaveMatch(e: React.FormEvent) {
        e.preventDefault();
        if (!matchDate) {
            onNotify(
                lang === "id" ? "Tanggal pertandingan wajib diisi." : "Match date is required.",
                "error"
            );
            return;
        }
        const parsedScoreHome = Number(scoreHome || 0);
        const parsedGoals = Number(goals || 0);
        const parsedAssists = Number(assists || 0);
        if (parsedGoals > parsedScoreHome) {
            onNotify(
                lang === "id"
                    ? "Jumlah gol pribadi tidak boleh melebihi skor tim."
                    : "Personal goals cannot exceed your team's score.",
                "error"
            );
            return;
        }
        if (parsedAssists > parsedScoreHome) {
            onNotify(
                lang === "id"
                    ? "Jumlah assist tidak boleh melebihi skor tim."
                    : "Assists cannot exceed your team's score.",
                "error"
            );
            return;
        }
        if (parsedGoals + parsedAssists > parsedScoreHome) {
            onNotify(
                lang === "id"
                    ? `Total gol (${parsedGoals}) + assist (${parsedAssists}) tidak boleh melebihi skor tim (${parsedScoreHome}), karena pemain tidak bisa memberi assist untuk golnya sendiri.`
                    : `Total goals (${parsedGoals}) + assists (${parsedAssists}) cannot exceed your team's score (${parsedScoreHome}).`,
                "error"
            );
            return;
        }
        setSavingMatch(true);
        const custom_metrics = Object.entries(metricInputs)
            .filter(([, val]) => val !== "" && !Number.isNaN(Number(val)))
            .map(([id, value]) => ({ metric_id: Number(id), value: Number(value) }));

        const payload = {
            match_date: matchDate,
            match_time: matchTime,
            team_name: teamName,
            opponent,
            score_home: Number(scoreHome || 0),
            score_away: Number(scoreAway || 0),
            position: positionChange || userPosition || "ST - Striker",
            minutes_played: Number(minutesPlayed || 90),
            goals: Number(goals || 0),
            assists: Number(assists || 0),
            yellow_cards: Number(yellowCards || 0),
            red_cards: Number(redCards || 0),
            memorable_moment: memorableMoment,
            narrative_language: storyLanguage,
            custom_metrics,
        };

        try {
            if (editingId) {
                await apiFetch(`/api/matches/${editingId}`, {
                    method: "PUT",
                    body: JSON.stringify(payload),
                });
                onNotify("Data pertandingan berhasil diperbarui!", "success");
            } else {
                await apiFetch("/api/matches", {
                    method: "POST",
                    body: JSON.stringify(payload),
                });
                onNotify("Data pertandingan berhasil disimpan!", "success");
            }
            resetMatchForm();
            await onRefreshData();
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menyimpan data.",
                "error"
            );
        } finally {
            setSavingMatch(false);
        }
    }

    async function handleDeleteMatch(id: number) {
        try {
            await apiFetch(`/api/matches/${id}`, { method: "DELETE" });
            onNotify("Pertandingan & story terkait berhasil dihapus.", "success");
            setConfirmDeleteMatchId(null);
            if (editingId === id) resetMatchForm();
            await onRefreshData();
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menghapus pertandingan.",
                "error"
            );
        }
    }

    async function handleAddMetric(e: React.FormEvent) {
        e.preventDefault();
        try {
            await apiFetch("/api/metrics", {
                method: "POST",
                body: JSON.stringify({ name: newMetricName, unit: newMetricUnit }),
            });
            setSelectedCatalogMetric(FOOTBALL_METRICS_CATALOG[0].name);
            setNewMetricName(FOOTBALL_METRICS_CATALOG[0].name);
            setNewMetricUnit(FOOTBALL_METRICS_CATALOG[0].unit);
            onNotify("Metrik kustom berhasil ditambahkan!", "success");
            await onRefreshData();
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menambah metrik.",
                "error"
            );
        }
    }

    async function handleDeleteMetric(metricId: number) {
        try {
            await apiFetch(`/api/metrics/${metricId}`, { method: "DELETE" });
            setConfirmDeleteMetricId(null);
            onNotify("Metrik kustom berhasil dihapus (data laga lama tetap aman).", "info");
            await onRefreshData();
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menghapus metrik, coba lagi.",
                "error"
            );
        }
    }

    async function handleGenerateStory(matchId: number) {
        setGeneratingId(matchId);
        try {
            const story = await apiFetch<StoryItem>("/api/stories/generate", {
                method: "POST",
                body: JSON.stringify({
                    match_id: matchId,
                    narrative_style: narrativeStyle,
                    language: storyLanguage,
                }),
            });
            onNotify("Match Story berhasil dibuat!", "success");
            await onRefreshData();
            onStoryCreated(story);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal generate story, coba lagi.",
                "error"
            );
        } finally {
            setGeneratingId(null);
        }
    }

    async function handleGenerateSeasonReview(e: React.FormEvent) {
        e.preventDefault();
        setGeneratingSeason(true);
        try {
            const story = await apiFetch<StoryItem>("/api/stories/season-review", {
                method: "POST",
                body: JSON.stringify({
                    season_name: seasonName,
                    start_date: seasonStart || undefined,
                    end_date: seasonEnd || undefined,
                    narrative_style: narrativeStyle,
                    language: storyLanguage,
                }),
            });
            setShowSeasonModal(false);
            onNotify("Season Review berhasil dibuat!", "success");
            await onRefreshData();
            onStoryCreated(story);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal generate Season Review.",
                "error"
            );
        } finally {
            setGeneratingSeason(false);
        }
    }

    async function handleSearchPlayers(e: React.FormEvent) {
        e.preventDefault();
        const keyword = scoutQuery.trim();
        if (keyword.length < 2) {
            onNotify("Masukkan minimal 2 karakter nama pemain.", "error");
            return;
        }
        setScoutLoading(true);
        setScoutStatusMsg(null);
        setScoutResults([]);
        try {
            const data = await apiFetch<PlayerSearchResponse>(
                `/api/players/search?q=${encodeURIComponent(keyword)}`
            );
            if (!data.results || data.results.length === 0) {
                setScoutStatusMsg(
                    data.message || "Pemain tidak ditemukan, coba nama lain"
                );
            } else {
                setScoutResults(data.results);
            }
        } catch (err) {
            setScoutStatusMsg(
                err instanceof Error ? err.message : "Gagal mencari pemain."
            );
        } finally {
            setScoutLoading(false);
        }
    }

    async function handleCreateManualPlayer(e: React.FormEvent) {
        e.preventDefault();
        setSavingManual(true);
        try {
            const created = await apiFetch<PlayerSearchItem>("/api/players/manual", {
                method: "POST",
                body: JSON.stringify({
                    name: manualName || scoutQuery,
                    club: manualClub || "Free Agent",
                    position: manualPosition || "Forward",
                    nationality: manualNationality || "Indonesia",
                    market_value: manualMarketValue || "-",
                }),
            });
            setScoutResults([created]);
            setScoutStatusMsg(null);
            setShowManualForm(false);
            setManualName("");
            setManualClub("");
            onNotify(`Pemain ${created.name} berhasil ditambahkan!`, "success");
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menambahkan pemain manual.",
                "error"
            );
        } finally {
            setSavingManual(false);
        }
    }

    async function handleOpenPlayerProfile(
        playerId: number,
        seasonFilter: string = "all",
        shouldScroll: boolean = false,
        silent: boolean = false
    ) {
        if (!silent) {
            setLoadingPlayerProfile(true);
            setShowInlineStatForm(false);
            setInlineStatName("");
            setInlineStatUnit(null);
            setInlineStatValue("");
        }
        if (shouldScroll) {
            setTimeout(() => {
                playerProfileRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
            }, 60);
        }
        try {
            const qs = seasonFilter && seasonFilter !== "all" ? `?season=${encodeURIComponent(seasonFilter)}` : "";
            const detail = await apiFetch<PlayerProfileDetail>(`/api/players/${playerId}${qs}`);
            setSelectedPlayerProfile(detail);
            setSelectedPlayerSeason(detail.selected_season || "all");
            if (shouldScroll) {
                setTimeout(() => {
                    playerProfileRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
                }, 100);
            }
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal memuat profil pemain.",
                "error"
            );
        } finally {
            if (!silent) {
                setLoadingPlayerProfile(false);
            }
        }
    }

    async function handleAddInlinePlayerStat(e: React.FormEvent) {
        e.preventDefault();
        if (!selectedPlayerProfile) return;
        const trimmedName = inlineStatName.trim();
        if (!trimmedName) {
            onNotify("Nama metrik wajib diisi", "error");
            return;
        }
        const trimmedVal = inlineStatValue.trim();
        if (!trimmedVal || Number.isNaN(Number(trimmedVal.replace(",", ".")))) {
            onNotify("Nilai harus berupa angka", "error");
            return;
        }

        setSavingInlineStat(true);
        try {
            await apiFetch(`/api/players/${selectedPlayerProfile.id}/custom-stats`, {
                method: "POST",
                body: JSON.stringify({
                    metric_name: trimmedName,
                    metric_value: trimmedVal,
                    season: selectedPlayerSeason === "all" ? "Semua Musim" : selectedPlayerSeason,
                }),
            });
            setInlineStatName("");
            setInlineStatValue("");
            setShowInlineStatForm(false);
            onNotify(
                lang === "id"
                    ? "Data statistik tambahan berhasil disimpan!"
                    : "Additional player stat saved!",
                "success"
            );
            await handleOpenPlayerProfile(selectedPlayerProfile.id, selectedPlayerSeason, false, true);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menyimpan data tambahan.",
                "error"
            );
        } finally {
            setSavingInlineStat(false);
        }
    }

    async function handleGenerateFootballDiary() {
        if (!selectedPlayerProfile) return;
        setGeneratingDiary(true);
        try {
            const story = await apiFetch<StoryItem>("/api/stories/football-diary", {
                method: "POST",
                body: JSON.stringify({
                    player_id: selectedPlayerProfile.id,
                    season: selectedPlayerSeason,
                    narrative_style: diaryStyle,
                    language: diaryLanguage,
                }),
            });
            onNotify(
                lang === "id"
                    ? `Football Diary untuk ${selectedPlayerProfile.name} berhasil dibuat!`
                    : `Football Diary for ${selectedPlayerProfile.name} generated!`,
                "success"
            );
            await onRefreshData();
            onStoryCreated(story);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal generate story, coba lagi",
                "error"
            );
        } finally {
            setGeneratingDiary(false);
        }
    }

    async function handleRefreshPlayerStats() {
        if (!selectedPlayerProfile) return;
        setRefreshingPlayerStats(true);
        try {
            const res = await apiFetch<{ updated?: boolean; message: string }>(
                `/api/players/${selectedPlayerProfile.id}/refresh`,
                { method: "POST" }
            );
            onNotify(res.message, res.updated === false ? "info" : "success");
            if (res.updated !== false) {
                await handleOpenPlayerProfile(selectedPlayerProfile.id, selectedPlayerSeason, false, true);
            }
        } catch (err) {
            onNotify(
                err instanceof Error
                    ? err.message
                    : lang === "id"
                        ? "Gagal memperbarui statistik pemain."
                        : "Failed to refresh player statistics.",
                "error"
            );
        } finally {
            setRefreshingPlayerStats(false);
        }
    }

    async function handleGeneratePlayerSpotlight(e: React.FormEvent) {
        e.preventDefault();
        if (!selectedPlayerProfile) return;
        const opp = spotOpponent.trim();
        if (opp.length < 2) {
            onNotify(lang === "id" ? "Nama tim lawan wajib diisi." : "Opponent team name is required.", "error");
            return;
        }
        setGeneratingSpotlight(true);
        try {
            const story = await apiFetch<StoryItem>("/api/stories/player-match-spotlight", {
                method: "POST",
                body: JSON.stringify({
                    player_id: selectedPlayerProfile.id,
                    opponent: opp,
                    venue: spotVenue,
                    competition: spotCompetition.trim() || "Liga",
                    match_date: spotDate || undefined,
                    score_team: Number(spotScoreTeam || 0),
                    score_opponent: Number(spotScoreOpp || 0),
                    minutes_played: Number(spotMinutes || 90),
                    goals: Number(spotGoals || 0),
                    assists: Number(spotAssists || 0),
                    key_moment: spotMoment.trim(),
                    narrative_style: spotStyle,
                    language: spotLanguage,
                }),
            });
            onNotify(
                lang === "id"
                    ? `Ulasan 1 laga ${selectedPlayerProfile.name} vs ${opp} berhasil dibuat!`
                    : `Match spotlight for ${selectedPlayerProfile.name} vs ${opp} generated!`,
                "success"
            );
            setSpotOpponent("");
            setSpotMoment("");
            await onRefreshData();
            onStoryCreated(story);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal membuat ulasan 1 laga.",
                "error"
            );
        } finally {
            setGeneratingSpotlight(false);
        }
    }

    async function handleLoadClubs(queryText: string = "") {
        setLoadingClubs(true);
        try {
            const qs = queryText.trim() ? `?q=${encodeURIComponent(queryText.trim())}` : "";
            const list = await apiFetch<ClubItem[]>(`/api/clubs${qs}`);
            setClubsList(list);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal memuat daftar klub.",
                "error"
            );
        } finally {
            setLoadingClubs(false);
        }
    }

    async function handleCreateClubManual(e: React.FormEvent) {
        e.preventDefault();
        setSavingClub(true);
        try {
            const created = await apiFetch<ClubItem>("/api/clubs", {
                method: "POST",
                body: JSON.stringify({
                    name: newClubName,
                    league: newClubLeague || "Kompetisi Resmi",
                    season_record: newClubRecord,
                    history_summary: newClubHistory,
                }),
            });
            setSelectedClub(created);
            setShowAddClubForm(false);
            setNewClubName("");
            setNewClubLeague("");
            setNewClubRecord("");
            setNewClubHistory("");
            await handleLoadClubs();
            onNotify(`Data klub ${created.name} berhasil disimpan!`, "success");
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menyimpan data klub.",
                "error"
            );
        } finally {
            setSavingClub(false);
        }
    }

    async function handleLoadClubMatches(clubId: number) {
        try {
            const list = await apiFetch<ClubMatchItem[]>(`/api/clubs/${clubId}/matches`);
            setClubMatches(list);
        } catch {
            setClubMatches([]);
        }
    }

    async function handleAddClubMatch(e: React.FormEvent) {
        e.preventDefault();
        if (!selectedClub) return;
        setSavingClubMatch(true);
        try {
            await apiFetch<ClubMatchItem>(`/api/clubs/${selectedClub.id}/matches`, {
                method: "POST",
                body: JSON.stringify({
                    match_date: clubMatchDate,
                    opponent: clubMatchOpponent,
                    score_home: Number(clubMatchScoreHome || 0),
                    score_away: Number(clubMatchScoreAway || 0),
                    competition: selectedClub.league || "Kompetisi Resmi",
                }),
            });
            setClubMatchOpponent("");
            setClubMatchScoreHome("0");
            setClubMatchScoreAway("0");
            await handleLoadClubMatches(selectedClub.id);
            onNotify("Pertandingan klub berhasil dicatat!", "success");
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal mencatat pertandingan klub.",
                "error"
            );
        } finally {
            setSavingClubMatch(false);
        }
    }

    async function handleGenerateClubStory() {
        if (!selectedClub) return;
        setGeneratingClubStory(true);
        try {
            const story = await apiFetch<StoryItem>("/api/stories/club-story", {
                method: "POST",
                body: JSON.stringify({
                    club_id: selectedClub.id,
                    season_name: clubSeasonName,
                    include_match_aggregation: includeClubMatches,
                    narrative_style: clubStyle,
                    language: clubLanguage,
                }),
            });
            onNotify(
                lang === "id"
                    ? `Club Story untuk ${selectedClub.name} berhasil dibuat!`
                    : `Club Story for ${selectedClub.name} generated!`,
                "success"
            );
            await onRefreshData();
            onStoryCreated(story);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal generate story",
                "error"
            );
        } finally {
            setGeneratingClubStory(false);
        }
    }

    const filteredMatches = matches.filter((m) => {
        const matchOpp = filterOpponent
            ? m.opponent.toLowerCase().includes(filterOpponent.toLowerCase())
            : true;
        const matchPer = filterPeriod
            ? (m.match_date || "").startsWith(filterPeriod)
            : true;
        return matchOpp && matchPer;
    });

    return (
        <div className="tab-view space-y-2.5">
            {/* Sub-Mode Bar */}
            <div className="fifa-glass-tile p-2.5 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                    <button
                        type="button"
                        onClick={() => onChangeSubMode("amatir")}
                        className={`px-4 py-2 font-fifa text-sm font-bold tracking-wider uppercase border transition ${subMode === "amatir"
                                ? "bg-amber-400 text-slate-950 border-amber-300"
                                : "bg-black/40 text-slate-300 border-white/15 hover:text-white"
                            }`}
                    >
                        {lang === "id" ? "KARIR AMATIR (CATAT LAGA)" : "AMATEUR CAREER"}
                    </button>
                    <button
                        type="button"
                        onClick={() => {
                            setShowClubStudio(false);
                            onChangeSubMode("pro");
                        }}
                        className={`px-4 py-2 font-fifa text-sm font-bold tracking-wider uppercase border transition ${subMode === "pro" && !showClubStudio
                                ? "bg-amber-400 text-slate-950 border-amber-300"
                                : "bg-black/40 text-slate-300 border-white/15 hover:text-white"
                            }`}
                    >
                        {lang === "id" ? "PEMAIN PROFESIONAL" : "PRO PLAYER SCOUT"}
                    </button>
                    <button
                        type="button"
                        onClick={() => {
                            onChangeSubMode("pro");
                            setShowClubStudio(true);
                            handleLoadClubs(clubSearch);
                        }}
                        className={`px-4 py-2 font-fifa text-sm font-bold tracking-wider uppercase border transition ${showClubStudio
                                ? "bg-cyan-400 text-slate-950 border-cyan-300"
                                : "bg-black/40 text-cyan-200 border-cyan-400/30 hover:text-white"
                            }`}
                    >
                        {lang === "id" ? "STUDIO KLUB (PAKET TIM)" : "CLUB STUDIO (TEAM TIER)"}
                    </button>
                </div>

                {subMode === "amatir" && (
                    <div className="flex items-center gap-2">
                        <button
                            type="button"
                            onClick={() => setShowMetricModal(true)}
                            className="px-3 py-1.5 bg-white/10 hover:bg-white/20 text-white font-fifa text-xs font-bold uppercase tracking-wider border border-white/15"
                        >
                            {lang === "id" ? "+ KELOLA METRIK KUSTOM" : "+ CUSTOM METRICS"}
                        </button>
                        <button
                            type="button"
                            onClick={() => setShowSeasonModal(true)}
                            className="px-3 py-1.5 bg-cyan-500/20 hover:bg-cyan-500/40 text-cyan-200 font-fifa text-xs font-bold uppercase tracking-wider border border-cyan-400/40"
                        >
                            SEASON REVIEW
                        </button>
                    </div>
                )}
            </div>

            {/* SUB-MODE A: KARIR AMATIR */}
            {subMode === "amatir" ? (
                <div className="grid grid-cols-12 gap-2">
                    {/* Panel Kiri: Form Pertandingan (Tanpa hover kuning agar nyaman diisi) */}
                    <div className="col-span-12 lg:col-span-5 fifa-glass-tile p-5">
                        <div className="flex items-center justify-between border-b border-white/10 pb-2 mb-4">
                            <h2 className="font-fifa font-bold text-2xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                                {editingId
                                    ? lang === "id"
                                        ? "UBAH DATA LAGA"
                                        : "EDIT MATCH"
                                    : lang === "id"
                                        ? "CATAT PERTANDINGAN"
                                        : "LOG NEW MATCH"}
                            </h2>
                            {editingId && (
                                <button
                                    type="button"
                                    onClick={resetMatchForm}
                                    className="px-2.5 py-1 bg-rose-500/20 text-rose-200 border border-rose-400/40 text-xs font-bold uppercase"
                                >
                                    {lang === "id" ? "Batal Edit" : "Cancel"}
                                </button>
                            )}
                        </div>

                        <form onSubmit={handleSaveMatch} className="space-y-3 text-xs">
                            <div className="grid grid-cols-2 gap-2">
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Tanggal" : "Date"}
                                    </label>
                                    <input
                                        type="date"
                                        required
                                        value={matchDate}
                                        onChange={(e) => setMatchDate(e.target.value)}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2.5 py-2 focus:border-amber-400"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Waktu Kick-Off" : "Kick-Off Time"}
                                    </label>
                                    {(() => {
                                        const [rawH, rawM] = (matchTime || "15:30").split(":");
                                        const h24 = Math.min(23, Math.max(0, Number(rawH) || 0));
                                        const mmVal = (rawM || "30").padStart(2, "0");
                                        if (lang === "id") {
                                            return (
                                                <div className="flex items-center bg-black/60 border border-white/20 focus-within:border-amber-400 px-2">
                                                    <select
                                                        aria-label="Jam"
                                                        value={String(h24).padStart(2, "0")}
                                                        onChange={(e) => setMatchTime(`${e.target.value}:${mmVal}`)}
                                                        className="flex-1 bg-transparent text-white py-2 text-center font-semibold focus:outline-none cursor-pointer"
                                                    >
                                                        {Array.from({ length: 24 }, (_, h) => String(h).padStart(2, "0")).map((hh) => (
                                                            <option key={hh} value={hh} className="bg-slate-900 text-white">{hh}</option>
                                                        ))}
                                                    </select>
                                                    <span className="text-amber-300 font-bold px-1">:</span>
                                                    <select
                                                        aria-label="Menit"
                                                        value={mmVal}
                                                        onChange={(e) => setMatchTime(`${String(h24).padStart(2, "0")}:${e.target.value}`)}
                                                        className="flex-1 bg-transparent text-white py-2 text-center font-semibold focus:outline-none cursor-pointer"
                                                    >
                                                        {Array.from({ length: 60 }, (_, m) => String(m).padStart(2, "0")).map((mm) => (
                                                            <option key={mm} value={mm} className="bg-slate-900 text-white">{mm}</option>
                                                        ))}
                                                    </select>
                                                </div>
                                            );
                                        }
                                        const period = h24 >= 12 ? "PM" : "AM";
                                        const h12 = h24 % 12 === 0 ? 12 : h24 % 12;
                                        const setEnTime = (nextH12: number, nextMm: string, nextPeriod: string) => {
                                            let converted = nextH12 % 12;
                                            if (nextPeriod === "PM") converted += 12;
                                            setMatchTime(`${String(converted).padStart(2, "0")}:${nextMm}`);
                                        };
                                        return (
                                            <div className="flex items-center bg-black/60 border border-white/20 focus-within:border-amber-400 px-1.5">
                                                <select
                                                    aria-label="Hour"
                                                    value={String(h12).padStart(2, "0")}
                                                    onChange={(e) => setEnTime(Number(e.target.value), mmVal, period)}
                                                    className="flex-1 bg-transparent text-white py-2 text-center font-semibold focus:outline-none cursor-pointer"
                                                >
                                                    {Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, "0")).map((hh) => (
                                                        <option key={hh} value={hh} className="bg-slate-900 text-white">{hh}</option>
                                                    ))}
                                                </select>
                                                <span className="text-amber-300 font-bold px-0.5">:</span>
                                                <select
                                                    aria-label="Minute"
                                                    value={mmVal}
                                                    onChange={(e) => setEnTime(h12, e.target.value, period)}
                                                    className="flex-1 bg-transparent text-white py-2 text-center font-semibold focus:outline-none cursor-pointer"
                                                >
                                                    {Array.from({ length: 60 }, (_, m) => String(m).padStart(2, "0")).map((mm) => (
                                                        <option key={mm} value={mm} className="bg-slate-900 text-white">{mm}</option>
                                                    ))}
                                                </select>
                                                <select
                                                    aria-label="AM/PM"
                                                    value={period}
                                                    onChange={(e) => setEnTime(h12, mmVal, e.target.value)}
                                                    className="bg-transparent text-amber-300 py-2 pl-1 font-bold focus:outline-none cursor-pointer"
                                                >
                                                    <option value="AM" className="bg-slate-900 text-white">AM</option>
                                                    <option value="PM" className="bg-slate-900 text-white">PM</option>
                                                </select>
                                            </div>
                                        );
                                    })()}
                                </div>
                            </div>

                            <div className="grid grid-cols-2 gap-2">
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Tim Kamu" : "Your Team"}
                                    </label>
                                    <input
                                        type="text"
                                        required
                                        value={teamName}
                                        onChange={(e) => setTeamName(e.target.value)}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2.5 py-2 focus:border-amber-400"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Lawan" : "Opponent"}
                                    </label>
                                    <input
                                        type="text"
                                        required
                                        placeholder="Elang FC"
                                        value={opponent}
                                        onChange={(e) => setOpponent(e.target.value)}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2.5 py-2 focus:border-amber-400"
                                    />
                                </div>
                            </div>

                            <div className="grid grid-cols-2 gap-2 bg-black/40 p-2.5 border border-white/10">
                                <div>
                                    <label className="block text-amber-300 font-bold mb-1 uppercase">
                                        {lang === "id" ? "Skor Tim" : "Home Score"}
                                    </label>
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        required
                                        value={scoreHome}
                                        onChange={(e) => setScoreHome(sanitizeIntInput(e.target.value))}
                                        className="w-full bg-black/70 border border-amber-400/40 text-white font-fifa text-lg text-center py-1"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-bold mb-1 uppercase">
                                        {lang === "id" ? "Skor Lawan" : "Away Score"}
                                    </label>
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        required
                                        value={scoreAway}
                                        onChange={(e) => setScoreAway(sanitizeIntInput(e.target.value))}
                                        className="w-full bg-black/70 border border-white/20 text-white font-fifa text-lg text-center py-1"
                                    />
                                </div>
                            </div>

                            <div className="grid grid-cols-2 gap-2">
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Posisi Utama (Profil)" : "Profile Position"}
                                    </label>
                                    <input
                                        type="text"
                                        readOnly
                                        value={userPosition}
                                        className="w-full bg-black/40 border border-white/15 text-amber-300 font-semibold px-2.5 py-1.5 cursor-not-allowed"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Perubahan Posisi (Opsional)" : "Position Change (Optional)"}
                                    </label>
                                    <select
                                        value={positionChange}
                                        onChange={(e) => setPositionChange(e.target.value)}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2 py-1.5"
                                    >
                                        <option value="">
                                            {lang === "id" ? "Tidak ada (Sesuai Profil)" : "None (Use Profile)"}
                                        </option>
                                        {FOOTBALL_POSITIONS.map((pos) => (
                                            <option key={pos} value={pos}>
                                                {pos}
                                            </option>
                                        ))}
                                    </select>
                                </div>
                            </div>

                            <div className="grid grid-cols-2 gap-2">
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Menit Bermain" : "Minutes"}
                                    </label>
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        required
                                        value={minutesPlayed}
                                        onChange={(e) => setMinutesPlayed(sanitizeIntInput(e.target.value))}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2 py-1.5 text-center"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Gol" : "Goals"}
                                    </label>
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        required
                                        value={goals}
                                        onChange={(e) => setGoals(sanitizeIntInput(e.target.value))}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2 py-1.5 text-center"
                                    />
                                </div>
                            </div>

                            <div className="grid grid-cols-3 gap-2">
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        Assist
                                    </label>
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        value={assists}
                                        onChange={(e) => setAssists(sanitizeIntInput(e.target.value))}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2 py-1.5 text-center"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "K. Kuning" : "Yellow"}
                                    </label>
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        value={yellowCards}
                                        onChange={(e) => setYellowCards(sanitizeIntInput(e.target.value))}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2 py-1.5 text-center"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "K. Merah" : "Red"}
                                    </label>
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        value={redCards}
                                        onChange={(e) => setRedCards(sanitizeIntInput(e.target.value))}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2 py-1.5 text-center"
                                    />
                                </div>
                            </div>

                            {/* Field Metrik Kustom Dinamis */}
                            {metrics.length > 0 && (
                                <div className="p-2.5 bg-black/30 border border-white/10 space-y-2">
                                    <p className="text-[11px] font-bold uppercase text-cyan-300">
                                        {lang === "id" ? "Metrik Kustom" : "Custom Metrics"}
                                    </p>
                                    <div className="grid grid-cols-2 gap-2">
                                        {metrics.map((met) => (
                                            <div key={met.id}>
                                                <label className="block text-[11px] text-slate-300 mb-0.5">
                                                    {met.name} ({met.unit})
                                                </label>
                                                <input
                                                    type="text"
                                                    inputMode="decimal"
                                                    value={metricInputs[met.id] ?? ""}
                                                    onChange={(e) =>
                                                        setMetricInputs((prev) => ({
                                                            ...prev,
                                                            [met.id]: e.target.value.replace(/[^0-9.]/g, ""),
                                                        }))
                                                    }
                                                    className="w-full bg-black/60 border border-white/20 text-white px-2 py-1"
                                                />
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}

                            <div>
                                <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                    {lang === "id" ? "Momen Berkesan" : "Memorable Moment"}
                                </label>
                                <textarea
                                    rows={2}
                                    value={memorableMoment}
                                    onChange={(e) => setMemorableMoment(e.target.value)}
                                    placeholder={
                                        lang === "id"
                                            ? "Gol penentu menit 88..."
                                            : "Winning goal at 88th minute..."
                                    }
                                    className="w-full bg-black/60 border border-white/20 text-white px-2.5 py-1.5 resize-none"
                                />
                            </div>

                            <button
                                type="submit"
                                disabled={savingMatch}
                                className="fifa-btn-action w-full py-2.5 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-base uppercase tracking-wider disabled:opacity-60"
                            >
                                {savingMatch
                                    ? lang === "id"
                                        ? "MENYIMPAN..."
                                        : "SAVING..."
                                    : editingId
                                        ? lang === "id"
                                            ? "PERBARUI DATA LAGA"
                                            : "UPDATE MATCH"
                                        : lang === "id"
                                            ? "SIMPAN PERTANDINGAN"
                                            : "SAVE MATCH"}
                            </button>
                        </form>
                    </div>

                    {/* Panel Kanan: Daftar Pertandingan & Generator Story */}
                    <div className="col-span-12 lg:col-span-7 fifa-glass-tile p-5 flex flex-col justify-between">
                        <div>
                            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3 mb-3">
                                <h3 className="font-fifa font-bold text-2xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                                    {lang === "id" ? "DAFTAR PERTANDINGAN" : "MATCH HISTORY"} (
                                    {filteredMatches.length})
                                </h3>
                                <div className="flex flex-wrap items-center gap-2">
                                    <div className="flex items-center gap-1.5 bg-black/60 border border-white/20 px-2.5 py-1">
                                        <span className="text-[11px] font-semibold uppercase text-amber-300 whitespace-nowrap">
                                            {lang === "id" ? "Filter Bulan:" : "Month:"}
                                        </span>
                                        <input
                                            type="month"
                                            value={filterPeriod}
                                            onChange={(e) => setFilterPeriod(e.target.value)}
                                            aria-label={lang === "id" ? "Filter Periode Bulan" : "Filter by Month"}
                                            className="bg-transparent text-white text-xs focus:outline-none"
                                        />
                                    </div>
                                    <input
                                        type="text"
                                        value={filterOpponent}
                                        onChange={(e) => setFilterOpponent(e.target.value)}
                                        placeholder={
                                            lang === "id" ? "Filter nama lawan..." : "Filter opponent..."
                                        }
                                        className="bg-black/60 border border-white/20 text-white text-xs px-3 py-1.5 w-44 focus:border-amber-400"
                                    />
                                    {(filterPeriod || filterOpponent) && (
                                        <button
                                            type="button"
                                            onClick={() => {
                                                setFilterPeriod("");
                                                setFilterOpponent("");
                                            }}
                                            className="px-2 py-1.5 bg-white/10 hover:bg-white/20 text-slate-200 text-xs uppercase font-fifa"
                                        >
                                            {lang === "id" ? "Reset" : "Reset"}
                                        </button>
                                    )}
                                </div>
                            </div>

                            {/* Pemilih Gaya & Bahasa Story */}
                            <div className="flex flex-wrap items-center gap-2 mb-3 p-2.5 bg-black/40 border border-white/10 text-xs">
                                <span className="font-bold uppercase text-amber-300">
                                    {lang === "id" ? "Pengaturan Narasi:" : "Story Settings:"}
                                </span>
                                <select
                                    value={narrativeStyle}
                                    onChange={(e) =>
                                        setNarrativeStyle(
                                            e.target.value as "Dramatis" | "Formal" | "Santai"
                                        )
                                    }
                                    className="bg-black/70 border border-white/20 text-white px-2 py-1"
                                >
                                    <option value="Dramatis">{lang === "id" ? "Dramatis" : "Dramatic"}</option>
                                    <option value="Formal">Formal</option>
                                    <option value="Santai">{lang === "id" ? "Santai" : "Casual"}</option>
                                </select>
                                <select
                                    value={storyLanguage}
                                    onChange={(e) =>
                                        setStoryLanguage(
                                            e.target.value as "Indonesia" | "English"
                                        )
                                    }
                                    className="bg-black/70 border border-white/20 text-white px-2 py-1"
                                >
                                    <option value="Indonesia">Indonesia</option>
                                    <option value="English">English</option>
                                </select>
                            </div>

                            {filteredMatches.length === 0 ? (
                                <div className="py-12 text-center text-sm text-slate-300 border border-white/10 bg-black/30">
                                    {lang === "id"
                                        ? "Belum ada data pertandingan, silakan input terlebih dahulu"
                                        : "No match records found yet. Add your first match on the left."}
                                </div>
                            ) : (
                                <div className="space-y-2 max-h-[430px] overflow-y-auto pr-1">
                                    {filteredMatches.map((m) => {
                                        const isWin = m.score_home > m.score_away;
                                        const isDraw = m.score_home === m.score_away;
                                        const badge = isWin
                                            ? { txt: lang === "id" ? "M" : "W", cls: "bg-emerald-600" }
                                            : isDraw
                                                ? { txt: lang === "id" ? "S" : "D", cls: "bg-amber-500 text-slate-950" }
                                                : { txt: lang === "id" ? "K" : "L", cls: "bg-rose-600" };

                                        return (
                                            <div
                                                key={m.id}
                                                className="bg-black/50 p-3 border border-white/10 flex flex-wrap items-center justify-between gap-2"
                                            >
                                                <div className="flex items-center gap-3">
                                                    <span
                                                        className={`w-7 h-7 font-fifa font-bold text-sm flex items-center justify-center ${badge.cls}`}
                                                    >
                                                        {badge.txt}
                                                    </span>
                                                    <div>
                                                        <div className="font-fifa font-bold text-base text-white uppercase">
                                                            {m.team_name || "Tim"} {m.score_home} - {m.score_away} {m.opponent}
                                                        </div>
                                                        <div className="text-xs text-slate-300 tabular-nums">
                                                            {m.match_date} • {m.goals} {lang === "id" ? "Gol" : "Goals"} • {m.assists} {lang === "id" ? "Assist" : "Assists"} • {m.minutes_played} {lang === "id" ? "Menit" : "Min"}
                                                        </div>
                                                    </div>
                                                </div>

                                                <div className="flex items-center gap-1.5">
                                                    <button
                                                        type="button"
                                                        onClick={() => startEditMatch(m)}
                                                        className="px-2.5 py-1 bg-white/10 hover:bg-white/20 text-white font-fifa text-xs uppercase"
                                                    >
                                                        {lang === "id" ? "Edit" : "Edit"}
                                                    </button>
                                                    <button
                                                        type="button"
                                                        onClick={() => setConfirmDeleteMatchId(m.id)}
                                                        className="px-2.5 py-1 bg-rose-500/20 hover:bg-rose-500 text-rose-200 hover:text-white font-fifa text-xs uppercase"
                                                    >
                                                        {lang === "id" ? "Hapus" : "Delete"}
                                                    </button>
                                                    <button
                                                        type="button"
                                                        disabled={generatingId === m.id}
                                                        onClick={() => handleGenerateStory(m.id)}
                                                        className="px-3 py-1 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-xs uppercase disabled:opacity-60"
                                                    >
                                                        {generatingId === m.id
                                                            ? "MEMPROSES..."
                                                            : lang === "id"
                                                                ? "BUAT STORY"
                                                                : "GENERATE STORY"}
                                                    </button>
                                                </div>
                                            </div>
                                        );
                                    })}
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            ) : showClubStudio ? (
                /* SUB-MODE C: STUDIO KLUB / GENERATE CLUB STORY (UC-013 - PAKET TIM) */
                <div className="fifa-glass-tile p-6 space-y-5 border border-cyan-400/40">
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-white/10 pb-4">
                        <div>
                            <span className="inline-block px-2 py-0.5 bg-cyan-400 text-slate-950 font-fifa font-bold text-[10px] uppercase mb-1">
                                {lang === "id"
                                    ? "EKSKLUSIF PAKET TIM — KLUB & MEDIA MASSA"
                                    : "TEAM TIER EXCLUSIVE — CLUBS & MEDIA"}
                            </span>
                            <h3 className="font-fifa font-bold text-3xl text-white uppercase tracking-wider fifa-text-shadow-heading">
                                {lang === "id"
                                    ? "STUDIO NARASI KLUB (CLUB STORY)"
                                    : "CLUB STORY STUDIO"}
                            </h3>
                            <p className="text-xs text-slate-300 fifa-text-shadow-sub">
                                {lang === "id"
                                    ? "Pilih klub resmi populer atau input statistik klub Anda selama 1 musim untuk menghasilkan artikel website klub & naskah rekap video."
                                    : "Select an official club or enter your club's full-season stats to generate editorial articles & recap video scripts."}
                            </p>
                        </div>
                        <button
                            type="button"
                            onClick={() => setShowAddClubForm((prev) => !prev)}
                            className="px-4 py-2 bg-cyan-400 hover:bg-white text-slate-950 font-fifa font-bold text-xs uppercase"
                        >
                            + {lang === "id" ? "Input Statistik Klub Manual" : "Add Club Manually"}
                        </button>
                    </div>

                    {showAddClubForm && (
                        <form
                            onSubmit={handleCreateClubManual}
                            className="grid grid-cols-1 sm:grid-cols-2 gap-3 bg-black/50 border border-cyan-400/50 p-4 text-xs"
                        >
                            <input
                                type="text"
                                required
                                placeholder={lang === "id" ? "Nama Klub (mis. FC Barcelona / Garuda Nusantara FC)" : "Club Name (e.g. FC Barcelona / Arsenal FC)"}
                                value={newClubName}
                                onChange={(e) => setNewClubName(e.target.value)}
                                className="bg-black/70 border border-white/20 text-white px-3 py-2"
                            />
                            <input
                                type="text"
                                placeholder={lang === "id" ? "Liga / Kompetisi (mis. La Liga / Liga 1)" : "League / Competition (e.g. Premier League / La Liga)"}
                                value={newClubLeague}
                                onChange={(e) => setNewClubLeague(e.target.value)}
                                className="bg-black/70 border border-white/20 text-white px-3 py-2"
                            />
                            <input
                                type="text"
                                placeholder={lang === "id" ? "Rekor Musim (mis. 38 Laga | 28M 5S 5K | 89 Gol)" : "Season Record (e.g. 38 Matches | 28W 5D 5L | 89 Goals)"}
                                value={newClubRecord}
                                onChange={(e) => setNewClubRecord(e.target.value)}
                                className="sm:col-span-2 bg-black/70 border border-white/20 text-white px-3 py-2"
                            />
                            <textarea
                                rows={2}
                                placeholder={lang === "id" ? "Ringkasan perjalanan / momen penting klub musim ini..." : "Summary of the club's season journey / key moments..."}
                                value={newClubHistory}
                                onChange={(e) => setNewClubHistory(e.target.value)}
                                className="sm:col-span-2 bg-black/70 border border-white/20 text-white px-3 py-2 resize-none"
                            />
                            <div className="sm:col-span-2 flex justify-end gap-2">
                                <button
                                    type="button"
                                    onClick={() => setShowAddClubForm(false)}
                                    className="px-4 py-1.5 bg-white/10 text-white font-fifa uppercase"
                                >
                                    {lang === "id" ? "Batal" : "Cancel"}
                                </button>
                                <button
                                    type="submit"
                                    disabled={savingClub}
                                    className="px-5 py-1.5 bg-emerald-500 text-slate-950 font-fifa font-bold uppercase"
                                >
                                    {savingClub
                                        ? lang === "id" ? "MENYIMPAN..." : "SAVING..."
                                        : lang === "id" ? "SIMPAN DATA KLUB" : "SAVE CLUB DATA"}
                                </button>
                            </div>
                        </form>
                    )}

                    <form
                        onSubmit={(e) => {
                            e.preventDefault();
                            handleLoadClubs(clubSearch);
                        }}
                        className="flex gap-2"
                    >
                        <input
                            type="text"
                            placeholder={
                                lang === "id"
                                    ? "Cari klub resmi (mis. Barcelona, Real Madrid, Persib)..."
                                    : "Search official club..."
                            }
                            value={clubSearch}
                            onChange={(e) => setClubSearch(e.target.value)}
                            className="flex-1 bg-black/60 border border-white/25 text-white px-4 py-2 text-sm focus:border-cyan-400"
                        />
                        <button
                            type="submit"
                            className="px-6 py-2 bg-cyan-400 hover:bg-white text-slate-950 font-fifa font-bold text-sm uppercase"
                        >
                            {loadingClubs ? "..." : lang === "id" ? "CARI KLUB" : "SEARCH"}
                        </button>
                    </form>

                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                        {clubsList.map((c) => (
                            <div
                                key={c.id}
                                onClick={() => {
                                    setSelectedClub(c);
                                    handleLoadClubMatches(c.id);
                                }}
                                className={`p-4 cursor-pointer border transition ${selectedClub?.id === c.id
                                    ? "bg-cyan-500/20 border-cyan-400"
                                    : "bg-black/50 border-white/15 hover:border-cyan-300"
                                    }`}
                            >
                                <h4 className="font-fifa text-xl text-white uppercase">{c.name}</h4>
                                <p className="text-xs text-cyan-300">
                                    {c.league || "-"} • {c.country || "-"}
                                </p>
                                <p className="text-xs text-slate-300 mt-2 line-clamp-2">
                                    {c.season_record || c.history_summary || "Data statistik klub"}
                                </p>
                            </div>
                        ))}
                    </div>

                    {selectedClub && (
                        <div className="bg-black/65 border-2 border-cyan-400 p-5 space-y-4">
                            <div className="border-b border-white/15 pb-3">
                                <h4 className="font-fifa font-bold text-2xl text-white uppercase">
                                    {selectedClub.name} — {selectedClub.league}
                                </h4>
                                <p className="text-xs text-slate-300 mt-1">
                                    {selectedClub.history_summary || "-"}
                                </p>
                                {selectedClub.trophies && (
                                    <p className="text-xs text-amber-300 mt-1">
                                        <strong>{lang === "id" ? "Trofi:" : "Trophies:"}</strong> {selectedClub.trophies}
                                    </p>
                                )}
                                {selectedClub.season_record && (
                                    <p className="text-xs text-cyan-300 mt-1">
                                        <strong>{lang === "id" ? "Rekor Musim:" : "Season Record:"}</strong> {selectedClub.season_record}
                                    </p>
                                )}
                            </div>

                            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                                <div>
                                    <label className="block text-slate-400 uppercase font-semibold mb-1">
                                        {lang === "id" ? "Musim / Periode" : "Season / Period"}
                                    </label>
                                    <input
                                        type="text"
                                        value={clubSeasonName}
                                        onChange={(e) => setClubSeasonName(e.target.value)}
                                        className="w-full bg-black/70 border border-white/20 text-white px-3 py-2"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-400 uppercase font-semibold mb-1">
                                        {lang === "id" ? "Gaya Narasi" : "Narrative Style"}
                                    </label>
                                    <select
                                        value={clubStyle}
                                        onChange={(e) =>
                                            setClubStyle(e.target.value as "Dramatis" | "Formal" | "Santai")
                                        }
                                        className="w-full bg-black/70 border border-white/20 text-white px-3 py-2"
                                    >
                                        <option value="Formal">{lang === "id" ? "Formal (Jurnalistik)" : "Formal (Journalistic)"}</option>
                                        <option value="Dramatis">{lang === "id" ? "Dramatis (Rekap Video)" : "Dramatic (Video Recap)"}</option>
                                        <option value="Santai">{lang === "id" ? "Santai (Media Sosial)" : "Casual (Social Media)"}</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="block text-slate-400 uppercase font-semibold mb-1">
                                        {lang === "id" ? "Bahasa" : "Language"}
                                    </label>
                                    <select
                                        value={clubLanguage}
                                        onChange={(e) =>
                                            setClubLanguage(e.target.value as "Indonesia" | "English")
                                        }
                                        className="w-full bg-black/70 border border-white/20 text-white px-3 py-2"
                                    >
                                        <option value="Indonesia">Indonesia</option>
                                        <option value="English">English</option>
                                    </select>
                                </div>
                            </div>

                            {/* CATATAN PERTANDINGAN KHUSUS KLUB (TERPISAH DARI KARIR AMATIR) */}
                            <div className="bg-black/50 border border-white/15 p-3.5 space-y-2.5 text-xs">
                                <div className="flex items-center justify-between">
                                    <span className="font-fifa text-sm text-cyan-300 uppercase font-bold">
                                        {lang === "id"
                                            ? `Catatan Pertandingan Klub (${clubMatches.length})`
                                            : `Club Match Log (${clubMatches.length})`}
                                    </span>
                                    <span className="text-[11px] text-slate-400">
                                        {lang === "id"
                                            ? "Terpisah dari data Karir Amatir pribadi"
                                            : "Isolated from personal Amateur Career"}
                                    </span>
                                </div>
                                <form onSubmit={handleAddClubMatch} className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                                    <input
                                        type="date"
                                        required
                                        value={clubMatchDate}
                                        onChange={(e) => setClubMatchDate(e.target.value)}
                                        className="bg-black/70 border border-white/20 text-white px-2 py-1.5"
                                    />
                                    <input
                                        type="text"
                                        required
                                        placeholder={lang === "id" ? "Lawan Klub (mis. Real Madrid)" : "Opponent Club (e.g. Real Madrid)"}
                                        value={clubMatchOpponent}
                                        onChange={(e) => setClubMatchOpponent(e.target.value)}
                                        className="bg-black/70 border border-white/20 text-white px-2 py-1.5"
                                    />
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        placeholder={lang === "id" ? "Skor Klub" : "Club Score"}
                                        value={clubMatchScoreHome}
                                        onChange={(e) => setClubMatchScoreHome(sanitizeIntInput(e.target.value))}
                                        className="bg-black/70 border border-white/20 text-white px-2 py-1.5 text-center"
                                    />
                                    <input
                                        type="text"
                                        inputMode="numeric"
                                        placeholder={lang === "id" ? "Skor Lawan" : "Opp. Score"}
                                        value={clubMatchScoreAway}
                                        onChange={(e) => setClubMatchScoreAway(sanitizeIntInput(e.target.value))}
                                        className="bg-black/70 border border-white/20 text-white px-2 py-1.5 text-center"
                                    />
                                    <button
                                        type="submit"
                                        disabled={savingClubMatch}
                                        className="bg-cyan-400 hover:bg-white text-slate-950 font-fifa font-bold uppercase py-1.5"
                                    >
                                        {savingClubMatch ? "..." : lang === "id" ? "+ Catat Laga" : "+ Log Match"}
                                    </button>
                                </form>
                                {clubMatches.length > 0 && (
                                    <div className="space-y-1 max-h-28 overflow-y-auto pt-1">
                                        {clubMatches.map((cm) => (
                                            <div key={cm.id} className="flex justify-between bg-black/40 px-2.5 py-1 border border-white/10">
                                                <span className="text-white font-semibold">
                                                    {selectedClub.name} {cm.score_home} - {cm.score_away} {cm.opponent}
                                                </span>
                                                <span className="text-slate-400">{cm.match_date}</span>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>

                            <label className="flex items-center gap-2 text-xs text-slate-200 cursor-pointer">
                                <input
                                    type="checkbox"
                                    checked={includeClubMatches}
                                    onChange={(e) => setIncludeClubMatches(e.target.checked)}
                                    className="accent-cyan-400"
                                />
                                <span>
                                    {lang === "id"
                                        ? "Sertakan agregasi seluruh catatan pertandingan klub di atas"
                                        : "Include full-season club match aggregation recorded above"}
                                </span>
                            </label>

                            <button
                                type="button"
                                onClick={handleGenerateClubStory}
                                disabled={generatingClubStory}
                                className="px-6 py-2.5 bg-cyan-400 hover:bg-white text-slate-950 font-fifa font-bold text-sm uppercase tracking-wider disabled:opacity-60"
                            >
                                {generatingClubStory ? "MEMPROSES CLUB STORY..." : "GENERATE CLUB STORY"}
                            </button>
                        </div>
                    )}
                </div>
            ) : (
                /* SUB-MODE B: PEMAIN PROFESIONAL */
                <div className="fifa-glass-tile p-6 space-y-4">
                    <div>
                        <h2 className="font-fifa font-bold text-2xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                            {lang === "id"
                                ? "CARI PEMAIN PROFESIONAL"
                                : "PROFESSIONAL PLAYER SEARCH"}
                        </h2>
                        <p className="text-xs text-slate-300 mt-0.5">
                            {lang === "id"
                                ? "Ketik nama pemain sepakbola profesional dunia maupun Indonesia untuk melihat profil & statistiknya."
                                : "Enter a professional football player's name to view their profile and career stats."}
                        </p>
                    </div>

                    <form onSubmit={handleSearchPlayers} className="flex flex-col sm:flex-row gap-2">
                        <input
                            type="text"
                            required
                            minLength={2}
                            value={scoutQuery}
                            onChange={(e) => setScoutQuery(e.target.value)}
                            placeholder="Contoh: Lionel Messi, Kylian Mbappe..."
                            className="flex-1 bg-black/60 border border-white/20 text-white px-4 py-2.5 text-sm focus:border-amber-400"
                        />
                        <button
                            type="submit"
                            disabled={scoutLoading}
                            className="fifa-btn-action px-6 py-2.5 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-base uppercase tracking-wider disabled:opacity-60"
                        >
                            {scoutLoading
                                ? lang === "id"
                                    ? "MENCARI..."
                                    : "SEARCHING..."
                                : lang === "id"
                                    ? "CARI"
                                    : "SEARCH"}
                        </button>
                    </form>

                    {scoutLoading && (
                        <div className="py-8 text-center">
                            <div className="inline-block w-8 h-8 border-4 border-amber-400/30 border-t-amber-400 rounded-full animate-spin mb-2" />
                            <p className="text-xs text-slate-300">
                                {lang === "id" ? "Sedang mencari data pemain..." : "Searching player data..."}
                            </p>
                        </div>
                    )}

                    {scoutStatusMsg && (
                        <div className="p-4 bg-amber-500/15 border border-amber-400/40 text-amber-200 text-xs space-y-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <span>{scoutStatusMsg}</span>
                                <button
                                    type="button"
                                    onClick={() => {
                                        setManualName(scoutQuery);
                                        setShowManualForm((prev) => !prev);
                                    }}
                                    className="px-3 py-1.5 bg-amber-400 text-slate-950 font-fifa font-bold uppercase"
                                >
                                    {lang === "id"
                                        ? "+ Tambah Pemain Manual"
                                        : "+ Add Player Manually"}
                                </button>
                            </div>

                            {showManualForm && (
                                <form
                                    onSubmit={handleCreateManualPlayer}
                                    className="grid grid-cols-1 sm:grid-cols-3 gap-2 pt-3 border-t border-amber-400/30 text-white"
                                >
                                    <input
                                        type="text"
                                        required
                                        placeholder="Nama Pemain"
                                        value={manualName}
                                        onChange={(e) => setManualName(e.target.value)}
                                        className="bg-black/70 border border-white/20 px-3 py-1.5 text-xs"
                                    />
                                    <input
                                        type="text"
                                        placeholder="Klub (mis. Persija / Real Madrid)"
                                        value={manualClub}
                                        onChange={(e) => setManualClub(e.target.value)}
                                        className="bg-black/70 border border-white/20 px-3 py-1.5 text-xs"
                                    />
                                    <select
                                        value={manualPosition}
                                        onChange={(e) => setManualPosition(e.target.value)}
                                        className="bg-black/70 border border-white/20 px-3 py-1.5 text-xs text-white"
                                    >
                                        {FOOTBALL_POSITIONS.map((pos) => (
                                            <option key={pos} value={pos}>
                                                {pos}
                                            </option>
                                        ))}
                                    </select>
                                    <input
                                        type="text"
                                        placeholder="Negara"
                                        value={manualNationality}
                                        onChange={(e) => setManualNationality(e.target.value)}
                                        className="bg-black/70 border border-white/20 px-3 py-1.5 text-xs"
                                    />
                                    <input
                                        type="text"
                                        placeholder="Nilai Pasar (mis. €5.00m)"
                                        value={manualMarketValue}
                                        onChange={(e) => setManualMarketValue(e.target.value)}
                                        className="bg-black/70 border border-white/20 px-3 py-1.5 text-xs"
                                    />
                                    <button
                                        type="submit"
                                        disabled={savingManual}
                                        className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-fifa font-bold text-xs uppercase py-1.5"
                                    >
                                        {savingManual ? "MENYIMPAN..." : "SIMPAN KE DATABASE"}
                                    </button>
                                </form>
                            )}
                        </div>
                    )}

                    {scoutResults.length > 0 && (
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                            {scoutResults.map((p) => (
                                <div
                                    key={p.id}
                                    onClick={() => handleOpenPlayerProfile(p.id, "all", true)}
                                    className="fifa-tile bg-black/50 border border-white/15 p-4 cursor-pointer flex flex-col justify-between gap-2"
                                >
                                    <div>
                                        <h4 className="font-fifa text-xl text-white uppercase">
                                            {p.name}
                                        </h4>
                                        <p className="text-xs text-slate-300 mt-1">
                                            {p.club || "Klub belum tersedia"} •{" "}
                                            {p.position || "Posisi belum tersedia"}
                                        </p>
                                    </div>
                                    <div className="flex justify-between text-xs pt-2 border-t border-white/10">
                                        <span className="text-amber-300 font-semibold">
                                            {p.market_value || "-"}
                                        </span>
                                        <span className="uppercase text-slate-300">
                                            {lang === "id" ? "Lihat Profil →" : "View Profile →"}
                                        </span>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}

                    {/* PROFIL LENGKAP PEMAIN PROFESIONAL (UC-010) & INPUT DATA TAMBAHAN INLINE (UC-011) */}
                    <div ref={playerProfileRef} className="scroll-mt-4">
                    {loadingPlayerProfile && (
                        <div className="p-6 text-center bg-black/40 border border-amber-400/40 text-amber-300 text-xs font-fifa uppercase tracking-wider">
                            {lang === "id"
                                ? "Memuat profil lengkap & statistik performa pemain..."
                                : "Loading full player profile & performance stats..."}
                        </div>
                    )}

                    {selectedPlayerProfile && !loadingPlayerProfile && (
                        <div className="bg-black/60 border-2 border-amber-400/80 p-5 space-y-5 mt-4">
                            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-white/15 pb-4">
                                <div>
                                    <div className="flex flex-wrap items-center gap-2 mb-1">
                                        <span className="px-2 py-0.5 bg-amber-400 text-slate-950 font-fifa font-bold text-xs uppercase">
                                            {selectedPlayerProfile.position || "Player"}
                                        </span>
                                        <span className="text-xs text-slate-300">
                                            {selectedPlayerProfile.club || "-"} • {selectedPlayerProfile.nationality || "-"}
                                            {selectedPlayerProfile.age ? ` • ${selectedPlayerProfile.age} ${lang === "id" ? "Thn" : "Yrs"}` : ""}
                                        </span>
                                    </div>
                                    <h3 className="font-fifa font-bold text-3xl text-white uppercase tracking-wide">
                                        {selectedPlayerProfile.name}
                                    </h3>
                                </div>

                                <div className="flex flex-wrap items-center gap-3">
                                    <div className="bg-black/60 border border-amber-400/40 px-4 py-2 text-right">
                                        <span className="block text-[10px] text-slate-400 uppercase font-semibold">
                                            {lang === "id" ? "Nilai Pasar" : "Market Value"}
                                        </span>
                                        <span className="font-fifa text-xl text-amber-300 font-bold">
                                            {selectedPlayerProfile.transfermarkt_available && selectedPlayerProfile.market_value
                                                ? selectedPlayerProfile.market_value
                                                : lang === "id"
                                                    ? "Tidak tersedia"
                                                    : "Unavailable"}
                                        </span>
                                    </div>

                                    <button
                                        type="button"
                                        disabled={refreshingPlayerStats}
                                        onClick={handleRefreshPlayerStats}
                                        title={lang === "id" ? "Tarik statistik terbaru untuk semua pengguna (auto-refresh tiap 3 hari)" : "Pull latest official stats for all users (auto-refreshes every 3 days)"}
                                        className="px-3 py-2 bg-cyan-500/20 hover:bg-cyan-400 text-cyan-200 hover:text-slate-950 border border-cyan-400/50 font-fifa font-bold text-xs uppercase disabled:opacity-50"
                                    >
                                        {refreshingPlayerStats
                                            ? lang === "id" ? "MEMPERBARUI..." : "REFRESHING..."
                                            : lang === "id" ? "↻ Perbarui Statistik" : "↻ Refresh Stats"}
                                    </button>

                                    <button
                                        type="button"
                                        onClick={() => setSelectedPlayerProfile(null)}
                                        className="px-3 py-2 bg-white/10 hover:bg-white/20 text-white font-fifa text-xs uppercase"
                                    >
                                        {lang === "id" ? "Tutup Profil" : "Close"}
                                    </button>
                                </div>
                            </div>

                            {/* FILTER MUSIM DINAMIS (UC-010 Langkah 4-5 & Alt Flow 4.1a) */}
                            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                                <div>
                                    <h4 className="font-fifa font-bold text-xl text-white uppercase">
                                        {lang === "id" ? "STATISTIK PERFORMA PER MUSIM" : "SEASON PERFORMANCE STATS"}
                                    </h4>
                                    {!selectedPlayerProfile.fbref_available && (
                                        <p className="text-xs text-amber-300 mt-0.5">
                                            {lang === "id"
                                                ? "Statistik performa belum tersedia dari sumber eksternal. Gunakan ikon + untuk menambahkan data manual."
                                                : "Performance stats are not yet available from external source. Use + icon to add manually."}
                                        </p>
                                    )}
                                </div>

                                <div className="flex items-center gap-2 text-xs">
                                    <label className="text-slate-300 uppercase font-semibold">
                                        {lang === "id" ? "Filter Musim:" : "Season Filter:"}
                                    </label>
                                    <select
                                        value={selectedPlayerSeason}
                                        onChange={(e) =>
                                            handleOpenPlayerProfile(selectedPlayerProfile.id, e.target.value, false, true)
                                        }
                                        className="bg-black/80 border border-amber-400/50 text-white px-3 py-1.5 font-semibold"
                                    >
                                        <option value="all">
                                            {lang === "id" ? "Semua Musim" : "All Seasons"}
                                        </option>
                                        {selectedPlayerProfile.available_seasons.map((seasonOpt) => (
                                            <option key={seasonOpt} value={seasonOpt}>
                                                {seasonOpt}
                                            </option>
                                        ))}
                                    </select>
                                </div>
                            </div>

                            {/* TABEL STATISTIK PER MUSIM (ADAPTIVE COLUMNS SESUAI DATA API & POSISI PEMAIN) */}
                            {selectedPlayerProfile.season_stats.length > 0 ? (() => {
                                const statsRows = selectedPlayerProfile.season_stats;
                                const posLow = (selectedPlayerProfile.position || "").toLowerCase();
                                const isGK = posLow.includes("goalkeeper") || posLow === "gk" || posLow.includes("kiper");

                                const hasMinutes = statsRows.some((s) => (s.minutes ?? 0) > 0);
                                const hasCards = statsRows.some((s) => (s.yellow_cards ?? 0) > 0 || (s.red_cards ?? 0) > 0);
                                const hasSaves = statsRows.some((s) => (s.saves ?? 0) > 0);
                                const hasCleanSheets = isGK && statsRows.some((s) => s.clean_sheets !== null && s.clean_sheets !== undefined);
                                const hasConceded = isGK && statsRows.some((s) => s.goals_conceded !== null && s.goals_conceded !== undefined);
                                const hasKeyPasses = statsRows.some((s) => (s.key_passes ?? 0) > 0);
                                const hasTackles = statsRows.some((s) => (s.tackles ?? 0) > 0);
                                const hasInterceptions = statsRows.some((s) => (s.interceptions ?? 0) > 0);
                                const hasShotsOn = statsRows.some((s) => (s.shots_on_target ?? 0) > 0);
                                const hasDribbles = statsRows.some((s) => (s.dribbles_success ?? 0) > 0);
                                const hasXg = statsRows.some((s) => s.xg !== null && s.xg !== undefined);
                                const hasXa = statsRows.some((s) => s.xa !== null && s.xa !== undefined);
                                const hasRating = statsRows.some((s) => s.rating !== null && s.rating !== undefined);

                                return (
                                    <div className="overflow-x-auto">
                                        <table className="w-full text-left text-xs border-collapse whitespace-nowrap">
                                            <thead>
                                                <tr className="bg-white/10 text-amber-300 font-fifa uppercase tracking-wider">
                                                    <th className="p-2.5">{lang === "id" ? "Musim" : "Season"}</th>
                                                    <th className="p-2.5">{lang === "id" ? "Klub" : "Club"}</th>
                                                    <th className="p-2.5 text-center">{lang === "id" ? "Laga" : "Matches"}</th>
                                                    <th className="p-2.5 text-center">{lang === "id" ? "Gol" : "Goals"}</th>
                                                    <th className="p-2.5 text-center">{lang === "id" ? "Assist" : "Assists"}</th>
                                                    {hasSaves && <th className="p-2.5 text-center">{lang === "id" ? "Saves" : "Saves"}</th>}
                                                    {hasCleanSheets && <th className="p-2.5 text-center">Clean Sheets</th>}
                                                    {hasConceded && <th className="p-2.5 text-center">{lang === "id" ? "Kebobolan" : "Conceded"}</th>}
                                                    {hasKeyPasses && <th className="p-2.5 text-center">Key Passes</th>}
                                                    {hasTackles && <th className="p-2.5 text-center">{lang === "id" ? "Tekel" : "Tackles"}</th>}
                                                    {hasInterceptions && <th className="p-2.5 text-center">{lang === "id" ? "Intersep" : "Intercept"}</th>}
                                                    {hasShotsOn && <th className="p-2.5 text-center">Shots On</th>}
                                                    {hasDribbles && <th className="p-2.5 text-center">{lang === "id" ? "Dribel" : "Dribbles"}</th>}
                                                    {hasCards && <th className="p-2.5 text-center">{lang === "id" ? "Kartu (K/M)" : "Cards (Y/R)"}</th>}
                                                    {hasMinutes && <th className="p-2.5 text-center">{lang === "id" ? "Menit" : "Minutes"}</th>}
                                                    {hasXg && <th className="p-2.5 text-center">xG</th>}
                                                    {hasXa && <th className="p-2.5 text-center">xA</th>}
                                                    {hasRating && <th className="p-2.5 text-center">Rating</th>}
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {statsRows.map((st) => (
                                                    <tr
                                                        key={st.season}
                                                        className="border-b border-white/10 hover:bg-white/5 text-slate-200"
                                                    >
                                                        <td className="p-2.5 font-bold text-white">{st.season}</td>
                                                        <td className="p-2.5">{st.club || selectedPlayerProfile.club || "-"}</td>
                                                        <td className="p-2.5 text-center tabular-nums">{st.appearances}</td>
                                                        <td className="p-2.5 text-center font-bold text-amber-300 tabular-nums">{st.goals}</td>
                                                        <td className="p-2.5 text-center tabular-nums">{st.assists}</td>
                                                        {hasSaves && <td className="p-2.5 text-center text-cyan-300 font-bold tabular-nums">{st.saves ?? "-"}</td>}
                                                        {hasCleanSheets && <td className="p-2.5 text-center text-emerald-300 font-bold tabular-nums">{st.clean_sheets ?? "-"}</td>}
                                                        {hasConceded && <td className="p-2.5 text-center tabular-nums">{st.goals_conceded ?? "-"}</td>}
                                                        {hasKeyPasses && <td className="p-2.5 text-center text-cyan-300 tabular-nums">{st.key_passes ?? "-"}</td>}
                                                        {hasTackles && <td className="p-2.5 text-center tabular-nums">{st.tackles ?? "-"}</td>}
                                                        {hasInterceptions && <td className="p-2.5 text-center tabular-nums">{st.interceptions ?? "-"}</td>}
                                                        {hasShotsOn && <td className="p-2.5 text-center tabular-nums">{st.shots_on_target ?? "-"}</td>}
                                                        {hasDribbles && <td className="p-2.5 text-center tabular-nums">{st.dribbles_success ?? "-"}</td>}
                                                        {hasCards && (
                                                            <td className="p-2.5 text-center tabular-nums">
                                                                <span className="text-amber-300">{st.yellow_cards ?? 0}</span>
                                                                <span className="text-slate-500">/</span>
                                                                <span className="text-rose-400">{st.red_cards ?? 0}</span>
                                                            </td>
                                                        )}
                                                        {hasMinutes && (
                                                            <td className="p-2.5 text-center tabular-nums">
                                                                {st.minutes ? st.minutes.toLocaleString("id-ID") : "-"}
                                                            </td>
                                                        )}
                                                        {hasXg && <td className="p-2.5 text-center tabular-nums">{st.xg ?? "-"}</td>}
                                                        {hasXa && <td className="p-2.5 text-center tabular-nums">{st.xa ?? "-"}</td>}
                                                        {hasRating && (
                                                            <td className="p-2.5 text-center font-bold text-emerald-300 tabular-nums">
                                                                {st.rating ? st.rating.toFixed(2) : "-"}
                                                            </td>
                                                        )}
                                                    </tr>
                                                ))}
                                            </tbody>
                                        </table>
                                    </div>
                                );
                            })() : (
                                <div className="p-4 bg-black/40 border border-dashed border-white/20 text-xs text-slate-300 flex items-center justify-between">
                                    <span>
                                        {lang === "id"
                                            ? "Belum ada catatan statistik performa pada filter musim ini."
                                            : "No performance stats recorded for this season filter."}
                                    </span>
                                    <button
                                        type="button"
                                        onClick={() => setShowInlineStatForm(true)}
                                        className="px-3 py-1 bg-amber-400 text-slate-950 font-fifa font-bold uppercase"
                                    >
                                        + {lang === "id" ? "Tambah Data" : "Add Data"}
                                    </button>
                                </div>
                            )}

                            {/* BAGIAN DATA STATISTIK TAMBAHAN MANUAL INLINE (UC-011 & D8) */}
                            <div className="pt-3 border-t border-white/15 space-y-3">
                                <div className="flex items-center justify-between">
                                    <h5 className="font-fifa font-bold text-base text-cyan-300 uppercase">
                                        {lang === "id"
                                            ? "DATA STATISTIK TAMBAHAN (INPUT MANUAL)"
                                            : "ADDITIONAL CUSTOM PLAYER STATS"}
                                    </h5>
                                    <button
                                        type="button"
                                        onClick={() => setShowInlineStatForm((prev) => !prev)}
                                        title="Tambah data statistik manual"
                                        className="px-3 py-1 bg-cyan-400 hover:bg-white text-slate-950 font-fifa font-bold text-xs uppercase"
                                    >
                                        + {lang === "id" ? "TAMBAH STATISTIK" : "ADD STAT"}
                                    </button>
                                </div>

                                {showInlineStatForm && (
                                    <form
                                        onSubmit={handleAddInlinePlayerStat}
                                        className="grid grid-cols-1 sm:grid-cols-4 gap-2 bg-black/50 border border-cyan-400/50 p-3 text-xs"
                                    >
                                        <div className="sm:col-span-2 relative">
                                            <input
                                                type="text"
                                                placeholder="Ketik statistik sepakbola (mis. Key Passes, Pass Accuracy)"
                                                value={inlineStatName}
                                                onFocus={() => setShowInlineSuggestions(true)}
                                                onBlur={() => setTimeout(() => setShowInlineSuggestions(false), 160)}
                                                onChange={(e) => {
                                                    setInlineStatName(e.target.value);
                                                    setShowInlineSuggestions(true);
                                                }}
                                                className="w-full bg-black/70 border border-white/20 text-white px-3 py-1.5"
                                            />
                                            {showInlineSuggestions && inlineStatSuggestions.length > 0 && (
                                                <div className="absolute z-30 left-0 right-0 mt-1 bg-slate-950 border border-cyan-400/60 shadow-xl max-h-44 overflow-y-auto">
                                                    <div className="px-2.5 py-1 text-[10px] uppercase tracking-wider text-cyan-300 bg-white/5 border-b border-white/10">
                                                        {lang === "id" ? "Rekomendasi Statistik Resmi" : "Recommended Football Stats"}
                                                    </div>
                                                    {inlineStatSuggestions.map((sug) => (
                                                        <button
                                                            key={sug.name}
                                                            type="button"
                                                            onMouseDown={(ev) => {
                                                                ev.preventDefault();
                                                                setInlineStatName(sug.name);
                                                                setInlineStatUnit(sug.unit);
                                                                setShowInlineSuggestions(false);
                                                            }}
                                                            className="w-full text-left px-3 py-1.5 hover:bg-cyan-500/20 text-white flex items-center justify-between border-b border-white/5"
                                                        >
                                                            <span>{sug.name}</span>
                                                            <span className="text-[10px] px-1.5 py-0.5 bg-white/10 text-amber-300 font-semibold">
                                                                {sug.unit}
                                                            </span>
                                                        </button>
                                                    ))}
                                                </div>
                                            )}
                                        </div>
                                        <div className="flex items-stretch">
                                            <input
                                                type="text"
                                                inputMode="decimal"
                                                placeholder="Angka (mis. 12)"
                                                value={inlineStatValue}
                                                onChange={(e) => setInlineStatValue(e.target.value)}
                                                className="flex-1 min-w-0 bg-black/70 border border-white/20 text-white px-3 py-1.5"
                                            />
                                            <span
                                                title="Parameter / satuan disesuaikan otomatis"
                                                className="px-2.5 flex items-center bg-white/10 border border-l-0 border-white/20 text-amber-300 font-semibold whitespace-nowrap"
                                            >
                                                {inlineStatUnit || (lang === "id" ? "Auto" : "Auto")}
                                            </span>
                                        </div>
                                        <div className="flex gap-1.5">
                                            <button
                                                type="submit"
                                                disabled={savingInlineStat}
                                                className="flex-1 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-fifa font-bold uppercase py-1.5"
                                            >
                                                {savingInlineStat ? "..." : "Simpan"}
                                            </button>
                                            <button
                                                type="button"
                                                onClick={() => {
                                                    setShowInlineStatForm(false);
                                                    setInlineStatName("");
                                                    setInlineStatUnit(null);
                                                    setInlineStatValue("");
                                                }}
                                                className="px-3 bg-white/10 hover:bg-white/20 text-white font-fifa uppercase py-1.5"
                                            >
                                                Batal
                                            </button>
                                        </div>
                                    </form>
                                )}

                                {selectedPlayerProfile.custom_stats.length > 0 ? (
                                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                                        {selectedPlayerProfile.custom_stats.map((cs) => (
                                            <div
                                                key={cs.id}
                                                className="bg-black/45 border border-cyan-400/30 p-3"
                                            >
                                                <span className="block text-[10px] text-slate-400 uppercase">
                                                    {cs.season}
                                                </span>
                                                <span className="block text-xs text-slate-200 font-semibold mt-0.5">
                                                    {cs.metric_name}
                                                </span>
                                                <span className="font-fifa text-2xl text-cyan-300 font-bold tabular-nums">
                                                    {cs.metric_value}{" "}
                                                    <span className="text-xs text-amber-300 font-sans font-semibold">
                                                        {cs.unit || ""}
                                                    </span>
                                                </span>
                                            </div>
                                        ))}
                                    </div>
                                ) : (
                                    <p className="text-xs text-slate-400">
                                        {lang === "id"
                                            ? "Belum ada data statistik tambahan manual. Klik tombol + di atas untuk melengkapi profil pemain ini."
                                            : "No additional manual stats yet. Click + above to add custom metrics."}
                                    </p>
                                )}
                            </div>

                            {/* PANEL GENERATE FOOTBALL DIARY (UC-012) & ULASAN 1 LAGA (MATCH SPOTLIGHT) */}
                            <div className="pt-4 border-t border-white/15 bg-black/40 p-4 space-y-3">
                                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3">
                                    <div className="flex gap-2">
                                        <button
                                            type="button"
                                            onClick={() => setProStoryTab("diary")}
                                            className={`px-3 py-1.5 font-fifa font-bold text-xs uppercase border ${
                                                proStoryTab === "diary"
                                                    ? "bg-amber-400 text-slate-950 border-amber-300"
                                                    : "bg-white/5 text-slate-200 border-white/15 hover:bg-white/15"
                                            }`}
                                        >
                                            {lang === "id" ? "Football Diary (Rekap Musim)" : "Football Diary (Season)"}
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => setProStoryTab("spotlight")}
                                            className={`px-3 py-1.5 font-fifa font-bold text-xs uppercase border ${
                                                proStoryTab === "spotlight"
                                                    ? "bg-cyan-400 text-slate-950 border-cyan-300"
                                                    : "bg-white/5 text-slate-200 border-white/15 hover:bg-white/15"
                                            }`}
                                        >
                                            {lang === "id" ? "Ulasan 1 Laga (Match Spotlight)" : "Single-Match Spotlight"}
                                        </button>
                                    </div>
                                </div>

                                {proStoryTab === "diary" ? (
                                    <>
                                        <div>
                                            <h5 className="font-fifa font-bold text-lg text-amber-300 uppercase">
                                                {lang === "id"
                                                    ? "GENERATE FOOTBALL DIARY PEMAIN"
                                                    : "GENERATE PLAYER FOOTBALL DIARY"}
                                            </h5>
                                            <p className="text-xs text-slate-300">
                                                {lang === "id"
                                                    ? "Ubah profil, statistik per musim, dan data tambahan manual pemain ini menjadi narasi perjalanan karir."
                                                    : "Turn this player's profile, season stats, and custom stats into a career narrative."}
                                            </p>
                                        </div>

                                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
                                            <div>
                                                <label className="block text-slate-400 uppercase font-semibold mb-1">
                                                    {lang === "id" ? "Gaya Narasi" : "Narrative Style"}
                                                </label>
                                                <select
                                                    value={diaryStyle}
                                                    onChange={(e) =>
                                                        setDiaryStyle(e.target.value as "Dramatis" | "Formal" | "Santai")
                                                    }
                                                    className="w-full bg-black/70 border border-white/20 text-white px-3 py-2"
                                                >
                                                    <option value="Dramatis">{lang === "id" ? "Dramatis" : "Dramatic"}</option>
                                                    <option value="Formal">Formal</option>
                                                    <option value="Santai">{lang === "id" ? "Santai" : "Casual"}</option>
                                                </select>
                                            </div>
                                            <div>
                                                <label className="block text-slate-400 uppercase font-semibold mb-1">
                                                    {lang === "id" ? "Bahasa Story" : "Story Language"}
                                                </label>
                                                <select
                                                    value={diaryLanguage}
                                                    onChange={(e) =>
                                                        setDiaryLanguage(e.target.value as "Indonesia" | "English")
                                                    }
                                                    className="w-full bg-black/70 border border-white/20 text-white px-3 py-2"
                                                >
                                                    <option value="Indonesia">Indonesia</option>
                                                    <option value="English">English</option>
                                                </select>
                                            </div>
                                            <div className="flex items-end">
                                                <button
                                                    type="button"
                                                    onClick={handleGenerateFootballDiary}
                                                    disabled={generatingDiary}
                                                    className="w-full py-2 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-sm uppercase tracking-wider disabled:opacity-60"
                                                >
                                                    {generatingDiary
                                                        ? lang === "id"
                                                            ? "MEMPROSES..."
                                                            : "GENERATING..."
                                                        : "GENERATE FOOTBALL DIARY"}
                                                </button>
                                            </div>
                                        </div>
                                    </>
                                ) : (
                                    <form onSubmit={handleGeneratePlayerSpotlight} className="space-y-3 text-xs">
                                        <div>
                                            <h5 className="font-fifa font-bold text-lg text-cyan-300 uppercase">
                                                {lang === "id"
                                                    ? `ULASAN CEPAT 1 LAGA — ${selectedPlayerProfile.name}`
                                                    : `SINGLE-MATCH SPOTLIGHT — ${selectedPlayerProfile.name}`}
                                            </h5>
                                            <p className="text-xs text-slate-300">
                                                {lang === "id"
                                                    ? "Khusus media & kreator: buat berita/ulasan performa pemain ini pada 1 pertandingan spesifik tanpa mengubah statistik musim resminya."
                                                    : "Built for media & creators: write a fast post-match performance report for 1 specific match without altering official season stats."}
                                            </p>
                                        </div>
                                        <div className="grid grid-cols-1 sm:grid-cols-4 gap-2">
                                            <input
                                                type="text"
                                                required
                                                placeholder={lang === "id" ? "Lawan (mis. Real Madrid)" : "Opponent (e.g. Real Madrid)"}
                                                value={spotOpponent}
                                                onChange={(e) => setSpotOpponent(e.target.value)}
                                                className="bg-black/70 border border-white/20 text-white px-3 py-2"
                                            />
                                            <select
                                                value={spotVenue}
                                                onChange={(e) => setSpotVenue(e.target.value as "Home" | "Away")}
                                                className="bg-black/70 border border-white/20 text-white px-3 py-2"
                                            >
                                                <option value="Home">{lang === "id" ? "Kandang (Home)" : "Home Match"}</option>
                                                <option value="Away">{lang === "id" ? "Tandang (Away)" : "Away Match"}</option>
                                            </select>
                                            <input
                                                type="text"
                                                placeholder={lang === "id" ? "Kompetisi (mis. LaLiga / UCL)" : "Competition (e.g. LaLiga / UCL)"}
                                                value={spotCompetition}
                                                onChange={(e) => setSpotCompetition(e.target.value)}
                                                className="bg-black/70 border border-white/20 text-white px-3 py-2"
                                            />
                                            <input
                                                type="date"
                                                value={spotDate}
                                                onChange={(e) => setSpotDate(e.target.value)}
                                                className="bg-black/70 border border-white/20 text-white px-3 py-2"
                                            />
                                        </div>
                                        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                                            <div>
                                                <label className="block text-[10px] text-slate-400 uppercase mb-0.5">{lang === "id" ? "Skor Klub" : "Club Score"}</label>
                                                <input type="text" inputMode="numeric" value={spotScoreTeam} onChange={(e) => setSpotScoreTeam(sanitizeIntInput(e.target.value))} className="w-full bg-black/70 border border-white/20 text-white px-2 py-1.5 text-center" />
                                            </div>
                                            <div>
                                                <label className="block text-[10px] text-slate-400 uppercase mb-0.5">{lang === "id" ? "Skor Lawan" : "Opp Score"}</label>
                                                <input type="text" inputMode="numeric" value={spotScoreOpp} onChange={(e) => setSpotScoreOpp(sanitizeIntInput(e.target.value))} className="w-full bg-black/70 border border-white/20 text-white px-2 py-1.5 text-center" />
                                            </div>
                                            <div>
                                                <label className="block text-[10px] text-slate-400 uppercase mb-0.5">{lang === "id" ? "Menit" : "Minutes"}</label>
                                                <input type="text" inputMode="numeric" value={spotMinutes} onChange={(e) => setSpotMinutes(sanitizeIntInput(e.target.value))} className="w-full bg-black/70 border border-white/20 text-white px-2 py-1.5 text-center" />
                                            </div>
                                            <div>
                                                <label className="block text-[10px] text-slate-400 uppercase mb-0.5">{lang === "id" ? "Gol" : "Goals"}</label>
                                                <input type="text" inputMode="numeric" value={spotGoals} onChange={(e) => setSpotGoals(sanitizeIntInput(e.target.value))} className="w-full bg-black/70 border border-white/20 text-white px-2 py-1.5 text-center" />
                                            </div>
                                            <div>
                                                <label className="block text-[10px] text-slate-400 uppercase mb-0.5">{lang === "id" ? "Assist" : "Assists"}</label>
                                                <input type="text" inputMode="numeric" value={spotAssists} onChange={(e) => setSpotAssists(sanitizeIntInput(e.target.value))} className="w-full bg-black/70 border border-white/20 text-white px-2 py-1.5 text-center" />
                                            </div>
                                        </div>
                                        <input
                                            type="text"
                                            placeholder={lang === "id" ? "Momen kunci di laga ini (opsional, mis. umpan terobosan menit 82)..." : "Key match moment (optional, e.g. 82nd-min through ball)..."}
                                            value={spotMoment}
                                            onChange={(e) => setSpotMoment(e.target.value)}
                                            className="w-full bg-black/70 border border-white/20 text-white px-3 py-2"
                                        />
                                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                                            <select value={spotStyle} onChange={(e) => setSpotStyle(e.target.value as "Formal" | "Dramatis" | "Santai")} className="bg-black/70 border border-white/20 text-white px-3 py-2">
                                                <option value="Formal">{lang === "id" ? "Formal (Berita Media)" : "Formal (News Article)"}</option>
                                                <option value="Dramatis">{lang === "id" ? "Dramatis (Sorotan Laga)" : "Dramatic (Match Highlight)"}</option>
                                                <option value="Santai">{lang === "id" ? "Santai (Media Sosial)" : "Casual (Social Media)"}</option>
                                            </select>
                                            <select value={spotLanguage} onChange={(e) => setSpotLanguage(e.target.value as "Indonesia" | "English")} className="bg-black/70 border border-white/20 text-white px-3 py-2">
                                                <option value="Indonesia">Indonesia</option>
                                                <option value="English">English</option>
                                            </select>
                                            <button
                                                type="submit"
                                                disabled={generatingSpotlight}
                                                className="py-2 bg-cyan-400 hover:bg-white text-slate-950 font-fifa font-bold text-sm uppercase tracking-wider disabled:opacity-60"
                                            >
                                                {generatingSpotlight
                                                    ? lang === "id" ? "MEMPROSES..." : "GENERATING..."
                                                    : lang === "id" ? "BUAT ULASAN 1 LAGA" : "GENERATE SPOTLIGHT"}
                                            </button>
                                        </div>
                                    </form>
                                )}
                            </div>
                        </div>
                    )}
                    </div>
                </div>
            )}

            {/* MODAL KONFIRMASI HAPUS PERTANDINGAN */}
            {confirmDeleteMatchId !== null && (
                <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
                    <div className="fifa-glass-tile border-2 border-rose-500 max-w-sm w-full p-5 space-y-4">
                        <h4 className="font-fifa text-xl text-white uppercase">
                            {lang === "id" ? "Konfirmasi Hapus" : "Confirm Delete"}
                        </h4>
                        <p className="text-xs text-slate-300">
                            {lang === "id"
                                ? "Menghapus pertandingan ini juga akan menghapus Match Story yang terkait. Lanjutkan?"
                                : "Deleting this match will also delete its related Match Story. Continue?"}
                        </p>
                        <div className="flex justify-end gap-2">
                            <button
                                type="button"
                                onClick={() => setConfirmDeleteMatchId(null)}
                                className="px-4 py-1.5 bg-white/10 text-white font-fifa text-xs uppercase"
                            >
                                {lang === "id" ? "Batal" : "Cancel"}
                            </button>
                            <button
                                type="button"
                                onClick={() => handleDeleteMatch(confirmDeleteMatchId)}
                                className="px-4 py-1.5 bg-rose-600 text-white font-fifa text-xs uppercase font-bold"
                            >
                                {lang === "id" ? "Ya, Hapus" : "Yes, Delete"}
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* MODAL KELOLA METRIK KUSTOM */}
            {showMetricModal && (
                <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
                    <div className="fifa-glass-tile border-2 border-amber-400 max-w-md w-full p-5 space-y-4">
                        <div className="flex justify-between items-center border-b border-white/10 pb-2">
                            <h4 className="font-fifa text-xl text-white uppercase">
                                {lang === "id" ? "Metrik Kustom" : "Custom Metrics"}
                            </h4>
                            <button
                                type="button"
                                onClick={() => setShowMetricModal(false)}
                                className="text-slate-300 hover:text-white font-bold text-lg"
                            >
                                ×
                            </button>
                        </div>
                        <form onSubmit={handleAddMetric} className="space-y-2 text-xs">
                            <div className="flex gap-2">
                                <select
                                    value={selectedCatalogMetric}
                                    onChange={(e) => {
                                        const val = e.target.value;
                                        setSelectedCatalogMetric(val);
                                        if (val === "__custom__") {
                                            setNewMetricName("");
                                            setNewMetricUnit("kali");
                                        } else {
                                            const found = FOOTBALL_METRICS_CATALOG.find((m) => m.name === val);
                                            setNewMetricName(val);
                                            setNewMetricUnit(found?.unit || "kali");
                                        }
                                    }}
                                    className="flex-1 bg-black/60 border border-white/20 text-white px-2.5 py-1.5"
                                >
                                    {FOOTBALL_METRICS_CATALOG.map((item) => (
                                        <option key={item.name} value={item.name}>
                                            {item.name} ({item.unit})
                                        </option>
                                    ))}
                                    <option value="__custom__">
                                        {lang === "id"
                                            ? "Lainnya (Ketik Metrik Sepakbola Kustom)"
                                            : "Other (Custom Football Metric)"}
                                    </option>
                                </select>
                                <button
                                    type="submit"
                                    className="px-4 py-1.5 bg-amber-400 text-slate-950 font-fifa font-bold uppercase"
                                >
                                    +
                                </button>
                            </div>
                            {selectedCatalogMetric === "__custom__" && (
                                <div className="relative flex items-stretch gap-2">
                                    <div className="flex-1 relative">
                                        <input
                                            type="text"
                                            required
                                            minLength={2}
                                            placeholder="Contoh: Key Passes, Pass Accuracy, Interceptions"
                                            value={newMetricName}
                                            onFocus={() => setShowMetricSuggestions(true)}
                                            onBlur={() => setTimeout(() => setShowMetricSuggestions(false), 160)}
                                            onChange={(e) => {
                                                setNewMetricName(e.target.value);
                                                setShowMetricSuggestions(true);
                                            }}
                                            className="w-full bg-black/60 border border-white/20 text-white px-2.5 py-1.5"
                                        />
                                        {showMetricSuggestions && metricSuggestions.length > 0 && (
                                            <div className="absolute z-30 left-0 right-0 mt-1 bg-slate-950 border border-amber-400/60 shadow-xl max-h-40 overflow-y-auto">
                                                {metricSuggestions.map((sug) => (
                                                    <button
                                                        key={sug.name}
                                                        type="button"
                                                        onMouseDown={(ev) => {
                                                            ev.preventDefault();
                                                            setNewMetricName(sug.name);
                                                            setNewMetricUnit(sug.unit);
                                                            setShowMetricSuggestions(false);
                                                        }}
                                                        className="w-full text-left px-2.5 py-1.5 hover:bg-amber-400/20 text-white flex items-center justify-between border-b border-white/5"
                                                    >
                                                        <span>{sug.name}</span>
                                                        <span className="text-[10px] px-1.5 py-0.5 bg-white/10 text-amber-300 font-semibold">
                                                            {sug.unit}
                                                        </span>
                                                    </button>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                    <span
                                        title="Satuan ditentukan otomatis sesuai parameter statistik sepakbola"
                                        className="px-2.5 flex items-center bg-white/10 border border-white/20 text-amber-300 font-semibold text-[11px] whitespace-nowrap"
                                    >
                                        {newMetricUnit || "Otomatis"}
                                    </span>
                                </div>
                            )}
                        </form>
                        <div className="space-y-1.5 max-h-48 overflow-y-auto text-xs">
                            {metrics.length === 0 ? (
                                <p className="text-slate-400">Belum ada metrik kustom.</p>
                            ) : (
                                metrics.map((m) => (
                                    <div
                                        key={m.id}
                                        className="flex justify-between items-center bg-black/40 p-2 border border-white/10"
                                    >
                                        <span>
                                            {m.name} ({m.unit})
                                        </span>
                                        <button
                                            type="button"
                                            onClick={() => setConfirmDeleteMetricId(m.id)}
                                            className="text-rose-400 hover:text-rose-200 font-bold"
                                        >
                                            {lang === "id" ? "Hapus" : "Delete"}
                                        </button>
                                    </div>
                                ))
                            )}
                        </div>

                        {/* PERINGATAN & KONFIRMASI PENGHAPUSAN METRIK KUSTOM (UC-019) */}
                        {confirmDeleteMetricId !== null && (
                            <div className="bg-rose-950/60 border border-rose-500 p-3 space-y-2 text-xs">
                                <p className="text-rose-200 font-semibold">
                                    {lang === "id"
                                        ? "Peringatan: Hapus metrik kustom ini? Data pertandingan lama yang sudah menggunakan metrik ini tetap aman."
                                        : "Warning: Delete this custom metric? Past match records using this metric will remain safe."}
                                </p>
                                <div className="flex justify-end gap-2">
                                    <button
                                        type="button"
                                        onClick={() => setConfirmDeleteMetricId(null)}
                                        className="px-3 py-1 bg-white/10 hover:bg-white/20 text-white font-fifa uppercase"
                                    >
                                        {lang === "id" ? "Batal" : "Cancel"}
                                    </button>
                                    <button
                                        type="button"
                                        onClick={() => handleDeleteMetric(confirmDeleteMetricId)}
                                        className="px-3 py-1 bg-rose-600 hover:bg-rose-500 text-white font-fifa font-bold uppercase"
                                    >
                                        {lang === "id" ? "Konfirmasi Hapus" : "Confirm Delete"}
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* MODAL SEASON REVIEW */}
            {showSeasonModal && (
                <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
                    <div className="fifa-glass-tile border-2 border-cyan-400 max-w-md w-full p-5 space-y-4">
                        <div className="flex justify-between items-center border-b border-white/10 pb-2">
                            <h4 className="font-fifa text-xl text-white uppercase">
                                Generate Season Review
                            </h4>
                            <button
                                type="button"
                                onClick={() => setShowSeasonModal(false)}
                                className="text-slate-300 hover:text-white font-bold text-lg"
                            >
                                ×
                            </button>
                        </div>
                        <form onSubmit={handleGenerateSeasonReview} className="space-y-3 text-xs">
                            <div>
                                <label className="block text-slate-300 mb-1 uppercase">Nama Musim</label>
                                <input
                                    type="text"
                                    required
                                    value={seasonName}
                                    onChange={(e) => setSeasonName(e.target.value)}
                                    className="w-full bg-black/60 border border-white/20 text-white px-3 py-2"
                                />
                            </div>
                            <div className="grid grid-cols-2 gap-2">
                                <div>
                                    <label className="block text-slate-300 mb-1 uppercase">Tanggal Mulai</label>
                                    <input
                                        type="date"
                                        value={seasonStart}
                                        onChange={(e) => setSeasonStart(e.target.value)}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2 py-1.5"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 mb-1 uppercase">Tanggal Selesai</label>
                                    <input
                                        type="date"
                                        value={seasonEnd}
                                        onChange={(e) => setSeasonEnd(e.target.value)}
                                        className="w-full bg-black/60 border border-white/20 text-white px-2 py-1.5"
                                    />
                                </div>
                            </div>
                            <button
                                type="submit"
                                disabled={generatingSeason}
                                className="w-full py-2.5 bg-amber-400 text-slate-950 font-fifa font-bold text-sm uppercase"
                            >
                                {generatingSeason ? "MEMPROSES..." : "GENERATE SEASON REVIEW"}
                            </button>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
}