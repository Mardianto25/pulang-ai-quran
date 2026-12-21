# PULANG — AI Quran Reflection

PULANG helps people take a gentle first step back to the Qur'an through personal stories and carefully sourced Qur'anic reflections.

## Architecture
- `frontend/`: Next.js + TypeScript
- `backend/`: Quarkus 3 + Java 21
- `supabase/`: SQL migrations and seed data
- Supabase Auth + PostgreSQL; Quarkus owns business logic and AI orchestration.

## Security principles
- Never generate Qur'anic Arabic or translations with an LLM.
- Verse text and translations must come from verified database records.
- Never expose Supabase secret/service-role keys or Gemini API keys in the browser.
- Every user-owned table uses Row Level Security.
- Stories are private and can be deleted by their owner.

## Local development
See `docs/SETUP.md` for setup and environment variables.

## MVP scope
- Supabase email OTP sign-in in the web client.
- Quarkus verifies Supabase JWTs using the project's JWKS endpoint.
- Story submission and theme classification through Gemini.
- Verified verse retrieval from Postgres; no verified data means no recommendation.
- Reflection persistence and owner-scoped RLS.

## Important
The initial schema deliberately does not seed Qur'anic verses. Populate `quran_verses`, `verse_sources`, and `verse_themes` only from licensed, independently verified sources. See `docs/PRODUCT_PRINCIPLES.md` and `docs/SETUP.md`.
