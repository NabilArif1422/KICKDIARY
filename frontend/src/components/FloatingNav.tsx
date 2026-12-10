"use client";

import React from "react";

export type TabKey = "home" | "play" | "story-vault" | "profile" | "admin";

interface FloatingNavProps {
    activeTab: TabKey;
    onSelectTab: (tab: TabKey) => void;
    isAdmin: boolean;
    lang: "id" | "en";
}

export default function FloatingNav({
    activeTab,
    onSelectTab,
    isAdmin,
    lang,
}: FloatingNavProps) {
    const userTabs: Array<{ key: TabKey; label: string }> = [
        { key: "home", label: "HOME" },
        { key: "play", label: "PLAY" },
        { key: "story-vault", label: "STORY VAULT" },
        { key: "profile", label: lang === "id" ? "PROFIL" : "PROFILE" },
    ];

    const adminTabs: Array<{ key: TabKey; label: string }> = [
        {
            key: "admin",
            label: lang === "id" ? "MONITORING ADMIN" : "ADMIN MONITORING",
        },
    ];

    const tabs = isAdmin ? adminTabs : userTabs;

    return (
        <nav
            aria-label="Navigasi Utama"
            className="flex items-center gap-0.5 mb-1.5 overflow-x-auto"
        >
            {tabs.map((tab) => {
                const isActive = activeTab === tab.key;
                return (
                    <button
                        key={tab.key}
                        type="button"
                        onClick={() => onSelectTab(tab.key)}
                        className={`px-6 py-2 font-fifa text-base font-bold tracking-wider transition-all uppercase flex items-center gap-2 whitespace-nowrap ${isActive
                                ? "tab-button-active fifa-text-shadow-heading"
                                : "tab-button-inactive hover:bg-[#1a2336]/80 hover:text-white fifa-text-shadow-sub"
                            }`}
                    >
                        {isActive && (
                            <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
                        )}
                        <span>{tab.label}</span>
                    </button>
                );
            })}
        </nav>
    );
}