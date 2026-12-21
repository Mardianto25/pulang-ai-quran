# Supabase + Quarkus integration

## Authentication
- The Next.js browser client uses Supabase Auth email OTP.
- The browser sends the access token to Quarkus in the Authorization Bearer header.
- Quarkus validates the token signature using the Supabase JWKS endpoint, issuer, and audience.
- The authenticated subject (`sub`) is the only source of user identity. Never accept `userId` from the request body.

## PostgreSQL and RLS
Quarkus uses a server-side database connection. For user-scoped SQL, each transaction:
1. executes `SET LOCAL ROLE authenticated`,
2. sets `request.jwt.claims` from the already-verified JWT subject,
3. performs SQL while RLS is active.

This assumes the configured database login can `SET ROLE authenticated` (normally the Supabase project database owner). Verify this with a non-production test before deploying. Never disable RLS to make the integration work.

## API
- `GET /api/v1/health` — public liveness check.
- `GET /api/v1/reflections/me` — verifies the Supabase JWT and returns the authenticated user ID.
- `POST /api/v1/reflections` — authenticated story-to-reflection flow.
- `DELETE /api/v1/reflections/{reflectionId}` — deletes the signed-in user's story and its reflection under RLS.

The reflection endpoint intentionally returns `NO_VERIFIED_VERSE` until reviewed Qur'anic data is loaded. It must not invent a verse to fill an empty result.

## Supabase SQL
`supabase/schema.sql` is the initial schema definition. Apply it only to the confirmed PULANG project after reviewing it. For migration history, create a migration using the Supabase CLI (`supabase migration new initial_pulang_schema`) and place the reviewed SQL in that generated file before applying it.
