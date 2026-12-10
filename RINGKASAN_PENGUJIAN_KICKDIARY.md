# Arsip Pengujian KICKDIARY 26 (White-Box, Black-Box, Edge Cases & Checklist Manual)

Dokumen ini menyimpan seluruh **95 pengujian otomatis (`pytest`)** yang sudah dijalankan dan **LULUS (`95/95 PASSED`)** ditambah **Checklist Pengujian Manual Mandiri**, agar nanti tinggal diekspor ke **Google Sheets (MCP)** bersama hasil testing baru Anda.

- **Total Test Otomatis Tersimpan:** **95 test case** (`95/95 PASSED` — 100%)
- **Cakupan:** 27/27 Use Case (`UC-001` s.d. `UC-027`), NFR Keamanan (`NFR-003`, `NFR-004`, `NFR-005`), White-Box (Branch/Path & Enkripsi DB), Black-Box (Happy/Bad/Blocker), dan 12 Edge Cases (BVA, OWASP, IDOR, Anti-Typo, Rate-Limit).

---

## 1. Daftar Lengkap 95 Test Otomatis (`pytest` — Siap Masuk Tab Black-Box & White-Box)

### A. Admin & RBAC (`tests/test_admin.py` — 6 tests)
1. `test_uc026_case1_get_users_happy_ending_and_filter` — PASS
2. `test_uc026_case2_get_users_bad_ending_no_match` — PASS
3. `test_uc026_case3_get_users_blocker_non_admin_and_unauth` — PASS
4. `test_uc027_case1_get_logs_happy_ending_and_filter` — PASS
5. `test_uc027_case2_get_logs_bad_ending_invalid_date_or_empty` — PASS
6. `test_uc027_case3_get_logs_blocker_non_admin_and_unauth` — PASS

### B. Autentikasi, Profil, Verifikasi Email OTP, & Reset Password (`tests/test_auth.py` & `tests/test_auth_reset.py` — 20 tests)
7. `test_uc001_case1_register_happy_ending` — PASS
8. `test_uc001_case2_register_bad_ending_duplicate_email` — PASS
9. `test_uc001_case3_register_blocker_short_password_and_invalid_email` — PASS
10. `test_uc001_email_verification_otp_flow_and_custom_domain` (domain `@kuliah.unmul.ac.id`, tolak login `403` sebelum OTP, tolak OTP salah `400`, cooldown `429` <60d, verifikasi `200`, login `200`) — PASS
11. `test_uc002_case1_login_happy_ending` — PASS
12. `test_uc002_case2_login_bad_ending_wrong_password` — PASS
13. `test_uc002_case3_login_blocker_missing_fields` — PASS
14. `test_uc003_case1_logout_happy_ending` — PASS
15. `test_uc003_case2_logout_bad_ending_corrupted_token` — PASS
16. `test_uc003_case3_logout_blocker_no_token` — PASS
17. `test_uc003_logout_revokes_token_on_server` — PASS
18. `test_uc004_reset_password_full_flow_and_exceptions` — PASS
19. `test_login_lockout_3_attempts_and_unlock_via_reset` — PASS
20. `test_uc005_case1_view_profile_happy_ending` — PASS
21. `test_uc005_case2_view_profile_bad_ending_invalid_token` — PASS
22. `test_uc005_case3_view_profile_blocker_unauthenticated` — PASS
23. `test_uc006_case1_update_profile_happy_ending` — PASS
24. `test_uc006_case2_update_profile_bad_ending_invalid_payload_type` — PASS
25. `test_uc006_case3_update_profile_blocker_unauthenticated` — PASS
26. `test_nfr_005_bcrypt_encryption` (White-Box cek `$2b$12$` di DB) — PASS

### C. Studio Klub Paket Tim (`tests/test_clubs.py` — 3 tests)
27. `test_uc013_club_story_exclusive_for_tim_tier` — PASS
28. `test_uc013_club_story_happy_ending_and_match_aggregation` — PASS
29. `test_uc013_club_story_incomplete_data_and_llm_error` — PASS

