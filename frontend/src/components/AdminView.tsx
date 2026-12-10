"use client";

import React, { useEffect, useState } from "react";
import { AdminLogItem, AdminUserItem, apiFetch } from "@/lib/api";

interface AdminViewProps {
    lang: "id" | "en";
    onNotify: (msg: string, type: "success" | "error" | "info") => void;
}

function formatActivityLabel(raw: string): string {
    return (raw || "")
        .replace(/_/g, " ")
        .toLowerCase()
        .replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function AdminView({ lang, onNotify }: AdminViewProps) {
    const [subTab, setSubTab] = useState<"users" | "logs">("users");
    const [users, setUsers] = useState<AdminUserItem[]>([]);
    const [logs, setLogs] = useState<AdminLogItem[]>([]);
    const [loading, setLoading] = useState(false);

    // Filter users
    const [tierFilter, setTierFilter] = useState("");
    const [userSearch, setUserSearch] = useState("");

    // Filter logs
    const [logType, setLogType] = useState("");
    const [logDate, setLogDate] = useState("");

    async function loadUsers() {
        setLoading(true);
        try {
            const params = new URLSearchParams();
            if (tierFilter) params.set("tier", tierFilter);
            if (userSearch) params.set("search", userSearch);
            const data = await apiFetch<AdminUserItem[]>(
                `/api/admin/users?${params.toString()}`
            );
            setUsers(data);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal memuat daftar user.",
                "error"
            );
        } finally {
            setLoading(false);
        }
    }

    async function loadLogs() {
        setLoading(true);
        try {
            const params = new URLSearchParams();
            if (logType) params.set("activity_type", logType);
            if (logDate) params.set("date_filter", logDate);
            const data = await apiFetch<AdminLogItem[]>(
                `/api/admin/logs?${params.toString()}`
            );
            setLogs(data);
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal memuat log aktivitas.",
                "error"
            );
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        if (subTab === "users") loadUsers();
        else loadLogs();
    }, [subTab, tierFilter, logType, logDate]);

    return (
        <div className="tab-view space-y-3">
            <div className="fifa-glass-tile p-5">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-3 mb-4">
                    <div>
                        <h2 className="font-fifa font-bold text-2xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                            {lang === "id"
                                ? "PANEL MONITORING ADMIN"
                                : "ADMIN MONITORING PANEL"}
                        </h2>
                        <p className="text-xs text-slate-300">
                            {lang === "id"
                                ? "Pantau daftar pengguna terdaftar dan jejak aktivitas sistem secara read-only."
                                : "Monitor registered users and system activity logs (read-only)."}
                        </p>
                    </div>
                    <div className="flex gap-2">
                        <button
                            type="button"
                            onClick={() => setSubTab("users")}
                            className={`px-4 py-1.5 font-fifa text-xs font-bold uppercase border ${subTab === "users"
                                    ? "bg-amber-400 text-slate-950 border-amber-300"
                                    : "bg-white/10 text-white border-white/15"
                                }`}
                        >
                            {lang === "id" ? "DAFTAR USER" : "USER LIST"}
                        </button>
                        <button
                            type="button"
                            onClick={() => setSubTab("logs")}
                            className={`px-4 py-1.5 font-fifa text-xs font-bold uppercase border ${subTab === "logs"
                                    ? "bg-amber-400 text-slate-950 border-amber-300"
                                    : "bg-white/10 text-white border-white/15"
                                }`}
                        >
                            {lang === "id" ? "LOG AKTIVITAS" : "ACTIVITY LOGS"}
                        </button>
                    </div>
                </div>

                {subTab === "users" ? (
                    <div className="space-y-3">
                        <div className="flex flex-wrap gap-2 text-xs">
                            <select
                                value={tierFilter}
                                onChange={(e) => setTierFilter(e.target.value)}
                                className="bg-black/60 border border-white/20 text-white px-3 py-1.5"
                            >
                                <option value="">{lang === "id" ? "Semua Tier" : "All Tiers"}</option>
                                <option value="Free">Free</option>
                                <option value="Premium">Premium</option>
                                <option value="Tim">Tim</option>
                            </select>
                            <input
                                type="text"
                                value={userSearch}
                                onChange={(e) => setUserSearch(e.target.value)}
                                placeholder={lang === "id" ? "Cari nama atau email..." : "Search name or email..."}
                                className="bg-black/60 border border-white/20 text-white px-3 py-1.5 flex-1 min-w-[200px]"
                            />
                            <button
                                type="button"
                                onClick={loadUsers}
                                className="px-4 py-1.5 bg-amber-400 text-slate-950 font-fifa font-bold uppercase"
                            >
                                {lang === "id" ? "CARI" : "SEARCH"}
                            </button>
                        </div>

                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs text-slate-200">
                                <thead className="bg-black/60 font-fifa uppercase text-amber-300 border-b border-white/15">
                                    <tr>
                                        <th className="p-2.5">ID</th>
                                        <th className="p-2.5">{lang === "id" ? "Nama" : "Name"}</th>
                                        <th className="p-2.5">Email</th>
                                        <th className="p-2.5">Role</th>
                                        <th className="p-2.5">Tier</th>
                                        <th className="p-2.5">Status</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-white/10">
                                    {loading ? (
                                        <tr>
                                            <td colSpan={6} className="p-6 text-center text-slate-400">
                                                Memuat data...
                                            </td>
                                        </tr>
                                    ) : users.length === 0 ? (
                                        <tr>
                                            <td colSpan={6} className="p-6 text-center text-slate-400">
                                                Tidak ada pengguna ditemukan.
                                            </td>
                                        </tr>
                                    ) : (
                                        users.map((u) => (
                                            <tr key={u.id} className="hover:bg-white/5">
                                                <td className="p-2.5 font-mono">#{u.id}</td>
                                                <td className="p-2.5 font-bold text-white">{u.full_name}</td>
                                                <td className="p-2.5">{u.email}</td>
                                                <td className="p-2.5">{u.role}</td>
                                                <td className="p-2.5 text-amber-300 font-semibold">{u.tier}</td>
                                                <td className="p-2.5 text-emerald-400">{u.status}</td>
                                            </tr>
                                        ))
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                ) : (
                    <div className="space-y-3">
                        <div className="flex flex-wrap gap-2 text-xs">
                            <select
                                value={logType}
                                onChange={(e) => setLogType(e.target.value)}
                                className="bg-black/60 border border-white/20 text-white px-3 py-1.5"
                            >
                                <option value="">{lang === "id" ? "Semua Aktivitas" : "All Activities"}</option>
                                <option value="REGISTER">Register</option>
                                <option value="LOGIN">Login</option>
                                <option value="LOGOUT">Logout</option>
                                <option value="PAYMENT_SUCCESS">Payment Success</option>
                                <option value="GENERATE_STORY">Generate Story</option>
                                <option value="GENERATE_SEASON_REVIEW">Generate Season Review</option>
                                <option value="GENERATE_FOOTBALL_DIARY">Generate Football Diary</option>
                                <option value="GENERATE_CLUB_STORY">Generate Club Story</option>
                                <option value="EXPORT_PDF">Export PDF</option>
                            </select>
                            <input
                                type="date"
                                value={logDate}
                                onChange={(e) => setLogDate(e.target.value)}
                                className="bg-black/60 border border-white/20 text-white px-3 py-1.5"
                            />
                        </div>

                        <div className="overflow-x-auto max-h-[380px] overflow-y-auto">
                            <table className="w-full text-left text-xs text-slate-200">
                                <thead className="bg-black/60 font-fifa uppercase text-amber-300 border-b border-white/15">
                                    <tr>
                                        <th className="p-2.5">{lang === "id" ? "Waktu" : "Timestamp"}</th>
                                        <th className="p-2.5">{lang === "id" ? "Aktivitas" : "Activity"}</th>
                                        <th className="p-2.5">User</th>
                                        <th className="p-2.5">{lang === "id" ? "Deskripsi" : "Description"}</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-white/10">
                                    {loading ? (
                                        <tr>
                                            <td colSpan={4} className="p-6 text-center text-slate-400">
                                                Memuat log...
                                            </td>
                                        </tr>
                                    ) : logs.length === 0 ? (
                                        <tr>
                                            <td colSpan={4} className="p-6 text-center text-slate-400">
                                                Belum ada log aktivitas.
                                            </td>
                                        </tr>
                                    ) : (
                                        logs.map((l) => (
                                            <tr key={l.id} className="hover:bg-white/5">
                                                <td className="p-2.5 font-mono whitespace-nowrap">
                                                    {new Date(l.timestamp).toLocaleString("id-ID")}
                                                </td>
                                                <td className="p-2.5 text-amber-300 font-bold">
                                                    {formatActivityLabel(l.activity_type)}
                                                </td>
                                                <td className="p-2.5">{l.user_email || "-"}</td>
                                                <td className="p-2.5">{l.description}</td>
                                            </tr>
                                        ))
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}