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
