"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  apiFetch,
  clearToken,
  CustomMetric,
  getToken,
  MatchItem,
  StoryItem,
  UserProfile,
} from "@/lib/api";
import TopBar from "@/components/TopBar";
import FloatingNav, { TabKey } from "@/components/FloatingNav";
import AuthScreen from "@/components/AuthScreen";
import HomeMosaic from "@/components/HomeMosaic";
import PlayView from "@/components/PlayView";
import StoryVaultView from "@/components/StoryVaultView";
import ProfileView from "@/components/ProfileView";
import AdminView from "@/components/AdminView";

interface ToastState {
  message: string;
  type: "success" | "error" | "info";
}

export default function KickDiaryPage() {
  const [booting, setBooting] = useState(true);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("home");
  const [playSubMode, setPlaySubMode] = useState<"amatir" | "pro">("amatir");
  const [lang, setLang] = useState<"id" | "en">("id");

  useEffect(() => {
    if (typeof window !== "undefined") {
      localStorage.setItem("kd_lang", lang);
    }
  }, [lang]);

  const [matches, setMatches] = useState<MatchItem[]>([]);
  const [metrics, setMetrics] = useState<CustomMetric[]>([]);
  const [stories, setStories] = useState<StoryItem[]>([]);

  const [toast, setToast] = useState<ToastState | null>(null);
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);
  const [showHelpModal, setShowHelpModal] = useState(false);
  const [pendingSharedStoryId, setPendingSharedStoryId] = useState<number | null>(null);
  const [sharedStoryModal, setSharedStoryModal] = useState<StoryItem | null>(null);

  const notify = useCallback(
    (message: string, type: "success" | "error" | "info" = "info") => {
      setToast({ message, type });
      setTimeout(() => {
        setToast((prev) => (prev?.message === message ? null : prev));
      }, 3800);
    },
    []
  );

  const loadUserData = useCallback(async () => {
    const [mList, metList, sList] = await Promise.all([
      apiFetch<MatchItem[]>("/api/matches"),
      apiFetch<CustomMetric[]>("/api/metrics"),
      apiFetch<StoryItem[]>("/api/stories"),
    ]);
    setMatches(mList);
    setMetrics(metList);
    setStories(sList);
  }, []);

  const checkSession = useCallback(async () => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setBooting(false);
      return;
    }
    try {
      const profile = await apiFetch<UserProfile>("/api/auth/profile");
      setUser(profile);
      if (profile.role === "Admin") {
        setActiveTab("admin");
      } else {
        setActiveTab("home");
        await loadUserData();
      }
    } catch {
      clearToken();
      setUser(null);
    } finally {
      setBooting(false);
    }
  }, [loadUserData]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const params = new URLSearchParams(window.location.search);
      const sharedId = params.get("shared_story");
      if (sharedId && !Number.isNaN(Number(sharedId))) {
        setPendingSharedStoryId(Number(sharedId));
      }
    }
    checkSession();
  }, [checkSession]);

  // UC-025 & NFR-015: Buka otomatis story dari link share setelah login & catat log akses
  useEffect(() => {
    if (!pendingSharedStoryId) return;
    if (!user) {
      if (!booting) {
        notify(
          lang === "id"
            ? "Silakan login terlebih dahulu untuk membaca story yang dibagikan."
            : "Please sign in to read the shared story.",
          "info"
        );
      }
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const story = await apiFetch<StoryItem>(
          `/api/stories/public/${pendingSharedStoryId}`,
          { headers: { Accept: "application/json" } }
        );
        if (!cancelled) {
          setSharedStoryModal(story);
          setPendingSharedStoryId(null);
          if (typeof window !== "undefined") {
            const url = new URL(window.location.href);
            url.searchParams.delete("shared_story");
            window.history.replaceState({}, "", url.pathname + url.search);
          }
        }
      } catch (err) {
        if (!cancelled) {
          setPendingSharedStoryId(null);
          notify(
            err instanceof Error
              ? err.message
              : lang === "id"
                ? "Story yang dibagikan tidak ditemukan."
                : "Shared story not found.",
            "error"
          );
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [pendingSharedStoryId, user, booting, lang, notify]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setShowHelpModal(false);
        setShowLogoutConfirm(false);
        setSharedStoryModal(null);
      }
    }
    function onSessionExpired() {
      clearToken();
      setUser(null);
      setMatches([]);
      setMetrics([]);
      setStories([]);
      setActiveTab("home");
      notify("Sesi login telah berakhir, silakan login kembali.", "error");
    }
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("kickdiary:session-expired", onSessionExpired);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("kickdiary:session-expired", onSessionExpired);
    };
  }, [notify]);

  async function handleLogoutConfirmed() {
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } catch {
      // Tetap bersihkan sesi lokal jika server gagal merespons
    } finally {
      clearToken();
      setShowLogoutConfirm(false);
      setUser(null);
      setMatches([]);
      setMetrics([]);
      setStories([]);
      notify(
        lang === "id" ? "Sesi berhasil diakhiri." : "Logged out successfully.",
        "info"
      );
    }
  }

  async function handleQuickGenerateStory(matchId: number) {
    try {
      await apiFetch<StoryItem>("/api/stories/generate", {
        method: "POST",
        body: JSON.stringify({
          match_id: matchId,
          narrative_style: "Dramatis",
          language: lang === "id" ? "Indonesia" : "English",
        }),
      });
      await loadUserData();
      setActiveTab("story-vault");
      notify("Match Story berhasil dibuat!", "success");
    } catch (err) {
      notify(
        err instanceof Error ? err.message : "Gagal membuat story.",
        "error"
      );
    }
  }

  function handleNavigate(tab: TabKey, subMode?: "amatir" | "pro") {
    if (subMode) setPlaySubMode(subMode);
    setActiveTab(tab);
  }

  const totalGoals = matches.reduce((acc, m) => acc + (m.goals || 0), 0);

  if (booting) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="fifa-glass-tile px-8 py-6 text-center">
          <div className="w-8 h-8 border-4 border-amber-400/30 border-t-amber-400 rounded-full animate-spin mx-auto mb-3" />
          <p className="font-fifa text-lg tracking-wider uppercase text-white">
            MEMUAT KICKDIARY 26...
          </p>
        </div>
      </div>
    );
  }

  return (
    <>
      {toast && (
        <div
          className={`fixed top-5 right-5 z-50 px-4 py-3 border text-xs font-semibold shadow-2xl max-w-sm ${toast.type === "success"
              ? "bg-emerald-900/95 border-emerald-400 text-emerald-100"
              : toast.type === "error"
                ? "bg-rose-900/95 border-rose-400 text-rose-100"
                : "bg-slate-900/95 border-amber-400 text-amber-100"
            }`}
        >
          {toast.message}
        </div>
      )}

      {!user ? (
        <AuthScreen
          lang={lang}
          onToggleLang={setLang}
          onLoginSuccess={checkSession}
        />
      ) : (
        <div className="min-h-screen flex flex-col justify-between">
          <TopBar
            user={user}
            totalMatches={matches.length}
            totalGoals={totalGoals}
            lang={lang}
            onToggleLang={setLang}
            onOpenHelp={() => setShowHelpModal(true)}
            onRequestLogout={() => setShowLogoutConfirm(true)}
          />

          <main className="w-full max-w-[1140px] mx-auto px-4 my-auto py-4 z-20 flex flex-col justify-center flex-grow">
            <FloatingNav
              activeTab={activeTab}
              onSelectTab={setActiveTab}
              isAdmin={user.role === "Admin"}
              lang={lang}
            />

            {/* BANNER NOTIFIKASI MASA AKTIF LANGGANAN BERAKHIR & REKOMENDASI PERPANJANGAN (ALA SPOTIFY) */}
            {user.role !== "Admin" && user.subscription_expired_notice && (
              <div className="mb-3 p-3.5 bg-amber-500/20 border-2 border-amber-400 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="text-amber-100">
                  <strong className="font-fifa uppercase tracking-wider text-amber-300 mr-2">
                    {lang === "id" ? "PENGINGAT LANGGANAN:" : "SUBSCRIPTION NOTICE:"}
                  </strong>
                  {user.subscription_expired_notice}
                </div>
                <button
                  type="button"
                  onClick={() => setActiveTab("profile")}
                  className="px-4 py-1.5 bg-amber-400 hover:bg-white text-slate-950 font-fifa font-bold uppercase"
                >
                  {user.recommended_tier
                    ? lang === "id"
                      ? `PERPANJANG ${user.recommended_tier.toUpperCase()} SEKARANG →`
                      : `RENEW ${user.recommended_tier.toUpperCase()} NOW →`
                    : lang === "id"
                      ? "PERPANJANG PAKET →"
                      : "RENEW PLAN →"}
                </button>
              </div>
            )}

            {user.role === "Admin" ? (
              <AdminView lang={lang} onNotify={notify} />
            ) : (
              <>
                {activeTab === "home" && (
                  <HomeMosaic
                    user={user}
                    matches={matches}
                    stories={stories}
                    lang={lang}
                    onNavigate={handleNavigate}
                    onGenerateQuickStory={handleQuickGenerateStory}
                  />
                )}
                {activeTab === "play" && (
                  <PlayView
                    subMode={playSubMode}
                    onChangeSubMode={setPlaySubMode}
                    userPosition={user.position || "ST - Striker"}
                    matches={matches}
                    metrics={metrics}
                    lang={lang}
                    onNotify={notify}
                    onRefreshData={loadUserData}
                    onStoryCreated={() => setActiveTab("story-vault")}
                  />
                )}
                {activeTab === "story-vault" && (
                  <StoryVaultView
                    stories={stories}
                    lang={lang}
                    onNotify={notify}
                    onRefreshStories={loadUserData}
                  />
                )}
                {activeTab === "profile" && (
                  <ProfileView
                    user={user}
                    matches={matches}
                    stories={stories}
                    lang={lang}
                    onNotify={notify}
                    onProfileUpdated={setUser}
                  />
                )}
              </>
            )}
          </main>

          <footer className="w-full py-2.5 px-6 md:px-10 flex justify-between items-center text-xs text-slate-300 z-30 bg-black/65 backdrop-blur-md border-t border-white/10">
            <div className="flex items-center gap-4 text-[11px] font-fifa tracking-wider uppercase">
              <span>ESC • {lang === "id" ? "TUTUP DIALOG" : "CLOSE MODAL"}</span>
              <span className="hidden sm:inline text-slate-400">
                {lang === "id"
                  ? "PILIH MENU DI ATAS UNTUK BERPINDAH HALAMAN"
                  : "SELECT TOP MENU TO SWITCH PAGES"}
              </span>
            </div>
            <div className="font-fifa tracking-widest uppercase text-[11px]">
              KICKDIARY <span className="text-amber-400">26</span>
            </div>
          </footer>
        </div>
      )}

      {sharedStoryModal && (
        <div className="fixed inset-0 z-50 bg-black/85 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#12161c] border-2 border-cyan-400 w-full max-w-2xl p-6 max-h-[85vh] flex flex-col">
            <div className="flex items-center justify-between border-b border-white/10 pb-3 mb-4">
              <div>
                <span className="text-xs font-fifa uppercase text-cyan-300">
                  {lang === "id" ? "SHARED STORY" : "SHARED STORY"} • {sharedStoryModal.story_type} • {sharedStoryModal.narrative_style}
                </span>
                <h3 className="font-fifa font-bold text-2xl uppercase text-white">
                  {sharedStoryModal.title}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setSharedStoryModal(null)}
                className="text-slate-400 hover:text-white font-bold text-2xl px-2"
              >
                ×
              </button>
            </div>
            <div className="text-sm text-slate-200 leading-relaxed whitespace-pre-line overflow-y-auto pr-2 mb-5">
              {sharedStoryModal.content}
            </div>
            <div className="flex justify-end pt-3 border-t border-white/10">
              <button
                type="button"
                onClick={() => setSharedStoryModal(null)}
                className="px-5 py-2 bg-cyan-400 hover:bg-white text-slate-950 font-fifa font-bold text-xs uppercase"
              >
                {lang === "id" ? "TUTUP" : "CLOSE"}
              </button>
            </div>
          </div>
        </div>
      )}

      {showLogoutConfirm && (
        <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
          <div className="fifa-glass-tile border-2 border-amber-400 max-w-sm w-full p-5 space-y-4">
            <h4 className="font-fifa text-xl text-white uppercase">
              {lang === "id" ? "Konfirmasi Keluar" : "Confirm Logout"}
            </h4>
            <p className="text-xs text-slate-300">
              {lang === "id"
                ? "Apakah kamu yakin ingin mengakhiri sesi login saat ini?"
                : "Are you sure you want to end your current session?"}
            </p>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowLogoutConfirm(false)}
                className="px-4 py-1.5 bg-white/10 text-white font-fifa text-xs uppercase"
              >
                {lang === "id" ? "Batal" : "Cancel"}
              </button>
              <button
                type="button"
                onClick={handleLogoutConfirmed}
                className="px-4 py-1.5 bg-rose-600 text-white font-fifa font-bold text-xs uppercase"
              >
                {lang === "id" ? "Ya, Keluar" : "Yes, Logout"}
              </button>
            </div>
          </div>
        </div>
      )}

      {showHelpModal && (
        <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
          <div className="fifa-glass-tile border-2 border-cyan-400 max-w-md w-full p-5 space-y-3">
            <div className="flex justify-between items-center border-b border-white/10 pb-2">
              <h4 className="font-fifa text-xl text-white uppercase">
                {lang === "id" ? "Panduan Singkat" : "Quick Guide"}
              </h4>
              <button
                type="button"
                onClick={() => setShowHelpModal(false)}
                className="text-slate-300 hover:text-white font-bold text-lg"
              >
                ×
              </button>
            </div>
            <ul className="text-xs text-slate-200 space-y-2 list-disc pl-4">
              {lang === "id" ? (
                <>
                  <li>
                    <strong>HOME:</strong> Ringkasan laga terakhir, kartu karir
                    statistik kamu, dan pintasan cepat.
                  </li>
                  <li>
                    <strong>PLAY (Karir Amatir):</strong> Catat pertandingan, kelola
                    metrik kustom, dan buat Match Story atau Season Review.
                  </li>
                  <li>
                    <strong>PLAY (Pemain Profesional):</strong> Cari profil &amp; statistik
                    pemain sepakbola profesional, tambah data manual, dan buat Football Diary.
                  </li>
                  <li>
                    <strong>STORY VAULT:</strong> Baca ulang seluruh narasi, ubah ke
                    Naskah Video (.TXT / .JSON), ekspor ke PDF, atau bagikan tautan.
                  </li>
                  <li>
                    <strong>PROFIL:</strong> Perbarui biodata, upload foto profil
                    (maksimal 2MB), dan kelola paket langganan.
                  </li>
                </>
              ) : (
                <>
                  <li>
                    <strong>HOME:</strong> Latest match summary, your personal career
                    stats card, and quick shortcuts.
                  </li>
                  <li>
                    <strong>PLAY (Amateur Career):</strong> Log matches, manage custom
                    football metrics, and generate Match Stories or Season Reviews.
                  </li>
                  <li>
                    <strong>PLAY (Pro Players):</strong> Search real football player
                    profiles &amp; stats, add custom stats, and generate Football Diaries.
                  </li>
                  <li>
                    <strong>STORY VAULT:</strong> Re-read all stories, convert into Video
                    Scripts (.TXT / .JSON), export to PDF, or share links.
                  </li>
                  <li>
                    <strong>PROFILE:</strong> Update your profile info, upload a profile
                    photo (max 2MB), and manage your subscription plan.
                  </li>
                </>
              )}
            </ul>
          </div>
        </div>
      )}
    </>
  );
}