-- ============================================
-- Table: public.auth_identities
-- Rows: 3
-- ============================================
INSERT INTO public."auth_identities" ("id", "user_id", "provider", "provider_user_id", "password_hash", "created_at", "updated_at")
SELECT "id", "user_id", "provider", "provider_user_id", "password_hash", "created_at", "updated_at"
FROM jsonb_populate_recordset(NULL::public."auth_identities", $seed0$[{"id":"2e778c1f-70c4-4c12-a3a6-e3d16512a9f0","user_id":"dc248152-ab1e-490d-984e-18f1264468ac","provider":"password","provider_user_id":"milestonea_c07ae6f3@example.com","password_hash":"$argon2id$v=19$m=65536,t=3,p=2$EkBbXqxRWn60I/Dj252L+Q$Yh25obpMmK/lEnshcOo2ArmffWopNCzXQuFTUxgC/LU","created_at":"2026-02-24T07:28:51.253237+00:00","updated_at":"2026-02-24T07:28:51.253237+00:00"},{"id":"5097eeaa-4e07-45db-bb1b-958c7dbd9eb6","user_id":"c59b1095-198f-4fd7-a03d-4b6b4576f472","provider":"google","provider_user_id":"106812377171527413038","password_hash":null,"created_at":"2026-02-24T05:22:52.025179+00:00","updated_at":"2026-02-24T05:22:52.025179+00:00"},{"id":"65d81a44-2627-4980-beac-2e02e3e0b6db","user_id":"9945b764-1fd2-4bc6-b873-d77ff6a57e00","provider":"password","provider_user_id":"smoke_e3d694d90d@example.com","password_hash":"$argon2id$v=19$m=65536,t=3,p=2$vZ0xHATXwimHo1iZq7xAQw$m8DWXO4TC3ZdgGl/NPO/O+gpzDQrriT4UZ8/+dUOI3k","created_at":"2026-02-24T04:57:11.6362+00:00","updated_at":"2026-02-24T04:57:11.6362+00:00"}]$seed0$::jsonb)
ON CONFLICT ("id") DO UPDATE SET
    "user_id" = EXCLUDED."user_id",
    "provider" = EXCLUDED."provider",
    "provider_user_id" = EXCLUDED."provider_user_id",
    "password_hash" = EXCLUDED."password_hash",
    "created_at" = EXCLUDED."created_at",
    "updated_at" = EXCLUDED."updated_at";

