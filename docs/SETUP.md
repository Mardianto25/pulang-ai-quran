# Local setup

## Prerequisites
- Java 21
- Maven 3.9+
- Node.js LTS and npm
- Docker (optional)

## 1. Supabase
Create or select a Supabase project. Configure Auth (email OTP is sufficient for the MVP), then copy:
- Project URL
- Publishable key (never use a secret/service-role key in the browser)
- Database connection string (use the Supavisor session pooler for a long-running Quarkus service)
- Project JWKS URL: `https://<project-ref>.supabase.co/auth/v1/.well-known/jwks.json`
- JWT issuer: `https://<project-ref>.supabase.co/auth/v1`

The project must be active before applying the SQL schema. See `supabase/schema.sql`; review it before applying. Do not import any Qur'anic text until its provenance, license, and accuracy have been verified.

## 2. Environment
Copy `.env.example` to `.env` and fill the values. Never commit `.env`.
The frontend only receives `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, and `NEXT_PUBLIC_API_BASE_URL`.
The database password, Gemini key, and any Supabase secret key must remain server-side.

## 3. Backend environment

For a long-running Quarkus process, use the **Session pooler** connection details shown by Supabase Dashboard → Connect. Do not guess the pooler hostname or username; copy the values shown for this project.

Required server-only values:
- `SUPABASE_DB_JDBC_URL`: JDBC URL for the Session pooler, with `sslmode=require`.
- `SUPABASE_DB_USERNAME`: username shown by the Session pooler.
- `SUPABASE_DB_PASSWORD`: database password set in Supabase.
- `GEMINI_API_KEY`: Google AI Studio API key.
- `SUPABASE_JWKS_URL` and `SUPABASE_JWT_ISSUER`: already documented above and present in `.env.example`.

For Windows PowerShell, set them in the same terminal before starting Quarkus:
```powershell
$env:SUPABASE_DB_JDBC_URL = "jdbc:postgresql://<session-pooler-host>:5432/postgres?sslmode=require"
$env:SUPABASE_DB_USERNAME = "<session-pooler-username>"
$env:SUPABASE_DB_PASSWORD = "<database-password>"
$env:GEMINI_API_KEY = "<gemini-api-key>"
$env:SUPABASE_JWKS_URL = "https://ufobpxkuppklvppfnwft.supabase.co/auth/v1/.well-known/jwks.json"
$env:SUPABASE_JWT_ISSUER = "https://ufobpxkuppklvppfnwft.supabase.co/auth/v1"
$env:GEMINI_MODEL = "gemini-3.8-flash"
$env:CORS_ORIGINS = "http://localhost:3000"
```

Do not paste database passwords or API keys into source files, commits, screenshots, or chat messages. For deployment, store them in the hosting provider's encrypted environment/secrets settings.

## 3. Backend
```bash
cd backend
./mvnw quarkus:dev
```
If the Maven wrapper is not present in your checkout, use `mvn quarkus:dev` with Maven 3.9+.

## 4. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:3000.

## 5. Auth and API flow
The browser signs in with Supabase Auth. The frontend sends the Supabase access token as a Bearer token to Quarkus. Quarkus verifies the JWT against Supabase JWKS and uses the JWT subject as the user identity. Do not trust a user ID sent in the request body.

## 6. Database access and RLS
Quarkus connects to Postgres using server-side credentials. For user-owned records it starts a transaction, switches to the `authenticated` role, and sets the verified JWT claims locally so Postgres RLS policies can evaluate `auth.uid()`. Never run user-scoped queries as the `postgres` role without switching role and setting claims.

## 7. Quran data
The schema intentionally contains no invented verse text or translation. Import a reviewed dataset only after confirming:
- exact Uthmani/IndoPak text convention and source,
- official translation source and edition,
- tafsir source, edition, and precise reference,
- licensing and redistribution rights,
- independent review by a qualified reviewer.

A verse is eligible for retrieval only when `is_verified = true` and its source records are verified.

## Current MVP limitation
The reflection endpoint returns a safe `NO_VERIFIED_VERSE` response until verified verse and source data have been imported. This is intentional: no LLM-generated Qur'anic text is allowed.