### D. Edge Cases, BVA, Keamanan OWASP, & Anti-Typo (`tests/test_edge_cases.py` — 12 tests)
30. `test_edge_password_boundary_7_vs_8_chars` (BVA 7 vs 8 karakter) — PASS
31. `test_edge_email_case_insensitivity_and_duplicate_block` — PASS
32. `test_edge_login_bruteforce_lockout_3_attempts` — PASS
33. `test_edge_revoked_jwt_rejected_after_logout` — PASS
34. `test_edge_forgot_password_cooldown_60s` — PASS
35. `test_edge_verify_email_expired_otp_rejected` — PASS
36. `test_edge_sql_injection_payload_safe` — PASS
37. `test_edge_match_goals_plus_assists_exceeds_score` — PASS
38. `test_edge_match_minutes_cards_and_negative_score_boundaries` — PASS
39. `test_edge_metric_typo_nonsense_and_auto_unit` (`key paases` ditolak, `Makan Bakso` ditolak, auto-satuan `%`/`km`/`kali`, desimal koma `12,5`) — PASS
40. `test_edge_idor_cannot_edit_or_delete_other_users_match` — PASS
41. `test_edge_rbac_free_user_blocked_from_admin_and_club_tier` — PASS

### E. Karir Amatir, Metrik Kustom, Story Vault, PDF & Share (`tests/test_matches_story.py` — 39 tests)
42. `test_uc014_case1_add_match_happy_ending` — PASS
43. `test_uc014_case2_add_match_bad_ending_invalid_stats` — PASS
44. `test_uc014_case3_add_match_blocker_unauthenticated` — PASS
45. `test_uc015_case1_get_matches_and_filters_happy_ending` — PASS
46. `test_uc015_case2_get_matches_bad_ending_no_matching_filter` — PASS
47. `test_uc015_case3_get_matches_blocker_user_isolation` — PASS
48. `test_uc016_case1_update_match_happy_ending` — PASS
49. `test_uc016_case2_update_match_bad_ending_not_found` — PASS
50. `test_uc016_case3_update_match_blocker_other_user_match` — PASS
51. `test_uc017_case1_delete_match_and_related_story_happy_ending` — PASS
52. `test_uc017_case2_delete_match_bad_ending_not_found` — PASS
53. `test_uc017_case3_delete_match_blocker_other_user_match` — PASS
54. `test_uc018_case1_add_custom_metric_happy_ending` — PASS
55. `test_uc018_case2_add_custom_metric_bad_ending_duplicate` — PASS
56. `test_uc018_case3_add_custom_metric_blocker_short_name_or_no_auth` — PASS
57. `test_uc019_case1_delete_custom_metric_happy_ending_preserves_history` — PASS
58. `test_uc019_case2_delete_custom_metric_bad_ending_not_found` — PASS
59. `test_uc019_case3_delete_custom_metric_blocker_other_user` — PASS
60. `test_uc020_case1_generate_match_story_happy_ending` — PASS
61. `test_uc020_case2_generate_match_story_bad_ending_match_not_found` — PASS
62. `test_uc020_case3_generate_match_story_blocker_llm_timeout` — PASS
63. `test_uc021_case1_generate_season_review_happy_ending` — PASS
64. `test_uc021_case2_generate_season_review_bad_ending_empty_period` — PASS
65. `test_uc021_case3_generate_season_review_blocker_llm_timeout` — PASS
66. `test_uc021_case4_generate_season_review_free_tier_forbidden` — PASS
67. `test_uc022_case1_view_and_filter_stories_happy_ending` — PASS
68. `test_uc022_case2_view_single_story_bad_ending_not_found` — PASS
69. `test_uc022_case3_view_stories_blocker_user_isolation` — PASS
70. `test_uc023_case1_delete_story_happy_ending` — PASS
71. `test_uc023_case2_delete_story_bad_ending_not_found` — PASS
72. `test_uc023_case3_delete_story_blocker_other_user` — PASS
73. `test_uc024_case1_export_pdf_happy_ending_both_layouts` — PASS
74. `test_uc024_case2_export_pdf_bad_ending_not_found` — PASS
75. `test_uc024_case3_export_pdf_blocker_other_user` — PASS
76. `test_uc024_case4_export_pdf_free_tier_forbidden` — PASS
77. `test_uc024_case5_export_pdf_generator_error` — PASS
78. `test_uc025_case1_share_story_happy_ending_and_access_log` — PASS
79. `test_uc025_case2_share_story_bad_ending_not_found` — PASS
80. `test_uc025_case3_share_story_blocker_other_user` — PASS

