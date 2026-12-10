"use client";

import React from "react";
import { MatchItem, StoryItem, UserProfile } from "@/lib/api";
import { TabKey } from "./FloatingNav";

interface HomeMosaicProps {
    user: UserProfile;
    matches: MatchItem[];
    stories: StoryItem[];
    lang: "id" | "en";
    onNavigate: (tab: TabKey, playSubMode?: "amatir" | "pro") => void;
    onGenerateQuickStory: (matchId: number) => void;
}

export default function HomeMosaic({
    user,
    matches,
    stories,
    lang,
    onNavigate,
    onGenerateQuickStory,
}: HomeMosaicProps) {
    const latestMatch = matches.length > 0 ? matches[0] : null;
    const latestStory = stories.length > 0 ? stories[0] : null;

    const totalMatches = matches.length;
    const totalGoals = matches.reduce((acc, m) => acc + (m.goals || 0), 0);
    const totalAssists = matches.reduce((acc, m) => acc + (m.assists || 0), 0);
    const totalWins = matches.filter((m) => m.score_home > m.score_away).length;
    const totalMinutes = matches.reduce(
        (acc, m) => acc + (m.minutes_played || 0),
        0
    );
    const totalStories = stories.length;

    const initials = (user.full_name || "U")
        .split(" ")
        .map((w) => w[0])
        .join("")
        .slice(0, 2)
        .toUpperCase();

    const recentForm = matches.slice(0, 4).map((m) => {
        if (m.score_home > m.score_away)
            return { code: lang === "id" ? "M" : "W", cls: "bg-emerald-600 text-white" };
        if (m.score_home === m.score_away)
            return { code: lang === "id" ? "S" : "D", cls: "bg-amber-500 text-slate-950" };
        return { code: lang === "id" ? "K" : "L", cls: "bg-rose-600 text-white" };
    });

    return (
        <div className="tab-view space-y-1.5">
            {/* BARIS ATAS: 3 + 3 + 6 Kolom */}
            <div className="grid grid-cols-12 gap-1.5">
                {/* Tile 1: LAGA TERAKHIR */}
                <article
                    onClick={() => onNavigate("play", "amatir")}
                    className="fifa-tile col-span-12 md:col-span-3 h-[305px] fifa-glass-tile p-5 flex flex-col justify-between cursor-pointer"
                >
                    <div>
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <span className="w-1.5 h-4 bg-amber-400 inline-block" />
                                <span className="font-fifa font-bold text-2xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                                    {lang === "id" ? "LAGA TERAKHIR" : "LAST MATCH"}
                                </span>
                            </div>
                            <span className="fifa-badge-pill text-[11px] font-fifa font-bold bg-black/60 px-2 py-0.5 text-amber-300 border border-amber-400/30 uppercase">
                                KICK OFF
                            </span>
                        </div>
                        <p className="text-xs text-slate-300 mt-1 fifa-text-shadow-sub">
                            {latestMatch
                                ? `${latestMatch.match_date}`
                                : lang === "id"
                                    ? "Belum ada catatan laga"
                                    : "No matches recorded yet"}
                        </p>
                    </div>

                    {latestMatch ? (
                        <div className="py-2">
                            <div className="flex items-center justify-center gap-2 my-2">
                                <div className="text-center flex-1">
                                    <div className="text-xs font-fifa uppercase text-slate-200 font-bold truncate">
                                        {latestMatch.team_name || "Tim Kamu"}
                                    </div>
                                </div>
                                <div className="scorebug-box flex flex-col items-center px-3 py-1.5 bg-[#090d18] border border-white/15">
                                    <div className="flex items-center gap-1.5 tabular-nums">
                                        <span className="text-3xl font-fifa font-extrabold text-white">
                                            {latestMatch.score_home}
                                        </span>
                                        <span className="text-base font-fifa text-amber-400">:</span>
                                        <span className="text-3xl font-fifa font-extrabold text-slate-300">
                                            {latestMatch.score_away}
                                        </span>
                                    </div>
                                </div>
                                <div className="text-center flex-1">
                                    <div className="text-xs font-fifa uppercase text-slate-300 font-bold truncate">
                                        {latestMatch.opponent}
                                    </div>
                                </div>
                            </div>
                            <p className="text-xs text-center text-slate-300 mt-2">
                                {latestMatch.goals} {lang === "id" ? "Gol" : "Goals"} •{" "}
                                {latestMatch.assists} Assist
                            </p>
                        </div>
                    ) : (
                        <div className="py-4 text-center text-xs text-slate-300">
                            {lang === "id"
                                ? "Klik untuk mencatat pertandingan pertamamu."
                                : "Click to log your first match."}
                        </div>
                    )}

                    <button
                        type="button"
                        onClick={(e) => {
                            e.stopPropagation();
                            if (latestMatch) onGenerateQuickStory(latestMatch.id);
                            else onNavigate("play", "amatir");
                        }}
                        className="fifa-btn-action w-full py-2.5 bg-white/15 hover:bg-amber-400 text-white hover:text-slate-950 font-fifa font-bold text-xs tracking-wider uppercase border border-white/15"
                    >
                        {latestMatch
                            ? lang === "id"
                                ? "BUAT NARASI CERITA →"
                                : "GENERATE STORY →"
                            : lang === "id"
                                ? "CATAT LAGA SEKARANG →"
                                : "LOG MATCH NOW →"}
                    </button>
                </article>

                {/* Tile 2: KARTU KARIR (6 Statistik Nyata: LAG, GOL, AST, MNG, MNT, STY) */}
                <article
                    onClick={() => onNavigate("profile")}
                    className="fifa-tile col-span-12 md:col-span-3 h-[305px] fifa-glass-tile p-5 flex flex-col justify-between cursor-pointer"
                >
                    <div>
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <span className="w-1.5 h-4 bg-amber-400 inline-block" />
                                <span className="font-fifa font-bold text-2xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                                    {lang === "id" ? "KARTU KARIR" : "CAREER CARD"}
                                </span>
                            </div>
                            <span className="fifa-badge-pill text-[11px] font-bold bg-amber-400/20 text-amber-300 px-2 py-0.5 uppercase border border-amber-400/30">
                                {user.tier}
                            </span>
                        </div>
                        <p className="text-xs text-slate-300 mt-1 fifa-text-shadow-sub">
                            {user.position || "Pemain"} • {user.country || "Indonesia"}
                        </p>
                    </div>

                    <div className="fut-card-shield mx-auto w-40 bg-gradient-to-b from-[#fcd34d] via-[#d97706] to-[#451a03] p-2.5 text-black shadow-2xl border border-yellow-200/50">
                        <div className="flex justify-between items-center pb-1 border-b border-black/30">
                            <div>
                                <div className="text-lg font-fifa font-black leading-none text-slate-950 uppercase truncate max-w-[85px]">
                                    {user.full_name.split(" ")[0]}
                                </div>
                                <div className="text-[11px] font-fifa font-bold text-slate-900 uppercase">
                                    {user.position || "PLAYER"}
                                </div>
                            </div>
                            {user.profile_picture ? (
                                <img
                                    src={user.profile_picture}
                                    alt={user.full_name}
                                    className="w-10 h-10 object-cover border border-black/30"
                                />
                            ) : (
                                <div className="w-10 h-10 bg-slate-950/20 flex items-center justify-center font-fifa font-bold text-base text-slate-950 border border-black/20">
                                    {initials}
                                </div>
                            )}
                        </div>

                        <div className="grid grid-cols-2 text-xs font-fifa font-bold pt-1.5 gap-x-2 tabular-nums text-slate-950">
                            <div>{totalMatches} {lang === "id" ? "LAG" : "MAT"}</div>
                            <div>{totalWins} {lang === "id" ? "MNG" : "WIN"}</div>
                            <div>{totalGoals} {lang === "id" ? "GOL" : "GLS"}</div>
                            <div>{totalMinutes} {lang === "id" ? "MNT" : "MIN"}</div>
                            <div>{totalAssists} AST</div>
                            <div>{totalStories} STY</div>
                        </div>
                    </div>

                    <div className="text-center text-xs font-fifa text-slate-300 pt-1 border-t border-white/10">
                        {lang === "id" ? "Klik untuk lihat & ubah profil" : "Click to view & edit profile"}
                    </div>
                </article>

                {/* Tile 3: STORY & NARASI AI */}
                <article
                    onClick={() => onNavigate("story-vault")}
                    className="fifa-tile col-span-12 md:col-span-6 h-[305px] fifa-glass-tile p-5 flex flex-col justify-between cursor-pointer"
                >
                    <div className="flex items-center justify-between">
                        <div>
                            <div className="flex items-center gap-2">
                                <span className="w-1.5 h-4 bg-cyan-400 inline-block" />
                                <span className="font-fifa font-bold text-2xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                                    STORY & NARASI
                                </span>
                            </div>
                            <p className="text-xs text-slate-300 mt-0.5 fifa-text-shadow-sub">
                                {lang === "id"
                                    ? "Ubah data pertandingan menjadi narasi karir profesional"
                                    : "Turn match stats into professional career stories"}
                            </p>
                        </div>
                        <span className="fifa-badge-pill text-[11px] font-bold bg-amber-400 text-slate-950 px-2.5 py-0.5 uppercase font-fifa">
                            {totalStories} STORY
                        </span>
                    </div>

                    <div className="bg-black/40 border border-white/10 p-4 my-auto">
                        <p className="text-xs uppercase font-fifa text-amber-300 mb-1">
                            {latestStory
                                ? `${latestStory.story_type} • ${latestStory.narrative_style}`
                                : lang === "id"
                                    ? "Belum ada narasi tersimpan"
                                    : "No stories generated yet"}
                        </p>
                        <h4 className="font-fifa text-xl text-white uppercase truncate">
                            {latestStory
                                ? latestStory.title
                                : lang === "id"
                                    ? "Buat Story Pertama Kamu dari Data Pertandingan"
                                    : "Create Your First Story from Match Data"}
                        </h4>
                        <p className="text-xs text-slate-300 mt-1 line-clamp-2">
                            {latestStory
                                ? latestStory.content
                                : lang === "id"
                                    ? "Seluruh hasil Match Story dan Season Review otomatis tersimpan di Story Vault."
                                    : "All generated Match Stories and Season Reviews are saved in Story Vault."}
                        </p>
                    </div>

                    <div className="flex items-center justify-between pt-2 border-t border-white/10">
                        <span className="text-xs text-slate-300 font-semibold">
                            {totalStories}{" "}
                            {lang === "id" ? "Dokumen Narasi Tersimpan" : "Saved Story Documents"}
                        </span>
                        <span className="px-4 py-1.5 bg-amber-400 text-slate-950 font-fifa font-bold text-xs uppercase tracking-wider">
                            {lang === "id" ? "BUKA STORY VAULT →" : "OPEN STORY VAULT →"}
                        </span>
                    </div>
                </article>
            </div>

            {/* BARIS BAWAH: 6 + 3 + 3 Kolom */}
            <div className="grid grid-cols-12 gap-1.5">
                {/* Tile 4: PERFORMA TERBARU */}
                <article
                    onClick={() => onNavigate("play", "amatir")}
                    className="fifa-tile col-span-12 md:col-span-6 h-[170px] fifa-glass-tile p-4 flex flex-col justify-between cursor-pointer"
                >
                    <div className="flex items-center justify-between">
                        <div>
                            <div className="flex items-center gap-2">
                                <span className="w-1.5 h-3.5 bg-emerald-400 inline-block" />
                                <span className="font-fifa font-bold text-xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                                    {lang === "id" ? "PERFORMA TERBARU" : "RECENT FORM"}
                                </span>
                            </div>
                            <p className="text-xs text-slate-300 mt-0.5">
                                {lang === "id"
                                    ? "Ringkasan statistik dari catatan pertandingan kamu"
                                    : "Summary from your recorded matches"}
                            </p>
                        </div>
                        <div className="flex items-center gap-1">
                            {recentForm.length > 0 ? (
                                recentForm.map((f, idx) => (
                                    <span
                                        key={idx}
                                        className={`w-6 h-6 font-fifa font-bold text-xs flex items-center justify-center ${f.cls}`}
                                    >
                                        {f.code}
                                    </span>
                                ))
                            ) : (
                                <span className="text-xs text-slate-400">-</span>
                            )}
                        </div>
                    </div>

                    <div className="grid grid-cols-3 gap-2 py-2 px-3 text-center bg-[#070b14]/75 border border-white/10 tabular-nums">
                        <div>
                            <div className="text-[11px] text-slate-400 uppercase font-semibold">
                                {lang === "id" ? "Total Laga" : "Matches"}
                            </div>
                            <div className="text-lg font-fifa font-bold text-white">
                                {totalMatches}
                            </div>
                        </div>
                        <div className="border-x border-white/10">
                            <div className="text-[11px] text-slate-400 uppercase font-semibold">
                                {lang === "id" ? "Total Gol" : "Goals"}
                            </div>
                            <div className="text-lg font-fifa font-bold text-amber-300">
                                {totalGoals}
                            </div>
                        </div>
                        <div>
                            <div className="text-[11px] text-slate-400 uppercase font-semibold">
                                {lang === "id" ? "Kemenangan" : "Wins"}
                            </div>
                            <div className="text-lg font-fifa font-bold text-emerald-400">
                                {totalWins}
                            </div>
                        </div>
                    </div>
                </article>

                {/* Tile 5: CARI PEMAIN PRO */}
                <article
                    onClick={() => onNavigate("play", "pro")}
                    className="fifa-tile col-span-12 md:col-span-3 h-[170px] fifa-glass-tile p-4 flex flex-col justify-between cursor-pointer"
                >
                    <div>
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <span className="w-1.5 h-3.5 bg-cyan-400 inline-block" />
                                <span className="font-fifa font-bold text-xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                                    {lang === "id" ? "CARI PEMAIN PRO" : "PRO SCOUT"}
                                </span>
                            </div>
                            <span className="fifa-badge-pill text-[11px] bg-cyan-950/80 text-cyan-300 px-1.5 py-0.5 uppercase border border-cyan-500/30">
                                SCOUT
                            </span>
                        </div>
                        <p className="text-xs text-slate-300 mt-1">
                            {lang === "id"
                                ? "Cari profil pemain sepakbola profesional."
                                : "Search professional football player profiles."}
                        </p>
                    </div>
                    <div className="text-xs text-amber-300 font-fifa font-semibold uppercase tracking-wider flex items-center justify-between pt-2 border-t border-white/10">
                        <span>{lang === "id" ? "BUKA PENCARIAN" : "OPEN SEARCH"}</span>
                        <span>→</span>
                    </div>
                </article>

                {/* Tile 6: LANGGANAN / TIER (Tile Kuning Tetap) */}
                <article
                    onClick={() => onNavigate("profile")}
                    className="fifa-yellow-tile col-span-12 md:col-span-3 h-[170px] p-4 flex flex-col justify-between cursor-pointer"
                >
                    <div className="flex items-center justify-between">
                        <span className="font-fifa font-extrabold text-2xl uppercase tracking-wider text-black">
                            {lang === "id" ? "LANGGANAN" : "MEMBERSHIP"}
                        </span>
                        <span className="text-[11px] font-fifa font-extrabold bg-slate-950 text-amber-300 px-2 py-0.5 uppercase">
                            {user.status}
                        </span>
                    </div>
                    <div>
                        <div className="text-[11px] font-bold uppercase text-slate-900/80">
                            {lang === "id" ? "TIER SAAT INI" : "CURRENT TIER"}
                        </div>
                        <div className="text-2xl font-fifa font-extrabold tracking-wider text-slate-950 uppercase">
                            {user.tier}
                        </div>
                    </div>
                    <div className="pt-2 border-t border-black/20 text-xs font-fifa font-bold flex justify-between">
                        <span>{lang === "id" ? "KELOLA PROFIL" : "MANAGE PROFILE"}</span>
                        <span>→</span>
                    </div>
                </article>
            </div>
        </div>
    );
}