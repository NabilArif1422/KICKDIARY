"use client";

import React, { useEffect, useState } from "react";
import {
    apiFetch,
    MatchItem,
    StoryItem,
    SubscriptionPlanItem,
    SubscriptionTransactionItem,
    UserProfile,
} from "@/lib/api";
import { FOOTBALL_POSITIONS, getRolesForPosition } from "@/lib/footballOptions";

interface ProfileViewProps {
    user: UserProfile;
    matches: MatchItem[];
    stories: StoryItem[];
    lang: "id" | "en";
    onNotify: (msg: string, type: "success" | "error" | "info") => void;
    onProfileUpdated: (updated: UserProfile) => void;
}

export default function ProfileView({
    user,
    matches,
    stories,
    lang,
    onNotify,
    onProfileUpdated,
}: ProfileViewProps) {
    const initialPos = user.position || "ST - Striker";
    const initialRole = user.playstyle || getRolesForPosition(initialPos)[0];
    const [fullName, setFullName] = useState(user.full_name || "");
    const [position, setPosition] = useState(initialPos);
    const [selectedRoleOption, setSelectedRoleOption] = useState(
        getRolesForPosition(initialPos).includes(initialRole) ? initialRole : "__custom__"
    );
    const [playstyle, setPlaystyle] = useState(initialRole);
    const [country, setCountry] = useState(user.country || "Indonesia");
    const [bio, setBio] = useState(user.bio || "");
    const [photoPreview, setPhotoPreview] = useState<string>(
        user.profile_picture || ""
    );
    const [isEditing, setIsEditing] = useState(false);
    const [saving, setSaving] = useState(false);

    // --- STATE UPGRADE & PEMBAYARAN LANGGANAN MIDTRANS SANDBOX (UC-007 & UC-008) ---
    const [showUpgradeModal, setShowUpgradeModal] = useState(false);
    const [plans, setPlans] = useState<SubscriptionPlanItem[]>([]);
    const [selectedTier, setSelectedTier] = useState<"Premium" | "Tim">("Premium");
    const [paymentMethod, setPaymentMethod] = useState<"qris" | "virtual_account" | "gopay" | "credit_card">("qris");
    const [selectedBank, setSelectedBank] = useState<"bca" | "bni" | "bri">("bca");
    const [activeTx, setActiveTx] = useState<SubscriptionTransactionItem | null>(null);
    const [processingPayment, setProcessingPayment] = useState(false);

    // Auto-polling status pembayaran ke server Midtrans Sandbox setiap 3 detik saat PENDING
    useEffect(() => {
        if (!showUpgradeModal || !activeTx || activeTx.status !== "PENDING") return;
        const timer = window.setInterval(async () => {
            try {
                const st = await apiFetch<SubscriptionTransactionItem>(
                    `/api/subscriptions/status/${activeTx.order_id}`
                );
                if (st.status !== "PENDING") {
                    setActiveTx(st);
                    if (st.status === "SETTLEMENT") {
                        const freshProfile = await apiFetch<UserProfile>("/api/auth/profile");
                        onProfileUpdated(freshProfile);
                        onNotify(st.message, "success");
                    } else if (st.status === "EXPIRED" || st.status === "FAILED") {
                        onNotify(st.message, "error");
                    }
                }
            } catch {
                // abaikan error jaringan sementara saat polling
            }
        }, 3000);
        return () => window.clearInterval(timer);
    }, [showUpgradeModal, activeTx?.order_id, activeTx?.status]);

    const totalMatches = matches.length;
    const totalGoals = matches.reduce((acc, m) => acc + (m.goals || 0), 0);
    const totalAssists = matches.reduce((acc, m) => acc + (m.assists || 0), 0);
    const totalWins = matches.filter((m) => m.score_home > m.score_away).length;
    const totalMinutes = matches.reduce(
        (acc, m) => acc + (m.minutes_played || 0),
        0
    );

    const initials = (user.full_name || "U")
        .split(" ")
        .map((w) => w[0])
        .join("")
        .slice(0, 2)
        .toUpperCase();

    function handlePhotoFileChange(e: React.ChangeEvent<HTMLInputElement>) {
        const file = e.target.files?.[0];
        if (!file) return;
        if (file.size > 2 * 1024 * 1024) {
            onNotify("Ukuran foto maksimal 2MB", "error");
            e.target.value = "";
            return;
        }
        const reader = new FileReader();
        reader.onload = () => {
            if (typeof reader.result === "string") {
                setPhotoPreview(reader.result);
            }
        };
        reader.readAsDataURL(file);
    }

    async function handleSaveProfile(e: React.FormEvent) {
        e.preventDefault();
        setSaving(true);
        try {
            const updated = await apiFetch<UserProfile>("/api/auth/profile", {
                method: "PUT",
                body: JSON.stringify({
                    full_name: fullName,
                    position,
                    playstyle,
                    country,
                    bio,
                    profile_picture: photoPreview || null,
                }),
            });
            onProfileUpdated(updated);
            setIsEditing(false);
            onNotify(
                lang === "id"
                    ? "Profil berhasil diperbarui!"
                    : "Profile updated successfully!",
                "success"
            );
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Gagal menyimpan perubahan.",
                "error"
            );
        } finally {
            setSaving(false);
        }
    }

    async function handleOpenUpgradeModal() {
        setShowUpgradeModal(true);
        setActiveTx(null);
        try {
            const list = await apiFetch<SubscriptionPlanItem[]>("/api/subscriptions/plans");
            setPlans(list);
        } catch {
            // fallback jika gagal memuat daftar paket
        }
    }

    async function handleCheckoutMidtrans() {
        setProcessingPayment(true);
        try {
            const tx = await apiFetch<SubscriptionTransactionItem>("/api/subscriptions/checkout", {
                method: "POST",
                body: JSON.stringify({
                    target_tier: selectedTier,
                    payment_method: paymentMethod,
                    bank: selectedBank,
                }),
            });
            setActiveTx(tx);
            onNotify(tx.message, "info");
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Sistem pembayaran sedang gangguan, coba lagi nanti",
                "error"
            );
        } finally {
            setProcessingPayment(false);
        }
    }

    async function handleSimulateMidtransWebhook(txStatus: "settlement" | "expire") {
        if (!activeTx) return;
        setProcessingPayment(true);
        try {
            const updatedTx = await apiFetch<SubscriptionTransactionItem>("/api/subscriptions/webhook", {
                method: "POST",
                body: JSON.stringify({
                    order_id: activeTx.order_id,
                    transaction_status: txStatus,
                }),
            });
            setActiveTx(updatedTx);
            if (updatedTx.status === "SETTLEMENT") {
                const freshProfile = await apiFetch<UserProfile>("/api/auth/profile");
                onProfileUpdated(freshProfile);
                onNotify(updatedTx.message, "success");
            }
        } catch (err) {
            onNotify(
                err instanceof Error ? err.message : "Waktu pembayaran habis, silakan buat pesanan baru",
                "error"
            );
            setActiveTx(null);
        } finally {
            setProcessingPayment(false);
        }
    }

    async function handleCheckManualStatus() {
        if (!activeTx) return;
        try {
            const st = await apiFetch<SubscriptionTransactionItem>(`/api/subscriptions/status/${activeTx.order_id}`);
            setActiveTx(st);
            onNotify(st.message, st.status === "SETTLEMENT" ? "success" : "info");
            if (st.status === "SETTLEMENT") {
                const freshProfile = await apiFetch<UserProfile>("/api/auth/profile");
                onProfileUpdated(freshProfile);
            }
        } catch (err) {
            onNotify(err instanceof Error ? err.message : "Gagal memeriksa status.", "error");
        }
    }

    return (
        <div className="tab-view">
            <div className="grid grid-cols-12 gap-4 fifa-glass-tile p-6">
                {/* Kiri: Kartu Bio & Foto Profil */}
                <div className="col-span-12 md:col-span-4 md:border-r border-white/10 md:pr-6 flex flex-col items-center text-center">
                    <div className="fut-card-shield w-44 bg-gradient-to-b from-[#f2d024] via-[#c99f18] to-[#403309] p-3 text-black shadow-2xl mb-4">
                        <div className="flex justify-between items-center pb-1 border-b border-black/30">
                            <div className="text-left">
                                <div className="text-xl font-fifa font-black leading-none uppercase truncate max-w-[85px]">
                                    {user.full_name.split(" ")[0]}
                                </div>
                                <div className="text-xs font-fifa font-bold uppercase">
                                    {user.position || "PLAYER"}
                                </div>
                            </div>
                            {photoPreview ? (
                                <img
                                    src={photoPreview}
                                    alt={user.full_name}
                                    className="w-12 h-12 object-cover border border-black/30"
                                />
                            ) : (
                                <div className="w-12 h-12 bg-black/20 flex items-center justify-center font-fifa font-bold text-xl">
                                    {initials}
                                </div>
                            )}
                        </div>

                        <div className="grid grid-cols-2 text-xs font-fifa font-bold pt-2 gap-x-2 tabular-nums">
                            <div>{totalMatches} {lang === "id" ? "LAG" : "MAT"}</div>
                            <div>{totalWins} {lang === "id" ? "MNG" : "WIN"}</div>
                            <div>{totalGoals} {lang === "id" ? "GOL" : "GLS"}</div>
                            <div>{totalMinutes} {lang === "id" ? "MNT" : "MIN"}</div>
                            <div>{totalAssists} AST</div>
                            <div>{stories.length} STY</div>
                        </div>
                    </div>

                    <h3 className="font-fifa font-bold text-2xl text-white uppercase fifa-text-shadow-heading">
                        {user.full_name}
                    </h3>
                    <p className="text-xs text-amber-300 font-semibold mt-0.5">
                        {user.position || "Pemain"}
                        {user.playstyle ? ` (${user.playstyle})` : ""} • {user.country || "Indonesia"}
                    </p>
                    <span className="mt-2 px-3 py-0.5 bg-amber-400/20 border border-amber-400/40 text-amber-300 font-fifa text-xs uppercase">
                        TIER: {user.tier}
                    </span>
                    {user.subscription_expires_at && user.tier !== "Free" && (
                        <p className="text-[11px] text-emerald-300 mt-1">
                            {lang === "id" ? "Aktif hingga:" : "Active until:"}{" "}
                            {new Date(user.subscription_expires_at).toLocaleDateString("id-ID", {
                                day: "numeric",
                                month: "short",
                                year: "numeric",
                            })}
                        </p>
                    )}
                    <button
                        type="button"
                        onClick={() => {
                            if (user.recommended_tier === "Tim" || user.recommended_tier === "Premium") {
                                setSelectedTier(user.recommended_tier);
                            } else if (user.tier === "Premium") {
                                setSelectedTier("Tim");
                            }
                            handleOpenUpgradeModal();
                        }}
                        className="mt-3 w-full py-2 bg-gradient-to-r from-amber-400 to-cyan-400 hover:from-white hover:to-white text-slate-950 font-fifa font-bold text-xs uppercase tracking-wider shadow-lg"
                    >
                        {user.recommended_tier
                            ? lang === "id"
                                ? `PERPANJANG ${user.recommended_tier.toUpperCase()} (REKOMENDASI)`
                                : `RENEW ${user.recommended_tier.toUpperCase()} (RECOMMENDED)`
                            : lang === "id"
                                ? "UPGRADE LANGGANAN"
                                : "UPGRADE PLAN"}
                    </button>
                </div>

                {/* Kanan: Mode Baca Data Profil (UC-005) & Form Edit Profil (UC-006) */}
                <div className="col-span-12 md:col-span-8">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3 mb-4">
                        <div>
                            <h3 className="font-fifa font-bold text-2xl uppercase tracking-wider text-white fifa-text-shadow-heading">
                                {isEditing
                                    ? lang === "id"
                                        ? "UBAH DATA PROFIL"
                                        : "EDIT PROFILE"
                                    : lang === "id"
                                        ? "INFORMASI DATA PROFIL"
                                        : "PROFILE INFORMATION"}
                            </h3>
                            <p className="text-xs text-slate-300">
                                {isEditing
                                    ? lang === "id"
                                        ? "Perbarui identitas, foto profil (maksimal 2MB), dan biodata kamu."
                                        : "Update your identity, profile photo (max 2MB), and bio."
                                    : lang === "id"
                                        ? "Rincian identitas akun dan informasi profil pemain aktif."
                                        : "Account identity details and active player profile information."}
                            </p>
                        </div>

                        {!isEditing && (
                            <button
                                type="button"
                                onClick={() => setIsEditing(true)}
                                className="fifa-btn-action px-5 py-2 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-xs uppercase tracking-wider"
                            >
                                {lang === "id" ? "UBAH PROFIL" : "EDIT PROFILE"}
                            </button>
                        )}
                    </div>

                    {!isEditing ? (
                        <div className="space-y-4 text-xs">
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                <div className="bg-black/45 border border-white/15 p-3.5">
                                    <span className="block text-slate-400 font-semibold uppercase mb-1">
                                        {lang === "id" ? "Nama Lengkap" : "Full Name"}
                                    </span>
                                    <p className="text-sm font-bold text-white">{user.full_name}</p>
                                </div>
                                <div className="bg-black/45 border border-white/15 p-3.5">
                                    <span className="block text-slate-400 font-semibold uppercase mb-1">
                                        Email
                                    </span>
                                    <p className="text-sm font-bold text-slate-200">{user.email}</p>
                                </div>
                                <div className="bg-black/45 border border-white/15 p-3.5">
                                    <span className="block text-slate-400 font-semibold uppercase mb-1">
                                        {lang === "id" ? "Posisi Bermain" : "Position"}
                                    </span>
                                    <p className="text-sm font-bold text-amber-300">
                                        {user.position || "ST - Striker"}
                                    </p>
                                </div>
                                <div className="bg-black/45 border border-white/15 p-3.5">
                                    <span className="block text-slate-400 font-semibold uppercase mb-1">
                                        {lang === "id" ? "Role / Tipe Bermain" : "Player Role"}
                                    </span>
                                    <p className="text-sm font-bold text-cyan-300">
                                        {user.playstyle || getRolesForPosition(user.position || "ST - Striker")[0]}
                                    </p>
                                </div>
                                <div className="bg-black/45 border border-white/15 p-3.5 sm:col-span-2">
                                    <span className="block text-slate-400 font-semibold uppercase mb-1">
                                        {lang === "id" ? "Negara" : "Country"}
                                    </span>
                                    <p className="text-sm font-bold text-white">
                                        {user.country || "Indonesia"}
                                    </p>
                                </div>
                            </div>

                            <div className="bg-black/45 border border-white/15 p-3.5">
                                <span className="block text-slate-400 font-semibold uppercase mb-1">
                                    Bio
                                </span>
                                <p className="text-sm text-slate-200 leading-relaxed">
                                    {user.bio
                                        ? lang === "en" &&
                                          user.bio.trim() === "Pemain sepakbola amatir bersemangat tinggi."
                                            ? "Passionate amateur football player."
                                            : user.bio
                                        : lang === "id"
                                            ? "Belum ada catatan biodata."
                                            : "No bio description yet."}
                                </p>
                            </div>
                        </div>
                    ) : (
                        <form onSubmit={handleSaveProfile} className="space-y-4 text-xs">
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Nama Lengkap" : "Full Name"}
                                    </label>
                                    <input
                                        type="text"
                                        required
                                        value={fullName}
                                        onChange={(e) => setFullName(e.target.value)}
                                        className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400"
                                    />
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Posisi Bermain" : "Position"}
                                    </label>
                                    <select
                                        value={position}
                                        onChange={(e) => {
                                            const nextPos = e.target.value;
                                            setPosition(nextPos);
                                            const roles = getRolesForPosition(nextPos);
                                            if (selectedRoleOption !== "__custom__" && !roles.includes(playstyle)) {
                                                setSelectedRoleOption(roles[0]);
                                                setPlaystyle(roles[0]);
                                            }
                                        }}
                                        className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400"
                                    >
                                        {!FOOTBALL_POSITIONS.includes(position as (typeof FOOTBALL_POSITIONS)[number]) && position && (
                                            <option value={position}>{position}</option>
                                        )}
                                        {FOOTBALL_POSITIONS.map((pos) => (
                                            <option key={pos} value={pos}>
                                                {pos}
                                            </option>
                                        ))}
                                    </select>
                                </div>
                            </div>

                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                <div className="space-y-2">
                                    <label className="block text-slate-300 font-semibold uppercase">
                                        {lang === "id" ? "Role / Tipe Bermain" : "Player Role"}
                                    </label>
                                    <select
                                        value={selectedRoleOption}
                                        onChange={(e) => {
                                            const val = e.target.value;
                                            setSelectedRoleOption(val);
                                            if (val === "__custom__") {
                                                setPlaystyle("");
                                            } else {
                                                setPlaystyle(val);
                                            }
                                        }}
                                        className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400"
                                    >
                                        {getRolesForPosition(position).map((r) => (
                                            <option key={r} value={r}>
                                                {r}
                                            </option>
                                        ))}
                                        <option value="__custom__">
                                            {lang === "id" ? "Lainnya (Ketik Tipe Bermain Kustom)" : "Other (Custom Role)"}
                                        </option>
                                    </select>
                                    {selectedRoleOption === "__custom__" && (
                                        <input
                                            type="text"
                                            required
                                            minLength={2}
                                            value={playstyle}
                                            onChange={(e) => setPlaystyle(e.target.value)}
                                            placeholder="Contoh: Raumdeuter, Regista, Mezzala, Trequartista"
                                            className="w-full bg-black/60 border border-amber-400/50 text-white px-3 py-2 text-sm focus:border-amber-400"
                                        />
                                    )}
                                </div>
                                <div>
                                    <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                        {lang === "id" ? "Negara" : "Country"}
                                    </label>
                                    <input
                                        type="text"
                                        required
                                        value={country}
                                        onChange={(e) => setCountry(e.target.value)}
                                        className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400"
                                    />
                                </div>
                            </div>

                            <div>
                                <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                    {lang === "id"
                                        ? "Upload Foto Profil (Maks 2MB)"
                                        : "Upload Photo (Max 2MB)"}
                                </label>
                                <input
                                    type="file"
                                    accept="image/*"
                                    onChange={handlePhotoFileChange}
                                    className="w-full bg-black/60 border border-white/20 text-slate-200 px-2 py-1.5 text-xs"
                                />
                            </div>

                            <div>
                                <label className="block text-slate-300 font-semibold mb-1 uppercase">
                                    Bio
                                </label>
                                <textarea
                                    rows={3}
                                    value={bio}
                                    onChange={(e) => setBio(e.target.value)}
                                    className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400 resize-none"
                                />
                            </div>

                            <div className="flex items-center gap-2">
                                <button
                                    type="submit"
                                    disabled={saving}
                                    className="fifa-btn-action px-6 py-2.5 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-sm uppercase tracking-wider disabled:opacity-60"
                                >
                                    {saving
                                        ? lang === "id"
                                            ? "MENYIMPAN..."
                                            : "SAVING..."
                                        : lang === "id"
                                            ? "SIMPAN PERUBAHAN"
                                            : "SAVE CHANGES"}
                                </button>
                                <button
                                    type="button"
                                    onClick={() => {
                                        setFullName(user.full_name || "");
                                        setPosition(user.position || "Striker");
                                        setCountry(user.country || "Indonesia");
                                        setBio(user.bio || "");
                                        setPhotoPreview(user.profile_picture || "");
                                        setIsEditing(false);
                                    }}
                                    className="px-5 py-2.5 bg-white/10 hover:bg-white/20 text-white font-fifa font-bold text-sm uppercase tracking-wider"
                                >
                                    {lang === "id" ? "BATAL" : "CANCEL"}
                                </button>
                            </div>
                        </form>
                    )}
                </div>
            </div>

            {/* MODAL UPGRADE & PEMBAYARAN LANGGANAN MIDTRANS SANDBOX (UC-007 & UC-008) */}
            {showUpgradeModal && (
                <div className="fixed inset-0 z-50 bg-black/85 backdrop-blur-sm flex items-center justify-center p-4">
                    <div className="bg-[#101520] border-2 border-amber-400 w-full max-w-3xl p-6 max-h-[90vh] overflow-y-auto space-y-5">
                        <div className="flex items-center justify-between border-b border-white/15 pb-3">
                            <div>
                                <span className="text-[10px] font-fifa uppercase tracking-widest text-cyan-300">
                                    {lang === "id" ? "PEMBAYARAN LANGGANAN" : "SUBSCRIPTION PAYMENT"}
                                </span>
                                <h3 className="font-fifa font-bold text-2xl text-white uppercase">
                                    {lang === "id" ? "UPGRADE PAKET LANGGANAN" : "UPGRADE SUBSCRIPTION PLAN"}
                                </h3>
                            </div>
                            <button
                                type="button"
                                onClick={() => setShowUpgradeModal(false)}
                                className="text-slate-400 hover:text-white font-bold text-2xl px-2"
                            >
                                ×
                            </button>
                        </div>

                        {!activeTx ? (
                            <>
                                {/* PILIHAN PAKET PREMIUM VS TIM */}
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                                    {(plans.length > 0
                                        ? plans.filter((p) => p.tier !== "Free")
                                        : [
                                            {
                                                tier: "Premium",
                                                name: "Premium (Individu)",
                                                price_idr: 49000,
                                                price_usd: 3.99,
                                                target_audience: "Pemain individu perorangan",
                                                features: [
                                                    "Unlimited Match Story & Football Diary",
                                                    "Season Review Individu & Ekspor PDF A4",
                                                ],
                                            },
                                            {
                                                tier: "Tim",
                                                name: "Tim (Klub & Media Massa)",
                                                price_idr: 199000,
                                                price_usd: 14.99,
                                                target_audience: "Admin medsos klub & media massa",
                                                features: [
                                                    "Semua fitur akses penuh Premium",
                                                    "Eksklusif Studio Klub & Club Story",
                                                ],
                                            },
                                        ]
                                    ).map((plan) => (
                                        <div
                                            key={plan.tier}
                                            onClick={() => setSelectedTier(plan.tier as "Premium" | "Tim")}
                                            className={`p-4 border-2 cursor-pointer transition ${selectedTier === plan.tier
                                                    ? plan.tier === "Tim"
                                                        ? "border-cyan-400 bg-cyan-500/15"
                                                        : "border-amber-400 bg-amber-500/15"
                                                    : "border-white/15 bg-black/40 hover:border-white/40"
                                                }`}
                                        >
                                            <div className="flex justify-between items-start mb-2">
                                                <div>
                                                    <h4 className="font-fifa text-xl text-white uppercase">{plan.name}</h4>
                                                    <p className="text-[11px] text-slate-300">{plan.target_audience}</p>
                                                </div>
                                                <div className="text-right">
                                                    <div className="font-fifa text-xl font-bold text-amber-300">
                                                        {lang === "id"
                                                            ? `Rp ${plan.price_idr.toLocaleString("id-ID")}`
                                                            : `$${plan.price_usd.toFixed(2)}`}
                                                    </div>
                                                    <span className="text-[10px] text-slate-400">
                                                        {lang === "id" ? "/ bulan" : "/ month"}
                                                    </span>
                                                </div>
                                            </div>
                                            <ul className="space-y-1 text-slate-200 mt-2">
                                                {plan.features.map((f, idx) => (
                                                    <li key={idx}>✓ {f}</li>
                                                ))}
                                            </ul>
                                        </div>
                                    ))}
                                </div>

                                {/* PILIH METODE PEMBAYARAN MIDTRANS (UC-008) */}
                                <div className="bg-black/45 border border-white/15 p-4 space-y-3 text-xs">
                                    <label className="block text-slate-300 font-semibold uppercase">
                                        {lang === "id"
                                            ? "Pilih Metode Pembayaran"
                                            : "Select Payment Method"}
                                    </label>
                                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                                        {[
                                            { id: "qris", label: "QRIS" },
                                            { id: "virtual_account", label: "Virtual Account" },
                                            { id: "gopay", label: "GoPay" },
                                            { id: "credit_card", label: "Visa / Mastercard" },
                                        ].map((m) => (
                                            <button
                                                key={m.id}
                                                type="button"
                                                onClick={() =>
                                                    setPaymentMethod(
                                                        m.id as "qris" | "virtual_account" | "gopay" | "credit_card"
                                                    )
                                                }
                                                className={`py-2 px-3 font-fifa font-bold uppercase border ${paymentMethod === m.id
                                                        ? "bg-amber-400 text-slate-950 border-amber-300"
                                                        : "bg-black/50 text-white border-white/20 hover:bg-white/10"
                                                    }`}
                                            >
                                                {m.label}
                                            </button>
                                        ))}
                                    </div>

                                    {paymentMethod === "virtual_account" && (
                                        <div className="flex items-center gap-2 pt-1">
                                            <span className="text-slate-300">Bank VA:</span>
                                            {(["bca", "bni", "bri"] as const).map((b) => (
                                                <button
                                                    key={b}
                                                    type="button"
                                                    onClick={() => setSelectedBank(b)}
                                                    className={`px-3 py-1 font-fifa uppercase border ${selectedBank === b
                                                            ? "bg-cyan-400 text-slate-950 border-cyan-300 font-bold"
                                                            : "bg-black/50 text-slate-300 border-white/20"
                                                        }`}
                                                >
                                                    {b.toUpperCase()}
                                                </button>
                                            ))}
                                        </div>
                                    )}
                                </div>

                                <div className="flex justify-end gap-2">
                                    <button
                                        type="button"
                                        onClick={() => setShowUpgradeModal(false)}
                                        className="px-4 py-2 bg-white/10 text-white font-fifa text-xs uppercase"
                                    >
                                        {lang === "id" ? "Batal" : "Cancel"}
                                    </button>
                                    <button
                                        type="button"
                                        disabled={processingPayment}
                                        onClick={handleCheckoutMidtrans}
                                        className="px-6 py-2 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-xs uppercase disabled:opacity-60"
                                    >
                                        {processingPayment
                                            ? lang === "id"
                                                ? "MEMPROSES PEMBAYARAN..."
                                                : "PROCESSING PAYMENT..."
                                            : lang === "id"
                                                ? `KONFIRMASI & BAYAR PAKET ${selectedTier.toUpperCase()}`
                                                : `CONFIRM & PAY ${selectedTier.toUpperCase()}`}
                                    </button>
                                </div>
                            </>
                        ) : (
                            /* INSTRUKSI PEMBAYARAN QRIS / VA & SIMULASI WEBHOOK MIDTRANS SANDBOX */
                            <div className="space-y-4 text-xs">
                                <div className="bg-black/55 border border-cyan-400/50 p-4 space-y-3">
                                    <div className="flex justify-between items-center border-b border-white/10 pb-2">
                                        <span className="text-slate-300">Order ID: <strong className="text-white">{activeTx.order_id}</strong></span>
                                        <span
                                            className={`px-2 py-0.5 font-fifa font-bold uppercase ${activeTx.status === "SETTLEMENT"
                                                    ? "bg-emerald-500 text-slate-950"
                                                    : "bg-amber-400 text-slate-950"
                                                }`}
                                        >
                                            STATUS: {activeTx.status}
                                        </span>
                                    </div>

                                    {activeTx.snap_redirect_url ? (
                                        <div className="bg-black/70 border border-cyan-400/60 p-3 space-y-2">
                                            <div className="flex flex-wrap items-center justify-between gap-2">
                                                <span className="text-cyan-300 uppercase text-[11px] font-bold">
                                                    {activeTx.payment_method === "credit_card"
                                                        ? "Pembayaran Kartu Visa / Mastercard (Langsung di Web)"
                                                        : activeTx.payment_method === "virtual_account"
                                                            ? `Pembayaran Virtual Account ${selectedBank.toUpperCase()} (Langsung di Web)`
                                                            : activeTx.payment_method === "gopay"
                                                                ? "Pembayaran GoPay (Langsung di Web)"
                                                                : "Pembayaran QRIS (Langsung di Web)"}
                                                </span>
                                                {activeTx.payment_method === "credit_card" && (
                                                    <span className="text-[11px] text-slate-300">
                                                        Kartu Tes: <code className="text-amber-300">4811111111111114</code> | <code className="text-amber-300">12/30</code> | CVV <code className="text-amber-300">123</code> | OTP <code className="text-amber-300">112233</code>
                                                    </span>
                                                )}
                                            </div>
                                            <iframe
                                                src={activeTx.snap_redirect_url}
                                                title="Pembayaran Midtrans Terintegrasi"
                                                className="w-full h-[500px] bg-white border border-white/20"
                                            />
                                        </div>
                                    ) : (
                                        <>
                                            {activeTx.qr_code_url && (
                                                <div className="flex flex-col items-center gap-2 py-2">
                                                    <img
                                                        src={activeTx.qr_code_url}
                                                        alt="QR Pembayaran"
                                                        className="w-44 h-44 bg-white p-2 border-2 border-amber-400"
                                                    />
                                                </div>
                                            )}

                                            {activeTx.va_number && (
                                                <div className="bg-black/70 border border-amber-400/50 p-3 text-center space-y-2">
                                                    <span className="block text-slate-400 uppercase text-[10px]">
                                                        Nomor Virtual Account / Kode Pembayaran
                                                    </span>
                                                    <span className="block font-fifa text-2xl tracking-widest text-amber-300 font-bold">
                                                        {activeTx.va_number}
                                                    </span>
                                                    <button
                                                        type="button"
                                                        onClick={() => {
                                                            if (navigator.clipboard && activeTx.va_number) {
                                                                navigator.clipboard.writeText(activeTx.va_number);
                                                                onNotify("Nomor VA berhasil disalin!", "success");
                                                            }
                                                        }}
                                                        className="px-3 py-1 bg-white/15 hover:bg-amber-400 hover:text-slate-950 text-white font-fifa text-[11px] uppercase"
                                                    >
                                                        SALIN NOMOR VA
                                                    </button>
                                                </div>
                                            )}
                                        </>
                                    )}

                                    <p className="text-slate-200 leading-relaxed">{activeTx.payment_instruction}</p>
                                </div>

                                {activeTx.status === "PENDING" ? (
                                    <div className="flex flex-wrap justify-between items-center gap-3 pt-2">
                                        <span className="text-[11px] text-amber-300 animate-pulse">
                                            {lang === "id"
                                                ? "● Menunggu konfirmasi pembayaran..."
                                                : "● Waiting for payment confirmation..."}
                                        </span>
                                        <div className="flex gap-2">
                                            <button
                                                type="button"
                                                onClick={handleCheckManualStatus}
                                                className="px-4 py-2 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-xs uppercase"
                                            >
                                                {lang === "id" ? "Cek Status Pembayaran" : "Check Payment Status"}
                                            </button>
                                            <button
                                                type="button"
                                                onClick={() => setShowUpgradeModal(false)}
                                                className="px-4 py-2 bg-white/10 hover:bg-white/20 text-white font-fifa text-xs uppercase"
                                            >
                                                {lang === "id" ? "Tutup" : "Close"}
                                            </button>
                                        </div>
                                    </div>
                                ) : (
                                    <div className="flex justify-end">
                                        <button
                                            type="button"
                                            onClick={() => setShowUpgradeModal(false)}
                                            className="px-6 py-2 bg-amber-400 text-slate-950 font-fifa font-bold text-xs uppercase"
                                        >
                                            {lang === "id" ? "SELESAI" : "DONE"}
                                        </button>
                                    </div>
                                )}
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}