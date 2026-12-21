-- PULANG schema. Review before applying to the selected Supabase project.
create extension if not exists pgcrypto;

create table if not exists public.themes (
  id uuid primary key default gen_random_uuid(),
  code text not null unique,
  name text not null,
  description text,
  created_at timestamptz not null default now()
);

create table if not exists public.quran_verses (
  id uuid primary key default gen_random_uuid(),
  surah_number smallint not null check (surah_number between 1 and 114),
  surah_name text not null,
  verse_number smallint not null check (verse_number > 0),
  arabic_text text not null,
  translation text not null,
  translation_source text not null,
  dataset_version text not null,
  is_verified boolean not null default false,
  verified_at timestamptz,
  created_at timestamptz not null default now(),
  unique (surah_number, verse_number)
);

create table if not exists public.verse_sources (
  id uuid primary key default gen_random_uuid(),
  verse_id uuid not null references public.quran_verses(id) on delete cascade,
  source_type text not null check (source_type in ('TRANSLATION','TAFSIR','QURAN_TEXT')),
  source_name text not null,
  edition text,
  reference text not null,
  excerpt text,
  license_info text,
  verified boolean not null default false,
  verified_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.verse_themes (
  verse_id uuid not null references public.quran_verses(id) on delete cascade,
  theme_id uuid not null references public.themes(id) on delete cascade,
  relevance_note text,
  reviewed boolean not null default false,
  primary key (verse_id, theme_id)
);

create table if not exists public.stories (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  story_text text not null check (char_length(story_text) between 10 and 5000),
  status text not null default 'RECEIVED'
    check (status in ('RECEIVED','PROCESSED','NO_VERIFIED_VERSE','FAILED')),
  created_at timestamptz not null default now()
);

create table if not exists public.reflections (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  story_id uuid not null references public.stories(id) on delete cascade,
  title text not null,
  content text not null,
  reflection_question text not null,
  theme_code text not null references public.themes(code),
  model_name text,
  prompt_version text not null default 'v1',
  created_at timestamptz not null default now(),
  unique (story_id)
);

create table if not exists public.reflection_verses (
  reflection_id uuid not null references public.reflections(id) on delete cascade,
  verse_id uuid not null references public.quran_verses(id),
  primary key (reflection_id, verse_id)
);

create table if not exists public.journeys (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  reflection_id uuid references public.reflections(id) on delete set null,
  activity_type text not null check (activity_type in ('OPENED_MUSHAF','READ_ARABIC','READ_TRANSLATION','REFLECTED')),
  note text,
  activity_date date not null default current_date,
  created_at timestamptz not null default now()
);

create index if not exists idx_quran_verses_surah
  on public.quran_verses(surah_number, verse_number);
create index if not exists idx_stories_user_created
  on public.stories(user_id, created_at desc);
create index if not exists idx_reflections_user_created
  on public.reflections(user_id, created_at desc);
create index if not exists idx_journeys_user_date
  on public.journeys(user_id, activity_date desc);
create index if not exists idx_verse_sources_verified
  on public.verse_sources(verse_id, verified);
create index if not exists idx_journeys_reflection
  on public.journeys(reflection_id);
create index if not exists idx_reflection_verses_verse
  on public.reflection_verses(verse_id);
create index if not exists idx_reflections_theme
  on public.reflections(theme_code);
create index if not exists idx_verse_themes_theme
  on public.verse_themes(theme_id);

-- Themes are public reference data. No ayat are seeded here.
insert into public.themes(code, name, description) values
 ('hope','Harapan','Harapan, optimisme, dan tidak berputus asa'),
 ('patience','Kesabaran','Kesabaran dan keteguhan'),
 ('gratitude','Syukur','Syukur dan mengenali nikmat'),
 ('family','Keluarga','Hubungan keluarga dan tanggung jawab'),
 ('anxiety','Kecemasan','Rasa takut, khawatir, dan ketenangan'),
 ('purpose','Tujuan hidup','Makna, arah hidup, dan tanggung jawab'),
 ('loss','Kehilangan','Kesedihan dan kehilangan'),
 ('forgiveness','Memaafkan','Memaafkan dan mengendalikan amarah')
on conflict (code) do nothing;

alter table public.themes enable row level security;
alter table public.quran_verses enable row level security;
alter table public.verse_sources enable row level security;
alter table public.verse_themes enable row level security;
alter table public.stories enable row level security;
alter table public.reflections enable row level security;
alter table public.reflection_verses enable row level security;
alter table public.journeys enable row level security;

drop policy if exists themes_read_all on public.themes;
create policy themes_read_all on public.themes for select to anon, authenticated using (true);

drop policy if exists verified_verses_read_all on public.quran_verses;
create policy verified_verses_read_all on public.quran_verses for select to anon, authenticated using (is_verified = true);

drop policy if exists verified_sources_read_all on public.verse_sources;
create policy verified_sources_read_all on public.verse_sources for select to anon, authenticated
using (verified = true and exists (
  select 1 from public.quran_verses q where q.id = verse_id and q.is_verified = true
));

drop policy if exists reviewed_verse_themes_read_all on public.verse_themes;
create policy reviewed_verse_themes_read_all on public.verse_themes for select to anon, authenticated
using (reviewed = true and exists (
  select 1 from public.quran_verses q where q.id = verse_id and q.is_verified = true
));

drop policy if exists stories_select_own on public.stories;
create policy stories_select_own on public.stories for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists stories_insert_own on public.stories;
create policy stories_insert_own on public.stories for insert to authenticated with check ((select auth.uid()) = user_id);
drop policy if exists stories_update_own on public.stories;
create policy stories_update_own on public.stories for update to authenticated
using ((select auth.uid()) = user_id)
with check ((select auth.uid()) = user_id);
drop policy if exists stories_delete_own on public.stories;
create policy stories_delete_own on public.stories for delete to authenticated using ((select auth.uid()) = user_id);

drop policy if exists reflections_select_own on public.reflections;
create policy reflections_select_own on public.reflections for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists reflections_insert_own on public.reflections;
create policy reflections_insert_own on public.reflections for insert to authenticated with check ((select auth.uid()) = user_id);
drop policy if exists reflections_delete_own on public.reflections;
create policy reflections_delete_own on public.reflections for delete to authenticated using ((select auth.uid()) = user_id);

drop policy if exists reflection_verses_select_own on public.reflection_verses;
create policy reflection_verses_select_own on public.reflection_verses for select to authenticated
using (exists (select 1 from public.reflections r where r.id = reflection_id and r.user_id = (select auth.uid())));

drop policy if exists reflection_verses_insert_own on public.reflection_verses;
create policy reflection_verses_insert_own on public.reflection_verses for insert to authenticated
with check (exists (select 1 from public.reflections r where r.id = reflection_id and r.user_id = (select auth.uid())));

drop policy if exists journeys_select_own on public.journeys;
create policy journeys_select_own on public.journeys for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists journeys_insert_own on public.journeys;
create policy journeys_insert_own on public.journeys for insert to authenticated with check ((select auth.uid()) = user_id);
drop policy if exists journeys_delete_own on public.journeys;
create policy journeys_delete_own on public.journeys for delete to authenticated using ((select auth.uid()) = user_id);

grant select on public.themes, public.quran_verses, public.verse_sources, public.verse_themes to anon, authenticated;
grant select, insert, update, delete on public.stories to authenticated;
grant select, insert, delete on public.reflections, public.journeys to authenticated;
grant select, insert on public.reflection_verses to authenticated;