### F. Pemain Profesional & Football Diary (`tests/test_players.py` — 10 tests)
81. `test_search_player_from_local_cache` — PASS
82. `test_search_player_via_scraping_and_saves_cache` — PASS
83. `test_search_player_not_found` — PASS
84. `test_search_player_scraping_timeout` — PASS
85. `test_search_player_requires_login` — PASS
86. `test_uc010_view_player_profile_and_filter_season` — PASS
87. `test_uc010_partial_data_graceful_fallback` — PASS
88. `test_uc011_add_custom_stat_happy_ending_and_validations` — PASS
89. `test_uc012_generate_football_diary_happy_ending_and_custom_stats` — PASS
90. `test_uc012_generate_football_diary_llm_timeout` — PASS

### G. Langganan, Midtrans Sandbox, & Security Headers (`tests/test_subscriptions.py` — 5 tests)
91. `test_uc007_plans_and_same_tier_blocked` — PASS
92. `test_uc008_qris_and_va_checkout_then_webhook_settlement` — PASS
93. `test_uc008_credit_card_uses_snap_and_expiry_triggers_renewal_recommendation` — PASS
94. `test_uc008_expired_and_midtrans_down` — PASS
95. `test_nfr003_midtrans_sha512_signature_and_security_headers` — PASS

---

## 2. Checklist Pengujian Manual Mandiri (UAT — Untuk Diuji Sendiri oleh User)

| ID | Kategori Uji Manual | Langkah Uji di Browser (`http://localhost:3000`) | Hasil Diharapkan | Status | Catatan / Bukti |
| :--- | :--- | :--- | :--- | :--- | :--- |
| M1 | Email OTP Nyata (`@gmail.com` & `@kuliah.unmul.ac.id`) | Daftar akun baru -> cek Inbox/Spam -> input OTP 5 digit -> tes cooldown 60d -> masuk Login | OTP masuk nyata, password login kosong (tidak autofill), akun aktif setelah OTP | PENDING | |
| M2 | Midtrans Snap Visual (`UC-008`) | Klik Upgrade Paket -> bayar di Midtrans Simulator (QRIS/VA) | Popup Snap rapi, tier naik ke Premium/Tim, email struk masuk | PENDING | |
| M3 | Dashboard Cloudinary (`B.1`) | Upload foto profil (<2MB & >2MB), ekspor PDF, klik Share Story | File muncul di Cloudinary (`profiles`, `pdfs`, `shares`); >2MB ditolak | PENDING | |
| M4 | Visual PDF A4 & Responsivitas UI | Buka PDF hasil ekspor + cek tampilan desktop & mobile (Inspect) | Teks PDF rapi tidak terpotong, layout responsif tanpa overlap | PENDING | |
| M5 | Share Link Incognito (`FR-020`) | Buka URL `/?shared_story={id}` di jendela Incognito | Dipaksa login dulu, lalu cerita otomatis terbuka & tercatat di log Admin | PENDING | |
| M6 | Fitur Live Baru di Browser | Cari pemain pro (auto-scroll ke profil), ketik `key paases` (dropdown & auto-satuan), cari klub baru (`Arsenal`) | Auto-scroll halus, typo ditolak dengan rekomendasi `Key Passes (kali)`, klub `Arsenal FC` muncul | PENDING | |
