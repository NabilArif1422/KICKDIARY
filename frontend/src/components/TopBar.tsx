"use client";

import React from "react";
import { UserProfile } from "@/lib/api";

interface TopBarProps {
    user: UserProfile;
    totalMatches: number;
    totalGoals: number;
    lang: "id" | "en";
    onToggleLang: (lang: "id" | "en") => void;
    onOpenHelp: () => void;
    onRequestLogout: () => void;
}

export default function TopBar({
    user,
    totalMatches,
    totalGoals,
    lang,
    onToggleLang,
    onOpenHelp,
    onRequestLogout,
}: TopBarProps) {
    const initials = (user.full_name || "U")
        .split(" ")
        .map((w) => w[0])
        .join("")
        .slice(0, 2)
        .toUpperCase();

    return (
        <header className="w-full pt-4 px-4 md:px-10 flex flex-wrap justify-between items-center gap-3 z-30">
            <div className="flex items-center gap-3">
                <div className="flex items-center justify-center w-10 h-10 bg-gradient-to-br from-amber-400/20 via-black to-slate-900 border border-amber-400/50 shadow-lg">
                    <span className="font-display text-2xl tracking-tighter text-amber-300 font-bold">
                        KD
                    </span>
                </div>
                <div>
                    <div className="flex items-center gap-2 leading-none">
                        <span className="font-fifa font-bold text-2xl md:text-3xl tracking-wider text-white fifa-text-shadow-heading">
                            KICKDIARY
                        </span>
                        <span className="px-1.5 py-0.5 text-xs font-fifa font-extrabold bg-amber-400 text-slate-950">
                            26
                        </span>
                    </div>
                    <p className="text-[11px] tracking-widest text-slate-300 font-semibold uppercase mt-0.5 fifa-text-shadow-sub">
                        Football Story Studio
                    </p>
                </div>
            </div>

            <div className="flex items-center bg-[#0d1322]/90 border border-white/15 backdrop-blur-xl px-3 py-1.5 shadow-2xl gap-3">
                <div className="flex items-center gap-2 pr-3 border-r border-white/10">
                    <span className="w-2 h-2 bg-emerald-400 rounded-full" />
                    <div className="text-right">
                        <div className="text-[10px] uppercase tracking-wider text-slate-400 font-bold">
                            TIER
                        </div>
                        <div className="text-xs font-fifa font-bold tracking-wider text-amber-300 uppercase">
                            {user.tier}
                        </div>
                    </div>
                </div>

                {user.role !== "Admin" && (
                    <div className="hidden sm:block pr-3 border-r border-white/10">
                        <div className="text-[10px] uppercase tracking-wider text-slate-400 font-bold">
                            {lang === "id" ? "Catatan Laga" : "Match Record"}
                        </div>
                        <div className="text-xs font-fifa font-bold tracking-wider text-white tabular-nums">
                            {totalMatches} {lang === "id" ? "LAGA" : "MATCHES"}{" "}
                            <span className="text-amber-400">•</span> {totalGoals}{" "}
                            {lang === "id" ? "GOL" : "GOALS"}
                        </div>
                    </div>
                )}

                <div className="flex items-center gap-2 pr-2 border-r border-white/10">
                    {user.profile_picture ? (
                        <img
                            src={user.profile_picture}
                            alt={user.full_name}
                            className="w-8 h-8 object-cover border border-amber-400/60"
                        />
                    ) : (
                        <div className="w-8 h-8 bg-amber-400 text-slate-950 font-fifa font-bold text-sm flex items-center justify-center">
                            {initials}
                        </div>
                    )}
                    <div className="hidden md:block text-left">
                        <div className="text-xs font-fifa font-bold tracking-wider text-white leading-tight uppercase max-w-[130px] truncate">
                            {user.full_name}
                        </div>
                        <div className="text-[10px] text-slate-300 tracking-wider uppercase">
                            {user.role === "Admin"
                                ? "Administrator"
                                : `${user.position || "Pemain"} • ${user.country || "Indonesia"}`}
                        </div>
                    </div>
                </div>

                <div className="flex items-center border border-white/15 text-[11px] font-fifa font-bold">
                    <button
                        type="button"
                        onClick={() => onToggleLang("id")}
                        className={`px-2 py-1 transition ${lang === "id"
                                ? "bg-amber-400 text-slate-950"
                                : "text-slate-300 hover:text-white"
                            }`}
                    >
                        ID
                    </button>
                    <button
                        type="button"
                        onClick={() => onToggleLang("en")}
                        className={`px-2 py-1 transition ${lang === "en"
                                ? "bg-amber-400 text-slate-950"
                                : "text-slate-300 hover:text-white"
                            }`}
                    >
                        EN
                    </button>
                </div>

                <button
                    type="button"
                    onClick={onOpenHelp}
                    title={lang === "id" ? "Panduan Singkat" : "Quick Help"}
                    className="w-8 h-8 bg-white/10 hover:bg-white/20 text-white font-fifa font-bold text-sm flex items-center justify-center border border-white/15"
                >
                    ?
                </button>

                <button
                    type="button"
                    onClick={onRequestLogout}
                    className="px-3 py-1.5 bg-rose-600/80 hover:bg-rose-500 text-white font-fifa font-bold text-xs tracking-wider uppercase transition"
                >
                    {lang === "id" ? "Keluar" : "Logout"}
                </button>
            </div>
        </header>
    );
}