"use client";

import React, { useEffect, useState } from "react";
import { apiFetch, LoginResponse, setToken } from "@/lib/api";
import { FOOTBALL_POSITIONS, getRolesForPosition } from "@/lib/footballOptions";

interface AuthScreenProps {
    lang: "id" | "en";
    onToggleLang: (lang: "id" | "en") => void;
    onLoginSuccess: () => Promise<void>;
}

export default function AuthScreen({
    lang,
    onToggleLang,
    onLoginSuccess,
}: AuthScreenProps) {
    const [mode, setMode] = useState<"login" | "register" | "verify" | "forgot" | "reset">("login");
    const [loading, setLoading] = useState(false);
    const [errorMsg, setErrorMsg] = useState<string | null>(null);
    const [successMsg, setSuccessMsg] = useState<string | null>(null);

    const [loginEmail, setLoginEmail] = useState("");
    const [loginPassword, setLoginPassword] = useState("");
    const [needsVerifyPrompt, setNeedsVerifyPrompt] = useState(false);

    const [fullName, setFullName] = useState("");
    const [regEmail, setRegEmail] = useState("");
    const [regPassword, setRegPassword] = useState("");
    const [position, setPosition] = useState<string>("ST - Striker");
    const [selectedRoleOption, setSelectedRoleOption] = useState<string>(getRolesForPosition("ST - Striker")[0]);
    const [playstyle, setPlaystyle] = useState<string>(getRolesForPosition("ST - Striker")[0]);
    const [country, setCountry] = useState("Indonesia");

    // --- STATE VERIFIKASI EMAIL OTP (SOP AUTH) ---
    const [verifyEmail, setVerifyEmail] = useState("");
    const [verifyOtp, setVerifyOtp] = useState("");
    const [resendingOtp, setResendingOtp] = useState(false);
    const [resendCooldown, setResendCooldown] = useState(0);

    // --- STATE RESET PASSWORD (UC-004) ---
    const [forgotEmail, setForgotEmail] = useState("");
    const [forgotCooldown, setForgotCooldown] = useState(0);
    const [resetToken, setResetToken] = useState("");
    const [newPassword, setNewPassword] = useState("");
    const [devResetHint, setDevResetHint] = useState<string | null>(null);

    useEffect(() => {
        if (resendCooldown <= 0 && forgotCooldown <= 0) return;
        const timer = setInterval(() => {
            setResendCooldown((prev) => (prev > 0 ? prev - 1 : 0));
            setForgotCooldown((prev) => (prev > 0 ? prev - 1 : 0));
        }, 1000);
        return () => clearInterval(timer);
    }, [resendCooldown, forgotCooldown]);

    async function handleLogin(e: React.FormEvent) {
        e.preventDefault();
        setErrorMsg(null);
        setSuccessMsg(null);
        setNeedsVerifyPrompt(false);
        setLoading(true);
        try {
            const res = await apiFetch<LoginResponse>("/api/auth/login", {
                method: "POST",
                body: JSON.stringify({ email: loginEmail.trim(), password: loginPassword }),
            });
            setToken(res.access_token);
            await onLoginSuccess();
        } catch (err) {
            const msg = err instanceof Error ? err.message : "Email atau password salah.";
            setErrorMsg(msg);
            if (msg.toLowerCase().includes("belum diverifikasi")) {
                setNeedsVerifyPrompt(true);
            }
        } finally {
            setLoading(false);
        }
    }

    async function handleRegister(e: React.FormEvent) {
        e.preventDefault();
        setErrorMsg(null);
        setSuccessMsg(null);
        setNeedsVerifyPrompt(false);
        const cleanEmail = regEmail.trim().toLowerCase();
        if (!cleanEmail.includes("@") || !cleanEmail.split("@")[1]?.includes(".")) {
            setErrorMsg(
                lang === "id"
                    ? "Format alamat email tidak valid."
                    : "Invalid email address format."
            );
            return;
        }
        if (regPassword.length < 8) {
            setErrorMsg(lang === "id" ? "Password minimal 8 karakter" : "Password must be at least 8 characters");
            return;
        }
        setLoading(true);
        try {
            await apiFetch("/api/auth/register", {
                method: "POST",
                body: JSON.stringify({
                    full_name: fullName,
                    email: cleanEmail,
                    password: regPassword,
                    position,
                    playstyle,
                    country,
                }),
            });
            setVerifyEmail(cleanEmail);
            setVerifyOtp("");
            setRegPassword("");
            setLoginPassword("");
            setResendCooldown(60);
            setSuccessMsg(
                lang === "id"
                    ? `Pendaftaran diterima! Kode OTP 5 angka telah dikirim ke ${cleanEmail}. Periksa kotak masuk (atau folder Spam) untuk mengaktifkan akun Anda.`
                    : `Registration received! A 5-digit OTP code has been sent to ${cleanEmail}. Check your inbox (or Spam folder) to activate your account.`
            );
            setMode("verify");
        } catch (err) {
            const msg = err instanceof Error ? err.message : "Gagal mendaftar.";
            setErrorMsg(msg);
            if (msg.toLowerCase().includes("belum diverifikasi")) {
                setVerifyEmail(cleanEmail);
                setNeedsVerifyPrompt(true);
            }
        } finally {
            setLoading(false);
        }
    }

    async function handleVerifyEmail(e: React.FormEvent) {
        e.preventDefault();
        setErrorMsg(null);
        setSuccessMsg(null);
        setLoading(true);
        try {
            const res = await apiFetch<{ message: string }>("/api/auth/verify-email", {
                method: "POST",
                body: JSON.stringify({
                    email: verifyEmail.trim().toLowerCase(),
                    otp: verifyOtp.trim(),
                }),
            });
            setSuccessMsg(
                lang === "id"
                    ? res.message
                    : "Email verified successfully! Your account is now active, please sign in."
            );
            setLoginEmail(verifyEmail.trim().toLowerCase());
            setLoginPassword("");
            setRegPassword("");
            setVerifyOtp("");
            setNeedsVerifyPrompt(false);
            setMode("login");
        } catch (err) {
            setErrorMsg(err instanceof Error ? err.message : "Kode OTP tidak valid.");
        } finally {
            setLoading(false);
        }
    }

    async function handleResendVerificationOtp() {
        if (!verifyEmail.trim()) {
            setErrorMsg(lang === "id" ? "Masukkan alamat email Anda terlebih dahulu." : "Please enter your email address first.");
            return;
        }
        setErrorMsg(null);
        setSuccessMsg(null);
        setResendingOtp(true);
        try {
            const res = await apiFetch<{ message: string }>("/api/auth/resend-verification-otp", {
                method: "POST",
                body: JSON.stringify({ email: verifyEmail.trim().toLowerCase() }),
            });
            setResendCooldown(60);
            setSuccessMsg(
                lang === "id"
                    ? res.message
                    : "A new verification OTP code has been sent to your email inbox."
            );
        } catch (err) {
            const msg = err instanceof Error ? err.message : "Gagal mengirim ulang kode OTP.";
            setErrorMsg(msg);
            const match = msg.match(/(\d+)\s*detik/i);
            if (match) setResendCooldown(parseInt(match[1], 10));
        } finally {
            setResendingOtp(false);
        }
    }

    async function handleForgotPassword(e: React.FormEvent) {
        e.preventDefault();
        setErrorMsg(null);
        setSuccessMsg(null);
        setDevResetHint(null);
        setLoading(true);
        try {
            const res = await apiFetch<{ message: string; smtp_sent: boolean; dev_reset_token?: string }>(
                "/api/auth/forgot-password",
                {
                    method: "POST",
                    body: JSON.stringify({ email: forgotEmail }),
                }
            );
            setForgotCooldown(60);
            setSuccessMsg(res.message);
            if (res.dev_reset_token) {
                setResetToken(res.dev_reset_token);
                setDevResetHint(res.dev_reset_token);
            }
            setMode("reset");
        } catch (err) {
            const msg = err instanceof Error ? err.message : "Gagal mengirim permintaan reset.";
            setErrorMsg(msg);
            const match = msg.match(/(\d+)\s*detik/i);
            if (match) setForgotCooldown(parseInt(match[1], 10));
        } finally {
            setLoading(false);
        }
    }

    async function handleResetPasswordConfirm(e: React.FormEvent) {
        e.preventDefault();
        setErrorMsg(null);
        setSuccessMsg(null);
        if (newPassword.length < 8) {
            setErrorMsg("Password minimal 8 karakter");
            return;
        }
        setLoading(true);
        try {
            const res = await apiFetch<{ message: string }>("/api/auth/reset-password", {
                method: "POST",
                body: JSON.stringify({
                    token: resetToken,
                    new_password: newPassword,
                }),
            });
            setSuccessMsg(res.message);
            setResetToken("");
            setNewPassword("");
            setDevResetHint(null);
            setMode("login");
        } catch (err) {
            setErrorMsg(err instanceof Error ? err.message : "Link reset sudah tidak berlaku");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="min-h-screen flex items-center justify-center p-4">
            <div className="w-full max-w-md fifa-glass-tile border-t-4 border-t-[#f2d024] p-7 shadow-2xl">
                <div className="flex items-center justify-between mb-5">
                    <div>
                        <p className="text-xs font-bold tracking-[0.2em] uppercase text-amber-300">
                            KICKDIARY 26
                        </p>
                        <h1 className="font-fifa text-3xl text-white uppercase tracking-wider fifa-text-shadow-heading">
                            {lang === "id" ? "Akses Karir Pemain" : "Career Hub Access"}
                        </h1>
                    </div>
                    <div className="flex border border-white/15 text-xs font-fifa font-bold">
                        <button
                            type="button"
                            onClick={() => onToggleLang("id")}
                            className={`px-2 py-1 ${lang === "id"
                                    ? "bg-amber-400 text-slate-950"
                                    : "text-slate-300 hover:text-white"
                                }`}
                        >
                            ID
                        </button>
                        <button
                            type="button"
                            onClick={() => onToggleLang("en")}
                            className={`px-2 py-1 ${lang === "en"
                                    ? "bg-amber-400 text-slate-950"
                                    : "text-slate-300 hover:text-white"
                                }`}
                        >
                            EN
                        </button>
                    </div>
                </div>

                <div className="flex border border-white/15 bg-black/40 p-1 mb-5">
                    <button
                        type="button"
                        onClick={() => {
                            setMode("login");
                            setLoginPassword("");
                            setErrorMsg(null);
                        }}
                        className={`flex-1 py-1.5 font-fifa text-base font-bold tracking-wider uppercase transition ${mode === "login"
                                ? "bg-amber-400 text-slate-950"
                                : "text-slate-300 hover:text-white"
                            }`}
                    >
                        {lang === "id" ? "MASUK" : "SIGN IN"}
                    </button>
                    <button
                        type="button"
                        onClick={() => {
                            setMode("register");
                            setErrorMsg(null);
                        }}
                        className={`flex-1 py-1.5 font-fifa text-base font-bold tracking-wider uppercase transition ${mode === "register"
                                ? "bg-amber-400 text-slate-950"
                                : "text-slate-300 hover:text-white"
                            }`}
                    >
                        {lang === "id" ? "DAFTAR" : "REGISTER"}
                    </button>
                </div>

                {errorMsg && (
                    <div className="mb-4 p-3 bg-rose-500/20 border border-rose-400/50 text-rose-200 text-xs space-y-2">
                        <div>{errorMsg}</div>
                        {needsVerifyPrompt && (
                            <button
                                type="button"
                                onClick={() => {
                                    setVerifyEmail((mode === "login" ? loginEmail : regEmail).trim().toLowerCase());
                                    setErrorMsg(null);
                                    setSuccessMsg(null);
                                    setNeedsVerifyPrompt(false);
                                    setMode("verify");
                                }}
                                className="inline-block px-2.5 py-1 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold tracking-wider uppercase text-[11px]"
                            >
                                {lang === "id" ? "Masukkan Kode OTP Verifikasi →" : "Enter Verification OTP Code →"}
                            </button>
                        )}
                    </div>
                )}
                {successMsg && (
                    <div className="mb-4 p-3 bg-emerald-500/20 border border-emerald-400/50 text-emerald-200 text-xs">
                        {successMsg}
                    </div>
                )}

                {mode === "login" ? (
                    <form key="login-form" onSubmit={handleLogin} autoComplete="off" className="space-y-4">
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                Email
                            </label>
                            <input
                                type="email"
                                name="login_email"
                                autoComplete="off"
                                required
                                value={loginEmail}
                                onChange={(e) => setLoginEmail(e.target.value)}
                                placeholder="nama@email.com"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400 focus:ring-1 focus:ring-amber-400"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                Password
                            </label>
                            <input
                                type="password"
                                name="login_password"
                                autoComplete="new-password"
                                required
                                value={loginPassword}
                                onChange={(e) => setLoginPassword(e.target.value)}
                                placeholder="••••••••"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400 focus:ring-1 focus:ring-amber-400"
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={loading}
                            className="fifa-btn-action w-full py-2.5 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-lg tracking-wider uppercase disabled:opacity-60"
                        >
                            {loading
                                ? lang === "id"
                                    ? "MEMPROSES..."
                                    : "SIGNING IN..."
                                : lang === "id"
                                    ? "MASUK KE KARIR"
                                    : "ENTER CAREER HUB"}
                        </button>
                        <div className="text-right">
                            <button
                                type="button"
                                onClick={() => {
                                    setMode("forgot");
                                    setErrorMsg(null);
                                    setSuccessMsg(null);
                                }}
                                className="text-xs text-cyan-300 hover:underline font-semibold"
                            >
                                {lang === "id" ? "Lupa Password? Reset via Email →" : "Forgot Password? Reset via Email →"}
                            </button>
                        </div>
                    </form>
                ) : mode === "verify" ? (
                    <form onSubmit={handleVerifyEmail} className="space-y-4">
                        <p className="text-xs text-slate-300">
                            {lang === "id"
                                ? "Masukkan kode OTP 5 angka yang telah dikirim ke alamat email Anda untuk mengaktifkan akun."
                                : "Enter the 5-digit OTP code sent to your email address to activate your account."}
                        </p>
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                Email
                            </label>
                            <input
                                type="email"
                                required
                                value={verifyEmail}
                                onChange={(e) => setVerifyEmail(e.target.value)}
                                placeholder="nama@email.com"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                {lang === "id" ? "Kode OTP Verifikasi (5 Angka)" : "Verification OTP Code (5 Digits)"}
                            </label>
                            <input
                                type="text"
                                inputMode="numeric"
                                maxLength={5}
                                required
                                value={verifyOtp}
                                onChange={(e) => setVerifyOtp(e.target.value.replace(/\D/g, "").slice(0, 5))}
                                placeholder="Contoh: 48291"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-center font-fifa text-xl tracking-[0.35em] focus:border-amber-400"
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={loading || verifyOtp.length < 5}
                            className="fifa-btn-action w-full py-2.5 bg-emerald-400 hover:bg-white text-slate-950 font-fifa font-bold text-base tracking-wider uppercase disabled:opacity-60"
                        >
                            {loading
                                ? lang === "id"
                                    ? "MEMVERIFIKASI..."
                                    : "VERIFYING..."
                                : lang === "id"
                                    ? "VERIFIKASI & AKTIFKAN AKUN"
                                    : "VERIFY & ACTIVATE ACCOUNT"}
                        </button>
                        <div className="flex justify-between text-xs">
                            <button
                                type="button"
                                disabled={resendingOtp || resendCooldown > 0}
                                onClick={handleResendVerificationOtp}
                                className="text-cyan-300 hover:underline disabled:opacity-50 disabled:no-underline"
                            >
                                {resendingOtp
                                    ? lang === "id"
                                        ? "Mengirim..."
                                        : "Sending..."
                                    : resendCooldown > 0
                                        ? lang === "id"
                                            ? `Kirim ulang OTP (${resendCooldown}d)`
                                            : `Resend OTP (${resendCooldown}s)`
                                        : lang === "id"
                                            ? "Kirim ulang kode OTP"
                                            : "Resend OTP code"}
                            </button>
                            <button
                                type="button"
                                onClick={() => {
                                    setErrorMsg(null);
                                    setMode("login");
                                }}
                                className="text-slate-300 hover:text-white"
                            >
                                {lang === "id" ? "Kembali ke Login" : "Back to Login"}
                            </button>
                        </div>
                    </form>
                ) : mode === "forgot" ? (
                    <form onSubmit={handleForgotPassword} className="space-y-4">
                        <p className="text-xs text-slate-300">
                            {lang === "id"
                                ? "Masukkan alamat email terdaftar Anda untuk menerima kode OTP reset password."
                                : "Enter your registered email address to receive a password reset OTP code."}
                        </p>
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                {lang === "id" ? "Email Terdaftar" : "Registered Email"}
                            </label>
                            <input
                                type="email"
                                required
                                value={forgotEmail}
                                onChange={(e) => setForgotEmail(e.target.value)}
                                placeholder="nama@email.com"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400"
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={loading || forgotCooldown > 0}
                            className="fifa-btn-action w-full py-2.5 bg-cyan-400 hover:bg-white text-slate-950 font-fifa font-bold text-base tracking-wider uppercase disabled:opacity-60"
                        >
                            {loading
                                ? "MENGIRIM..."
                                : forgotCooldown > 0
                                    ? lang === "id"
                                        ? `TUNGGU ${forgotCooldown} DETIK`
                                        : `WAIT ${forgotCooldown} SECONDS`
                                    : lang === "id"
                                        ? "KIRIM KODE OTP RESET"
                                        : "SEND RESET OTP CODE"}
                        </button>
                        <button
                            type="button"
                            onClick={() => setMode("login")}
                            className="w-full text-xs text-slate-300 hover:text-white"
                        >
                            ← {lang === "id" ? "Kembali ke Login" : "Back to Login"}
                        </button>
                    </form>
                ) : mode === "reset" ? (
                    <form onSubmit={handleResetPasswordConfirm} className="space-y-4">
                        {devResetHint && (
                            <div className="p-2.5 bg-amber-500/15 border border-amber-400/40 text-amber-200 text-[11px]">
                                {lang === "id"
                                    ? "Kode OTP telah terisi otomatis."
                                    : "OTP code has been filled automatically."}
                            </div>
                        )}
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                {lang === "id" ? "Kode OTP Reset (5 Angka)" : "Reset OTP Code (5 Digits)"}
                            </label>
                            <input
                                type="text"
                                inputMode="numeric"
                                maxLength={5}
                                required
                                value={resetToken}
                                onChange={(e) => setResetToken(e.target.value.replace(/\D/g, "").slice(0, 5))}
                                placeholder="Contoh: 48291"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-center font-fifa text-xl tracking-[0.35em] focus:border-amber-400"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                Password Baru (Minimal 8 Karakter)
                            </label>
                            <input
                                type="password"
                                required
                                minLength={8}
                                value={newPassword}
                                onChange={(e) => setNewPassword(e.target.value)}
                                placeholder="••••••••"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400"
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={loading}
                            className="fifa-btn-action w-full py-2.5 bg-emerald-400 hover:bg-white text-slate-950 font-fifa font-bold text-base tracking-wider uppercase disabled:opacity-60"
                        >
                            {loading ? "MENYIMPAN..." : lang === "id" ? "SIMPAN PASSWORD BARU" : "SAVE NEW PASSWORD"}
                        </button>
                        <div className="flex justify-between text-xs">
                            <button
                                type="button"
                                onClick={() => setMode("forgot")}
                                className="text-cyan-300 hover:underline"
                            >
                                {lang === "id" ? "Kirim ulang email" : "Resend email"}
                            </button>
                            <button
                                type="button"
                                onClick={() => setMode("login")}
                                className="text-slate-300 hover:text-white"
                            >
                                {lang === "id" ? "Kembali ke Login" : "Back to Login"}
                            </button>
                        </div>
                    </form>
                ) : (
                    <form key="register-form" onSubmit={handleRegister} autoComplete="off" className="space-y-3">
                        <div className="p-2.5 bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-[11px]">
                            {lang === "id"
                                ? "Gunakan alamat email aktif Anda (misal @gmail.com, @kuliah.unmul.ac.id, dll.). Kode OTP 5 angka akan dikirim ke kotak masuk untuk aktivasi akun."
                                : "Use your active email address (e.g., @gmail.com, campus, or work email). A 5-digit OTP code will be sent to your inbox to activate your account."}
                        </div>
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                {lang === "id" ? "Nama Lengkap" : "Full Name"}
                            </label>
                            <input
                                type="text"
                                required
                                value={fullName}
                                onChange={(e) => setFullName(e.target.value)}
                                placeholder="Dimas Raharjo"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400 focus:ring-1 focus:ring-amber-400"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                Email
                            </label>
                            <input
                                type="email"
                                required
                                value={regEmail}
                                onChange={(e) => setRegEmail(e.target.value)}
                                placeholder="nama@email.com"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400 focus:ring-1 focus:ring-amber-400"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                Password ({lang === "id" ? "Minimal 8 Karakter" : "Min 8 Characters"})
                            </label>
                            <input
                                type="password"
                                name="register_password"
                                autoComplete="new-password"
                                required
                                minLength={8}
                                value={regPassword}
                                onChange={(e) => setRegPassword(e.target.value)}
                                placeholder="••••••••"
                                className="w-full bg-black/60 border border-white/20 text-white px-3 py-2 text-sm focus:border-amber-400 focus:ring-1 focus:ring-amber-400"
                            />
                        </div>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                            <div>
                                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                    {lang === "id" ? "Posisi Bermain" : "Position"}
                                </label>
                                <select
                                    value={position}
                                    onChange={(e) => {
                                        const nextPos = e.target.value;
                                        setPosition(nextPos);
                                        const defaultRole = getRolesForPosition(nextPos)[0];
                                        setSelectedRoleOption(defaultRole);
                                        setPlaystyle(defaultRole);
                                    }}
                                    className="w-full bg-black/60 border border-white/20 text-white px-2.5 py-2 text-xs focus:border-amber-400"
                                >
                                    {FOOTBALL_POSITIONS.map((pos) => (
                                        <option key={pos} value={pos}>
                                            {pos}
                                        </option>
                                    ))}
                                </select>
                            </div>
                            <div>
                                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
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
                                    className="w-full bg-black/60 border border-white/20 text-white px-2.5 py-2 text-xs focus:border-amber-400"
                                >
                                    {getRolesForPosition(position).map((role) => (
                                        <option key={role} value={role}>
                                            {role}
                                        </option>
                                    ))}
                                    <option value="__custom__">
                                        {lang === "id" ? "Lainnya (Ketik Kustom)" : "Other (Custom Role)"}
                                    </option>
                                </select>
                            </div>
                        </div>
                        {selectedRoleOption === "__custom__" && (
                            <div>
                                <label className="block text-xs font-semibold uppercase tracking-wider text-amber-300 mb-1">
                                    {lang === "id" ? "Ketik Tipe Bermain Kustom" : "Enter Custom Player Role"}
                                </label>
                                <input
                                    type="text"
                                    required
                                    minLength={2}
                                    value={playstyle}
                                    onChange={(e) => setPlaystyle(e.target.value)}
                                    placeholder="Contoh: Raumdeuter, Regista, Mezzala, Trequartista"
                                    className="w-full bg-black/60 border border-amber-400/50 text-white px-2.5 py-2 text-xs focus:border-amber-400"
                                />
                            </div>
                        )}
                        <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                                {lang === "id" ? "Negara" : "Country"}
                            </label>
                            <input
                                type="text"
                                value={country}
                                onChange={(e) => setCountry(e.target.value)}
                                className="w-full bg-black/60 border border-white/20 text-white px-2.5 py-2 text-xs focus:border-amber-400"
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={loading}
                            className="fifa-btn-action w-full py-2.5 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold text-lg tracking-wider uppercase disabled:opacity-60 mt-2"
                        >
                            {loading
                                ? lang === "id"
                                    ? "MENDAFTAR..."
                                    : "CREATING..."
                                : lang === "id"
                                    ? "BUAT AKUN BARU"
                                    : "CREATE ACCOUNT"}
                        </button>
                    </form>
                )}
            </div>
        </div>
    );
}