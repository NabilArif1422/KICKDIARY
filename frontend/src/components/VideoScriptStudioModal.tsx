"use client";

import React, { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import {
    apiFetch,
    StoryItem,
    VideoSceneItem,
    VideoScriptItem,
    VideoScriptListResponse,
} from "@/lib/api";

interface VideoScriptStudioModalProps {
    story: StoryItem;
    lang: "id" | "en";
    onClose: () => void;
    onNotify: (msg: string, type: "success" | "error" | "info") => void;
}

const FPS = 30;

export default function VideoScriptStudioModal({
    story,
    lang,
    onClose,
    onNotify,
}: VideoScriptStudioModalProps) {
    const [aspectRatio, setAspectRatio] = useState<"9:16" | "16:9">("9:16");
    const [targetDuration, setTargetDuration] = useState<number>(60);
    const [videoStyle, setVideoStyle] = useState<"Dramatis" | "Taktis" | "Santai">("Dramatis");

    const [loadingList, setLoadingList] = useState(true);
    const [generating, setGenerating] = useState(false);
    const [usedQuota, setUsedQuota] = useState(0);
    const [quotaLimit, setQuotaLimit] = useState<number | null>(null);
    const [savedScripts, setSavedScripts] = useState<VideoScriptItem[]>([]);
    const [activeScript, setActiveScript] = useState<VideoScriptItem | null>(null);
    const [editableScenes, setEditableScenes] = useState<VideoSceneItem[]>([]);

    useEffect(() => {
        let cancelled = false;
        async function loadExisting() {
            setLoadingList(true);
            try {
                const res = await apiFetch<VideoScriptListResponse>(
                    `/api/stories/${story.id}/video-scripts`
                );
                if (cancelled) return;
                setUsedQuota(res.used_quota);
                setQuotaLimit(res.quota_limit);
                setSavedScripts(res.scripts || []);
                if (res.scripts && res.scripts.length > 0) {
                    const latest = res.scripts[0];
                    setActiveScript(latest);
                    setEditableScenes(latest.scenes || []);
                    setAspectRatio(latest.aspect_ratio === "16:9" ? "16:9" : "9:16");
                    setTargetDuration(latest.target_duration || 60);
                }
            } catch (err) {
                if (!cancelled) {
                    onNotify(
                        err instanceof Error ? err.message : "Gagal memuat riwayat naskah video.",
                        "error"
                    );
                }
            } finally {
                if (!cancelled) setLoadingList(false);
            }
        }
        loadExisting();
        return () => {
            cancelled = true;
        };
    }, [story.id, onNotify]);

    async function handleGenerateScript() {
        setGenerating(true);
        try {
            const created = await apiFetch<VideoScriptItem>(
                `/api/stories/${story.id}/video-script`,
                {
                    method: "POST",
                    body: JSON.stringify({
                        aspect_ratio: aspectRatio,
                        target_duration: targetDuration,
                        video_style: videoStyle,
                    }),
                }
            );
            setActiveScript(created);
            setEditableScenes(created.scenes || []);
            setUsedQuota(created.used_quota);
            setQuotaLimit(created.quota_limit);
            setSavedScripts((prev) => [created, ...prev]);
            onNotify(
                lang === "id"
                    ? "Naskah video berhasil dibuat! Siap diedit atau diunduh (.TXT / .JSON)."
                    : "Video script created! Ready to edit or download (.TXT / .JSON).",
                "success"
            );
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal membuat naskah video.",
                "error"
            );
        } finally {
            setGenerating(false);
        }
    }

    function updateSceneField(
        index: number,
        field: keyof VideoSceneItem,
        value: string | number
    ) {
        setEditableScenes((prev) =>
            prev.map((sc, idx) =>
                idx === index ? { ...sc, [field]: value } : sc
            )
        );
    }

    function buildPlainScriptText(): string {
        let cursor = 0;
        const lines = [
            `NASKAH VIDEO — ${story.title.toUpperCase()}`,
            `Format: ${aspectRatio} | Gaya: ${videoStyle} | Total Durasi: ${totalDurationSec} detik`,
            "========================================",
            "",
        ];
        editableScenes.forEach((sc) => {
            const start = cursor;
            const end = cursor + (sc.duration_sec || 6);
            cursor = end;
            lines.push(`[Scene ${sc.scene_number}: ${sc.scene_title} | ${start}s - ${end}s]`);
            lines.push(`Teks Layar : ${sc.on_screen_text}`);
            lines.push(`Voiceover  : ${sc.voiceover}`);
            lines.push(`Visual     : ${sc.visual_cue}`);
            lines.push("");
        });
        return lines.join("\n");
    }

    function handleDownloadScriptTxt() {
        if (editableScenes.length === 0) return;
        const blob = new Blob([buildPlainScriptText()], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `KICKDIARY_NaskahVideo_${story.id}.txt`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        onNotify(
            lang === "id" ? "File naskah (.TXT) berhasil diunduh!" : "Script file (.TXT) downloaded!",
            "success"
        );
    }

    function handleDownloadJson() {
        if (editableScenes.length === 0) return;
        let cursor = 0;
        const scenesWithTimeline = editableScenes.map((sc) => {
            const start = cursor;
            const dur = Math.max(2, Number(sc.duration_sec || 6));
            cursor += dur;
            return {
                ...sc,
                start_sec: start,
                end_sec: cursor,
            };
        });
        const payload = {
            fps: FPS,
            aspectRatio,
            width: aspectRatio === "9:16" ? 1080 : 1920,
            height: aspectRatio === "9:16" ? 1920 : 1080,
            totalDurationSec: cursor,
            storyTitle: story.title,
            storyType: story.story_type,
            videoStyle,
            scenes: scenesWithTimeline,
        };
        const blob = new Blob([JSON.stringify(payload, null, 2)], {
            type: "application/json",
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `KICKDIARY_VideoScript_${story.id}.json`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        onNotify(
            lang === "id" ? "File naskah (.JSON) berhasil diunduh!" : "Video script (.JSON) downloaded!",
            "success"
        );
    }

    const scenesWithTiming = useMemo(() => {
        let cursor = 0;
        return editableScenes.map((sc) => {
            const start = cursor;
            const dur = Math.max(2, Number(sc.duration_sec || 6));
            cursor += dur;
            return { scene: sc, startSec: start, endSec: cursor };
        });
    }, [editableScenes]);

    const totalDurationSec = useMemo(() => {
        return editableScenes.reduce((acc, s) => acc + Math.max(2, Number(s.duration_sec || 6)), 0);
    }, [editableScenes]);

    const quotaExhausted = quotaLimit !== null && usedQuota >= quotaLimit;

    if (typeof document === "undefined") return null;

    return createPortal(
        <div
            className="fixed inset-0 z-[9999] bg-black/85 backdrop-blur-sm flex items-center justify-center p-3 sm:p-5"
            style={{ position: "fixed", inset: 0, zIndex: 9999 }}
        >
            <div className="bg-[#0e131b] border-2 border-amber-400 w-full max-w-4xl h-[90vh] flex flex-col shadow-2xl overflow-hidden">
                {/* Header */}
                <div className="flex flex-wrap items-center justify-between gap-2 px-5 py-3.5 border-b border-white/15 bg-black/40">
                    <div>
                        <span className="text-[11px] font-fifa font-bold uppercase tracking-widest text-amber-300">
                            {lang === "id" ? "STUDIO NASKAH VIDEO KREATOR" : "CREATOR VIDEO SCRIPT STUDIO"}
                        </span>
                        <h3 className="font-fifa font-bold text-2xl uppercase text-white leading-tight">
                            {story.title}
                        </h3>
                    </div>
                    <div className="flex items-center gap-3">
                        <span
                            className={`px-2.5 py-1 text-xs font-fifa font-bold uppercase border ${
                                quotaExhausted
                                    ? "bg-rose-500/20 border-rose-400 text-rose-200"
                                    : "bg-amber-400/15 border-amber-400/50 text-amber-200"
                            }`}
                        >
                            {quotaLimit === null
                                ? lang === "id"
                                    ? "Kuota: Tanpa Batas"
                                    : "Quota: Unlimited"
                                : lang === "id"
                                  ? `Kuota Free: ${usedQuota}/${quotaLimit}`
                                  : `Free Quota: ${usedQuota}/${quotaLimit}`}
                        </span>
                        <button
                            type="button"
                            onClick={onClose}
                            className="text-slate-300 hover:text-white font-bold text-2xl px-2"
                        >
                            ×
                        </button>
                    </div>
                </div>

                {/* Generator Controls Bar */}
                <div className="px-5 py-3 border-b border-white/10 bg-black/30 flex flex-wrap items-center gap-2.5 text-xs">
                    <div className="flex items-center gap-1.5">
                        <span className="text-slate-400 uppercase font-semibold">
                            {lang === "id" ? "Rasio:" : "Ratio:"}
                        </span>
                        <button
                            type="button"
                            onClick={() => setAspectRatio("9:16")}
                            className={`px-2.5 py-1 font-fifa font-bold uppercase border ${
                                aspectRatio === "9:16"
                                    ? "bg-amber-400 text-slate-950 border-amber-300"
                                    : "bg-white/5 text-slate-200 border-white/15 hover:bg-white/15"
                            }`}
                        >
                            9:16 TikTok / Reels
                        </button>
                        <button
                            type="button"
                            onClick={() => setAspectRatio("16:9")}
                            className={`px-2.5 py-1 font-fifa font-bold uppercase border ${
                                aspectRatio === "16:9"
                                    ? "bg-amber-400 text-slate-950 border-amber-300"
                                    : "bg-white/5 text-slate-200 border-white/15 hover:bg-white/15"
                            }`}
                        >
                            16:9 YouTube
                        </button>
                    </div>

                    <select
                        value={targetDuration}
                        onChange={(e) => setTargetDuration(Number(e.target.value))}
                        className="bg-black/70 border border-white/20 text-white px-2.5 py-1.5"
                    >
                        <option value={30}>30 {lang === "id" ? "Detik (Cepat)" : "Seconds (Short)"}</option>
                        <option value={60}>60 {lang === "id" ? "Detik (Standar)" : "Seconds (Standard)"}</option>
                        <option value={90}>90 {lang === "id" ? "Detik (Mendalam)" : "Seconds (Deep Dive)"}</option>
                    </select>

                    <select
                        value={videoStyle}
                        onChange={(e) =>
                            setVideoStyle(e.target.value as "Dramatis" | "Taktis" | "Santai")
                        }
                        className="bg-black/70 border border-white/20 text-white px-2.5 py-1.5"
                    >
                        <option value="Dramatis">{lang === "id" ? "Gaya: Hype / Dramatis" : "Style: Hype / Dramatic"}</option>
                        <option value="Taktis">{lang === "id" ? "Gaya: Analisis Taktis" : "Style: Tactical Analysis"}</option>
                        <option value="Santai">{lang === "id" ? "Gaya: Storytelling Santai" : "Style: Casual Storytelling"}</option>
                    </select>

                    <button
                        type="button"
                        disabled={generating || quotaExhausted}
                        onClick={handleGenerateScript}
                        className="ml-auto px-4 py-1.5 bg-emerald-400 hover:bg-white text-slate-950 font-fifa font-bold text-sm uppercase tracking-wider disabled:opacity-50"
                    >
                        {generating
                            ? lang === "id"
                                ? "MENYUSUN NASKAH..."
                                : "BUILDING SCRIPT..."
                            : activeScript
                              ? lang === "id"
                                  ? "+ BUAT VERSI BARU"
                                  : "+ GENERATE NEW VERSION"
                              : lang === "id"
                                ? "UBAH NARASI KE NASKAH VIDEO"
                                : "CONVERT TO VIDEO SCRIPT"}
                    </button>
                </div>

                {/* Main Single-Column Spacious Storyboard Body */}
                <div className="flex-1 min-h-0 overflow-y-auto p-5 space-y-4">
                    {loadingList ? (
                        <div className="py-16 text-center text-sm text-slate-300">
                            {lang === "id" ? "Memuat studio naskah video..." : "Loading video script studio..."}
                        </div>
                    ) : editableScenes.length === 0 ? (
                        <div className="py-16 text-center space-y-3 bg-black/35 border border-dashed border-white/20 p-6">
                            <p className="font-fifa text-2xl text-amber-300 uppercase">
                                {lang === "id"
                                    ? "SIAP UBAH NARASI JADI NASKAH VIDEO?"
                                    : "READY TO TURN THIS STORY INTO A VIDEO SCRIPT?"}
                            </p>
                            <p className="text-xs text-slate-300 max-w-xl mx-auto">
                                {lang === "id"
                                    ? "Pilih rasio (9:16 TikTok/Reels atau 16:9 YouTube), durasi, dan gaya video di atas lalu klik tombol hijau. Naskah 5 adegan terstruktur siap diunduh dalam format .TXT (baca suara/CapCut) atau .JSON (produksi video/Remotion)."
                                    : "Choose your ratio (9:16 TikTok/Reels or 16:9 YouTube), duration, and style above then click the green button to generate a structured 5-scene script ready to download as .TXT or .JSON."}
                            </p>
                        </div>
                    ) : (
                        <>
                            <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-white/10">
                                <div className="text-xs text-slate-300">
                                    <span className="font-fifa font-bold text-lg text-white uppercase mr-2">
                                        {lang === "id" ? "NASKAH PER ADEGAN" : "SCENE-BY-SCENE SCRIPT"}
                                    </span>
                                    <span className="text-amber-300 font-semibold">
                                        ({editableScenes.length} Scene • {aspectRatio} • Total {totalDurationSec}d)
                                    </span>
                                </div>
                                <div className="flex flex-wrap gap-2 text-xs font-fifa">
                                    <button
                                        type="button"
                                        onClick={handleDownloadScriptTxt}
                                        className="px-3.5 py-1.5 bg-amber-400 hover:bg-white text-slate-950 uppercase font-bold"
                                    >
                                        {lang === "id" ? "Unduh Naskah (.TXT)" : "Download Script (.TXT)"}
                                    </button>
                                    <button
                                        type="button"
                                        onClick={handleDownloadJson}
                                        className="px-3.5 py-1.5 bg-cyan-500/25 hover:bg-cyan-400 text-cyan-200 hover:text-slate-950 uppercase font-bold border border-cyan-400/40"
                                    >
                                        {lang === "id" ? "Unduh JSON" : "Download JSON"}
                                    </button>
                                </div>
                            </div>

                            {savedScripts.length > 1 && (
                                <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-300">
                                    <span>{lang === "id" ? "Versi Tersimpan:" : "Saved Versions:"}</span>
                                    {savedScripts.slice(0, 5).map((sc, i) => (
                                        <button
                                            key={sc.id}
                                            type="button"
                                            onClick={() => {
                                                setActiveScript(sc);
                                                setEditableScenes(sc.scenes || []);
                                                setAspectRatio(sc.aspect_ratio === "16:9" ? "16:9" : "9:16");
                                            }}
                                            className={`px-2.5 py-0.5 border ${
                                                activeScript?.id === sc.id
                                                    ? "bg-amber-400 text-slate-950 border-amber-300 font-bold"
                                                    : "bg-white/5 border-white/15 hover:bg-white/15"
                                            }`}
                                        >
                                            v{savedScripts.length - i} ({sc.aspect_ratio} • {sc.target_duration}d)
                                        </button>
                                    ))}
                                </div>
                            )}

                            <div className="space-y-3">
                                {scenesWithTiming.map(({ scene, startSec, endSec }, idx) => (
                                    <div
                                        key={`${scene.scene_number}-${idx}`}
                                        className="bg-black/45 border border-white/15 p-4 space-y-2.5 text-xs"
                                    >
                                        <div className="flex flex-wrap items-center justify-between gap-2">
                                            <div className="flex items-center gap-2">
                                                <span className="px-2.5 py-0.5 bg-amber-400/20 border border-amber-400/50 text-amber-300 font-fifa font-bold text-sm uppercase tracking-wider">
                                                    Scene {scene.scene_number}: {scene.scene_title}
                                                </span>
                                                <span className="px-2 py-0.5 bg-white/10 text-slate-200 font-mono text-[11px]">
                                                    {startSec}s – {endSec}s
                                                </span>
                                            </div>
                                            <div className="flex items-center gap-1.5 text-slate-300">
                                                <span>{lang === "id" ? "Durasi:" : "Duration:"}</span>
                                                <input
                                                    type="number"
                                                    min={2}
                                                    max={30}
                                                    value={scene.duration_sec}
                                                    onChange={(e) =>
                                                        updateSceneField(
                                                            idx,
                                                            "duration_sec",
                                                            Math.max(2, Math.min(30, Number(e.target.value) || 4))
                                                        )
                                                    }
                                                    className="w-14 bg-black/70 border border-white/20 text-white px-1.5 py-0.5 text-center"
                                                />
                                                <span>{lang === "id" ? "dtk" : "s"}</span>
                                            </div>
                                        </div>

                                        <div>
                                            <label className="block text-[10px] uppercase text-slate-400 mb-0.5">
                                                {lang === "id" ? "Teks Layar (Headline)" : "On-Screen Headline"}
                                            </label>
                                            <input
                                                type="text"
                                                value={scene.on_screen_text}
                                                onChange={(e) =>
                                                    updateSceneField(idx, "on_screen_text", e.target.value)
                                                }
                                                className="w-full bg-black/60 border border-white/15 text-white px-3 py-1.5 font-semibold"
                                            />
                                        </div>

                                        <div>
                                            <label className="block text-[10px] uppercase text-slate-400 mb-0.5">
                                                Voiceover (VO)
                                            </label>
                                            <textarea
                                                rows={2}
                                                value={scene.voiceover}
                                                onChange={(e) =>
                                                    updateSceneField(idx, "voiceover", e.target.value)
                                                }
                                                className="w-full bg-black/60 border border-white/15 text-slate-100 px-3 py-1.5"
                                            />
                                        </div>

                                        <div>
                                            <label className="block text-[10px] uppercase text-cyan-300 mb-0.5">
                                                {lang === "id" ? "Arahan Visual / B-Roll" : "Visual / B-Roll Direction"}
                                            </label>
                                            <input
                                                type="text"
                                                value={scene.visual_cue}
                                                onChange={(e) =>
                                                    updateSceneField(idx, "visual_cue", e.target.value)
                                                }
                                                className="w-full bg-black/60 border border-cyan-400/25 text-cyan-100 px-3 py-1.5"
                                            />
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </>
                    )}
                </div>
            </div>
        </div>,
        document.body
    );
}
