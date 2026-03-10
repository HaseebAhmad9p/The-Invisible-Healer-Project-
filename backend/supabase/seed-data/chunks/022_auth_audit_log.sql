-- ============================================
-- Table: public.auth_audit_log
-- Rows: 7
-- ============================================
INSERT INTO public."auth_audit_log" ("id", "user_id", "event", "metadata", "created_at")
SELECT "id", "user_id", "event", "metadata", "created_at"
FROM jsonb_populate_recordset(NULL::public."auth_audit_log", $seed0$[{"id":"047bc015-c9ba-404c-a33a-95f7025d385f","user_id":"c59b1095-198f-4fd7-a03d-4b6b4576f472","event":"LOGIN_SUCCESS","metadata":{"provider":"google"},"created_at":"2026-02-24T07:00:48.8344+00:00"},{"id":"3489674d-9c23-4e7d-88b8-ab326e4b0f1f","user_id":"c59b1095-198f-4fd7-a03d-4b6b4576f472","event":"LOGIN_SUCCESS","metadata":{"provider":"google"},"created_at":"2026-02-24T06:59:37.300526+00:00"},{"id":"736ddc17-9442-4d8f-9621-8697812445de","user_id":"dc248152-ab1e-490d-984e-18f1264468ac","event":"SESSIONS_REVOKE_OTHERS","metadata":{},"created_at":"2026-02-24T07:28:57.220453+00:00"},{"id":"7b6564a4-0ce0-4644-8b8c-753e7dae31de","user_id":"9945b764-1fd2-4bc6-b873-d77ff6a57e00","event":"REGISTER_SUCCESS","metadata":{"provider":"password"},"created_at":"2026-02-24T04:57:13.293682+00:00"},{"id":"8ddfa403-7480-4214-96d8-dab0b7f146cc","user_id":"c59b1095-198f-4fd7-a03d-4b6b4576f472","event":"LOGIN_SUCCESS","metadata":{"provider":"google"},"created_at":"2026-02-24T05:22:53.546127+00:00"},{"id":"e8f0266a-92c6-480f-a770-972e0943755d","user_id":"dc248152-ab1e-490d-984e-18f1264468ac","event":"REGISTER_SUCCESS","metadata":{"provider":"password"},"created_at":"2026-02-24T07:28:52.616292+00:00"},{"id":"f81d9448-993f-4033-b826-d64ad67175df","user_id":"9945b764-1fd2-4bc6-b873-d77ff6a57e00","event":"LOGIN_SUCCESS","metadata":{"provider":"password"},"created_at":"2026-02-24T04:57:16.407505+00:00"}]$seed0$::jsonb)
ON CONFLICT ("id") DO UPDATE SET
    "user_id" = EXCLUDED."user_id",
    "event" = EXCLUDED."event",
    "metadata" = EXCLUDED."metadata",
    "created_at" = EXCLUDED."created_at";

