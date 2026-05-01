-- ============================================
-- Table: public.app_users
-- Rows: 3
-- ============================================
INSERT INTO public."app_users" ("id", "email", "email_verified", "name", "avatar_url", "created_at", "updated_at", "last_login_at")
SELECT "id", "email", "email_verified", "name", "avatar_url", "created_at", "updated_at", "last_login_at"
FROM jsonb_populate_recordset(NULL::public."app_users", $seed0$[{"id":"9945b764-1fd2-4bc6-b873-d77ff6a57e00","email":"smoke_e3d694d90d@example.com","email_verified":false,"name":"Smoke User","avatar_url":null,"created_at":"2026-02-24T04:57:11.231324+00:00","updated_at":"2026-02-24T04:57:15.43093+00:00","last_login_at":"2026-02-24T04:57:14.927985+00:00"},{"id":"c59b1095-198f-4fd7-a03d-4b6b4576f472","email":"herbalmanufacturingteam@gmail.com","email_verified":true,"name":"Herbal Manufacturing Team","avatar_url":"https://lh3.googleusercontent.com/a/ACg8ocI7wJjXdRUwp4r-_HqSAAOxBssdOMjRGavpWpPOuUM9rEC0QQ=s96-c","created_at":"2026-02-24T05:22:51.680205+00:00","updated_at":"2026-02-24T07:00:47.829673+00:00","last_login_at":"2026-02-24T07:00:47.433914+00:00"},{"id":"dc248152-ab1e-490d-984e-18f1264468ac","email":"milestonea_c07ae6f3@example.com","email_verified":false,"name":"Milestone A User","avatar_url":null,"created_at":"2026-02-24T07:28:50.910765+00:00","updated_at":"2026-02-24T07:28:51.630434+00:00","last_login_at":"2026-02-24T07:28:51.237671+00:00"}]$seed0$::jsonb)
ON CONFLICT ("id") DO UPDATE SET
    "email" = EXCLUDED."email",
    "email_verified" = EXCLUDED."email_verified",
    "name" = EXCLUDED."name",
    "avatar_url" = EXCLUDED."avatar_url",
    "created_at" = EXCLUDED."created_at",
    "updated_at" = EXCLUDED."updated_at",
    "last_login_at" = EXCLUDED."last_login_at";

