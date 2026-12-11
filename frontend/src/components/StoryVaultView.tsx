"use client";

import React, { useState } from "react";
import { API_BASE_URL, apiFetch, getToken, StoryItem } from "@/lib/api";
import VideoScriptStudioModal from "@/components/VideoScriptStudioModal";

interface StoryVaultViewProps {
    stories: StoryItem[];
    lang: "id" | "en";
    onNotify: (msg: string, type: "success" | "error" | "info") => void;
    onRefreshStories: () => Promise<void>;
}

export default function StoryVaultView({
    stories,
    lang,
    onNotify,
    onRefreshStories,
}: StoryVaultViewProps) {
    const [filterType, setFilterType] = useState<string>("all");
    const [selectedStory, setSelectedStory] = useState<StoryItem | null>(null);
    const [videoStudioStory, setVideoStudioStory] = useState<StoryItem | null>(null);
    const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null);
    const [shareLink, setShareLink] = useState<string | null>(null);
    const [readyPdf, setReadyPdf] = useState<{
        storyId: number;
        blobUrl: string;
        storageUrl: string;
        filename: string;
    } | null>(null);

    const filtered = stories.filter((s) =>
        filterType === "all" ? true : s.story_type === filterType
    );

    async function handleDeleteStory(id: number) {
        try {
            await apiFetch(`/api/stories/${id}`, { method: "DELETE" });
            onNotify("Story berhasil dihapus.", "success");
            setConfirmDeleteId(null);
            if (selectedStory?.id === id) setSelectedStory(null);
            await onRefreshStories();
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menghapus story.",
                "error"
            );
        }
    }

    async function handleExportPdf(storyId: number) {
        try {
            const token = getToken();
            const res = await fetch(`${API_BASE_URL}/api/stories/${storyId}/export-pdf`, {
                headers: { Authorization: `Bearer ${token}` },
            });
            if (!res.ok) {
                const err = await res.json().catch(() => ({}));
                throw new Error(err.detail || "Gagal membuat PDF, coba lagi");
            }
            const blob = await res.blob();
            const blobUrl = window.URL.createObjectURL(blob);
            const storageHeader = res.headers.get("X-Storage-Url") || `/static/storage/pdfs/KICKDIARY_Story_${storyId}.pdf`;
            setReadyPdf({
                storyId,
                blobUrl,
                storageUrl: `${API_BASE_URL}${storageHeader}`,
                filename: `KICKDIARY_Story_${storyId}.pdf`,
            });
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal membuat PDF, coba lagi",
                "error"
            );
        }
    }

    function handleTriggerPdfDownload() {
        if (!readyPdf) return;
        const link = document.createElement("a");
        link.href = readyPdf.blobUrl;
        link.download = readyPdf.filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(readyPdf.blobUrl);
        setReadyPdf(null);
        onNotify(
            lang === "id"
                ? "Dokumen PDF berhasil diunduh!"
                : "PDF document downloaded successfully!",
            "success"
        );
    }

    async function handleShareStory(storyId: number) {
        try {
            const data = await apiFetch<{ app_share_url: string; share_url: string }>(
                `/api/stories/${storyId}/share`,
                { method: "POST" }
            );
            const url = `${window.location.origin}/?shared_story=${storyId}`;
            setShareLink(url || data.app_share_url);
            if (navigator.clipboard) {
                await navigator.clipboard.writeText(url);
                onNotify("Link berhasil disalin ke clipboard!", "success");
            }
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal membuat link share.",
                "error"
            );
        }
    }

    return (
        <div className="tab-view space-y-3">
            <div className="fifa-glass-tile p-5">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-white/10 pb-4 mb-4">
                    <div>
                        <h2 className="font-fifa font-bold text-3xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                            STORY VAULT
                        </h2>
                        <p className="text-xs text-slate-300 fifa-text-shadow-sub">
                            {lang === "id"
                                ? "Kumpulan seluruh narasi pertandingan dan ulasan musim yang telah dibuat."
                                : "Archive of all your generated match stories and season reviews."}
                        </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                        {["all", "Match Story", "Season Review", "Football Diary", "Player Spotlight", "Club Story"].map((type) => (
                            <button
                                key={type}
                                type="button"
                                onClick={() => setFilterType(type)}
                                className={`px-3 py-1.5 font-fifa font-bold text-xs uppercase tracking-wider border ${filterType === type
                                    ? "bg-amber-400 text-slate-950 border-amber-300"
                                    : "bg-white/10 text-white border-white/10 hover:bg-white/20"
                                    }`}
                            >
                                {type === "all" ? (lang === "id" ? "SEMUA" : "ALL") : type}
                            </button>
                        ))}
                    </div>
                </div>

                {filtered.length === 0 ? (
                    <div className="py-12 text-center text-sm text-slate-300 bg-black/30 border border-white/10">
                        {lang === "id"
                            ? "Belum ada story yang di-generate."
                            : "No stories generated yet."}
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                        {filtered.map((s) => (
                            <article
                                key={s.id}
                                className="bg-black/45 border border-white/15 p-4 flex flex-col justify-between hover:border-amber-400 transition"
                            >
                                <div>
                                    <div className="flex justify-between text-xs font-fifa font-bold text-amber-300 mb-1">
                                        <span>{s.story_type}</span>
                                        <span className="text-slate-400">
                                            {new Date(s.created_at).toLocaleDateString("id-ID")}
                                        </span>
                                    </div>
                                    <h3 className="font-fifa font-bold text-lg text-white uppercase leading-snug">
                                        {s.title}
                                    </h3>
                                    <p className="text-xs text-slate-300 mt-2 line-clamp-3">
                                        {s.content}
                                    </p>
                                </div>

                                <div className="mt-4 pt-3 border-t border-white/10 flex flex-wrap items-center justify-between gap-2">
                                    <button
                                        type="button"
                                        onClick={() => setSelectedStory(s)}
                                        className="text-xs font-fifa font-bold text-amber-300 uppercase hover:underline"
                                    >
                                        {lang === "id" ? "BACA LENGKAP →" : "READ FULL →"}
                                    </button>
                                    <div className="flex items-center gap-2 text-xs font-fifa">
                                        <button
                                            type="button"
                                            onClick={() => setVideoStudioStory(s)}
                                            className="px-2 py-1 bg-emerald-500/20 hover:bg-emerald-400 text-emerald-200 hover:text-slate-950 uppercase font-bold"
                                        >
                                            {lang === "id" ? "Naskah Video" : "Video Script"}
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => handleExportPdf(s.id)}
                                            className="px-2 py-1 bg-white/10 hover:bg-amber-400 hover:text-slate-950 text-white uppercase"
                                        >
                                            PDF
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => handleShareStory(s.id)}
                                            className="px-2 py-1 bg-white/10 hover:bg-cyan-400 hover:text-slate-950 text-white uppercase"
                                        >
                                            Share
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => setConfirmDeleteId(s.id)}
                                            className="px-2 py-1 bg-rose-500/20 hover:bg-rose-500 text-rose-200 hover:text-white uppercase"
                                        >
                                            {lang === "id" ? "Hapus" : "Del"}
                                        </button>
                                    </div>
                                </div>
                            </article>
                        ))}
                    </div>
                )}
            </div>

            {/* MODAL BACA NARASI LENGKAP */}
            {selectedStory && (
                <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
                    <div className="bg-[#12161c] border-2 border-amber-400 w-full max-w-2xl p-6 max-h-[85vh] flex flex-col">
                        <div className="flex items-center justify-between border-b border-white/10 pb-3 mb-4">
                            <div>
                                <span className="text-xs font-fifa uppercase text-amber-300">
                                    {selectedStory.story_type} • {selectedStory.narrative_style}
                                </span>
                                <h3 className="font-fifa font-bold text-2xl uppercase text-white">
                                    {selectedStory.title}
                                </h3>
                            </div>
                            <button
                                type="button"
                                onClick={() => setSelectedStory(null)}
                                className="text-slate-400 hover:text-white font-bold text-2xl px-2"
                            >
                                ×
                            </button>
                        </div>
                        <div className="text-sm text-slate-200 leading-relaxed whitespace-pre-line overflow-y-auto pr-2 mb-5">
                            {selectedStory.content}
                        </div>
                        <div className="flex flex-wrap justify-end gap-2 pt-3 border-t border-white/10">
                            <button
                                type="button"
                                onClick={() => setConfirmDeleteId(selectedStory.id)}
                                className="px-4 py-2 bg-rose-500/20 hover:bg-rose-600 text-rose-200 hover:text-white font-fifa font-bold text-xs uppercase"
                            >
                                {lang === "id" ? "HAPUS STORY" : "DELETE STORY"}
                            </button>
                            <button
                                type="button"
                                onClick={() => {
                                    setVideoStudioStory(selectedStory);
                                    setSelectedStory(null);
                                }}
                                className="px-4 py-2 bg-emerald-500/25 hover:bg-emerald-400 text-emerald-200 hover:text-slate-950 font-fifa font-bold text-xs uppercase"
                            >
                                {lang === "id" ? "BUAT NASKAH VIDEO" : "CREATE VIDEO SCRIPT"}
                            </button>
                            <button
                                type="button"
                                onClick={() => handleExportPdf(selectedStory.id)}
                                className="px-4 py-2 bg-white/10 hover:bg-amber-400 hover:text-slate-950 text-white font-fifa font-bold text-xs uppercase"
                            >
                                {lang === "id" ? "EKSPOR KE PDF" : "EXPORT TO PDF"}
                            </button>
                            <button
                                type="button"
                                onClick={() => handleShareStory(selectedStory.id)}
                                className="px-4 py-2 bg-cyan-500/20 hover:bg-cyan-400 text-cyan-200 hover:text-slate-950 font-fifa font-bold text-xs uppercase"
                            >
                                {lang === "id" ? "BAGIKAN" : "SHARE"}
                            </button>
                            <button
                                type="button"
                                onClick={() => setSelectedStory(null)}
                                className="px-5 py-2 bg-amber-400 text-slate-950 font-fifa font-bold text-xs uppercase"
                            >
                                {lang === "id" ? "SELESAI / TUTUP" : "DONE / CLOSE"}
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* MODAL FILE PDF SIAP DIUNDUH (UC-024 Langkah 6-7 & Sequence Diagram 24) */}
            {readyPdf && (
                <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
                    <div className="fifa-glass-tile border-2 border-amber-400 max-w-md w-full p-5 space-y-4">
                        <h4 className="font-fifa text-xl text-white uppercase">
                            {lang === "id"
                                ? "File PDF Berhasil Di-Generate"
                                : "PDF File Generated Successfully"}
                        </h4>
                        <p className="text-xs text-slate-300">
                            {lang === "id"
                                ? `Dokumen ${readyPdf.filename} telah selesai dibuat dan siap diunduh ke perangkat Anda.`
                                : `Document ${readyPdf.filename} is ready to download to your device.`}
                        </p>
                        <div className="flex justify-end gap-2">
                            <button
                                type="button"
                                onClick={() => {
                                    window.URL.revokeObjectURL(readyPdf.blobUrl);
                                    setReadyPdf(null);
                                }}
                                className="px-4 py-2 bg-white/10 text-white font-fifa text-xs uppercase"
                            >
                                {lang === "id" ? "Batal" : "Cancel"}
                            </button>
                            <button
                                type="button"
                                onClick={handleTriggerPdfDownload}
                                className="px-5 py-2 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-xs uppercase"
                            >
                                {lang === "id" ? "UNDUH FILE PDF" : "DOWNLOAD PDF FILE"}
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* MODAL LINK SHARE */}
            {shareLink && (
                <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
                    <div className="fifa-glass-tile border-2 border-cyan-400 max-w-md w-full p-5 space-y-3">
                        <h4 className="font-fifa text-xl text-white uppercase">
                            {lang === "id" ? "Tautan Story Siap Dibagikan" : "Shareable Link"}
                        </h4>
                        <input
                            type="text"
                            readOnly
                            value={shareLink}
                            className="w-full bg-black/70 border border-white/20 text-cyan-300 text-xs px-3 py-2"
                        />
                        <div className="flex justify-end gap-2">
                            <button
                                type="button"
                                onClick={() => setShareLink(null)}
                                className="px-4 py-1.5 bg-amber-400 text-slate-950 font-fifa font-bold text-xs uppercase"
                            >
                                {lang === "id" ? "Selesai" : "Done"}
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* MODAL KONFIRMASI HAPUS STORY */}
            {confirmDeleteId !== null && (
                <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
                    <div className="fifa-glass-tile border-2 border-rose-500 max-w-sm w-full p-5 space-y-4">
                        <h4 className="font-fifa text-xl text-white uppercase">
                            {lang === "id" ? "Hapus Story?" : "Delete Story?"}
                        </h4>
                        <p className="text-xs text-slate-300">
                            {lang === "id"
                                ? "Story yang sudah dihapus tidak dapat dikembalikan. Lanjutkan?"
                                : "Deleted story cannot be recovered. Continue?"}
                        </p>
                        <div className="flex justify-end gap-2">
                            <button
                                type="button"
                                onClick={() => setConfirmDeleteId(null)}
                                className="px-4 py-1.5 bg-white/10 text-white font-fifa text-xs uppercase"
                            >
                                {lang === "id" ? "Batal" : "Cancel"}
                            </button>
                            <button
                                type="button"
                                onClick={() => handleDeleteStory(confirmDeleteId)}
                                className="px-4 py-1.5 bg-rose-600 text-white font-fifa text-xs uppercase font-bold"
                            >
                                {lang === "id" ? "Ya, Hapus" : "Yes, Delete"}
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* STUDIO NASKAH VIDEO & LIVE PREVIEW REMOTION */}
            {videoStudioStory && (
                <VideoScriptStudioModal
                    story={videoStudioStory}
                    lang={lang}
                    onClose={() => setVideoStudioStory(null)}
                    onNotify={onNotify}
                />
            )}
        </div>
    );
}
