package id.pulang.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import org.eclipse.microprofile.config.inject.ConfigProperty;

import javax.sql.DataSource;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.Statement;
import java.util.Map;
import java.util.UUID;

@ApplicationScoped
public class ReflectionService {
    @Inject DataSource dataSource;
    @Inject GeminiClient gemini;
    @Inject ObjectMapper mapper;
    @ConfigProperty(name = "pulang.gemini.model") String model;

    public record VerseCandidate(UUID id, int surahNumber, String surahName, int verseNumber,
                                 String arabicText, String translation, String translationSource,
                                 String tafsirSource, String tafsirReference, String tafsirExcerpt) {}
    public record Result(String reflectionId, String title, String content, String reflectionQuestion,
                         String themeCode, VerseView verse) {}
    public record VerseView(int surahNumber, String surahName, int verseStart, int verseEnd,
                            String arabicText, String translation, String translationSource,
                            String tafsirSource, String tafsirReference) {}

    public Result create(String userId, String story) {
        // Avoid sending private story text to the AI provider when no eligible verified verse exists.
        if (!hasEligibleVerse(userId)) return null;
        String theme = gemini.classifyTheme(story);
        UUID storyId = UUID.randomUUID();
        VerseCandidate verse;

        try (Connection c = dataSource.getConnection()) {
            c.setAutoCommit(false);
            setUserContext(c, userId);
            try (PreparedStatement insert = c.prepareStatement(
                    "insert into public.stories(id,user_id,story_text,status) values (?,?,?,'RECEIVED')")) {
                insert.setObject(1, storyId);
                insert.setObject(2, UUID.fromString(userId));
                insert.setString(3, story);
                insert.executeUpdate();
            }
            verse = findCandidate(c, theme);
            if (verse == null) {
                // No verified verse means no reflection can be produced; do not retain the user's story.
                try (PreparedStatement delete = c.prepareStatement(
                        "delete from public.stories where id=?")) {
                    delete.setObject(1, storyId);
                    delete.executeUpdate();
                }
                c.commit();
                return null;
            }
            c.commit();
        } catch (Exception e) {
            throw new IllegalStateException("Tidak dapat menyimpan cerita atau mencari ayat.", e);
        }

        JsonNode draft = gemini.createReflection(story, theme, verse);
        UUID reflectionId = UUID.randomUUID();
        try (Connection c = dataSource.getConnection()) {
            c.setAutoCommit(false);
            setUserContext(c, userId);
            try (PreparedStatement insert = c.prepareStatement("""
                insert into public.reflections
                (id,user_id,story_id,title,content,reflection_question,theme_code,model_name,prompt_version)
                values (?,?,?,?,?,?,?,?,?)
                """)) {
                insert.setObject(1, reflectionId);
                insert.setObject(2, UUID.fromString(userId));
                insert.setObject(3, storyId);
                insert.setString(4, draft.path("title").asText("Mari merenung"));
                insert.setString(5, draft.path("content").asText());
                insert.setString(6, draft.path("question").asText());
                insert.setString(7, theme);
                insert.setString(8, model);
                insert.setString(9, "v1");
                insert.executeUpdate();
            }
            try (PreparedStatement link = c.prepareStatement(
                    "insert into public.reflection_verses(reflection_id,verse_id) values (?,?)")) {
                link.setObject(1, reflectionId);
                link.setObject(2, verse.id());
                link.executeUpdate();
            }
            try (PreparedStatement update = c.prepareStatement(
                    "update public.stories set status='PROCESSED' where id=?")) {
                update.setObject(1, storyId);
                update.executeUpdate();
            }
            c.commit();
        } catch (Exception e) {
            throw new IllegalStateException("Tidak dapat menyimpan refleksi.", e);
        }

        return new Result(reflectionId.toString(), draft.path("title").asText("Mari merenung"),
            draft.path("content").asText(), draft.path("question").asText(), theme,
            new VerseView(verse.surahNumber(), verse.surahName(), verse.verseNumber(), verse.verseNumber(),
                verse.arabicText(), verse.translation(), verse.translationSource(),
                verse.tafsirSource(), verse.tafsirReference()));
    }

    public boolean deleteReflection(String userId, UUID reflectionId) {
        try (Connection c = dataSource.getConnection()) {
            c.setAutoCommit(false);
            setUserContext(c, userId);
            try (PreparedStatement p = c.prepareStatement("""
                delete from public.stories
                 where id = (
                    select story_id from public.reflections
                     where id = ? and user_id = ?
                 )
                """)) {
                p.setObject(1, reflectionId);
                p.setObject(2, UUID.fromString(userId));
                int deleted = p.executeUpdate();
                c.commit();
                return deleted > 0;
            }
        } catch (Exception e) {
            throw new IllegalStateException("Tidak dapat menghapus cerita dan refleksi.", e);
        }
    }

    private boolean hasEligibleVerse(String userId) {
        try (Connection c = dataSource.getConnection()) {
            c.setAutoCommit(false);
            setUserContext(c, userId);
            try (PreparedStatement p = c.prepareStatement("""
                select exists (
                    select 1
                      from public.quran_verses q
                     where q.is_verified = true
                       and exists (
                           select 1 from public.verse_sources ts
                            where ts.verse_id = q.id
                              and ts.source_type = 'TRANSLATION'
                              and ts.verified = true
                              and ts.source_name = q.translation_source
                       )
                       and exists (
                           select 1 from public.verse_sources tf
                            where tf.verse_id = q.id
                              and tf.source_type = 'TAFSIR'
                              and tf.verified = true
                       )
                       and exists (
                           select 1 from public.verse_themes vt
                            where vt.verse_id = q.id and vt.reviewed = true
                       )
                )
                """)) {
                try (ResultSet rs = p.executeQuery()) {
                    rs.next();
                    boolean eligible = rs.getBoolean(1);
                    c.rollback();
                    return eligible;
                }
            }
        } catch (Exception e) {
            throw new IllegalStateException("Tidak dapat memeriksa koleksi ayat terverifikasi.", e);
        }
    }

    private void setUserContext(Connection c, String userId) throws Exception {
        try (Statement s = c.createStatement()) {
            s.execute("set local role authenticated");
        }
        String claims = mapper.writeValueAsString(Map.of("sub", userId, "role", "authenticated", "aud", "authenticated"));
        try (PreparedStatement p = c.prepareStatement("select set_config('request.jwt.claims', ?, true)")) {
            p.setString(1, claims);
            p.execute();
        }
    }

    private VerseCandidate findCandidate(Connection c, String theme) throws Exception {
        try (PreparedStatement p = c.prepareStatement("""
            select q.id, q.surah_number, q.surah_name, q.verse_number, q.arabic_text,
                   q.translation, q.translation_source,
                   coalesce(vs.source_name,''), coalesce(vs.reference,''), coalesce(vs.excerpt,'')
              from public.quran_verses q
              join public.verse_themes vt on vt.verse_id=q.id and vt.reviewed=true
              join public.themes t on t.id=vt.theme_id
              join lateral (
                select source_name, reference, excerpt
                  from public.verse_sources
                 where verse_id=q.id and source_type='TAFSIR' and verified=true
                 order by created_at desc limit 1
              ) vs on true
             where q.is_verified=true and t.code=?
               and exists (select 1 from public.verse_sources ts
                            where ts.verse_id=q.id and ts.source_type='TRANSLATION' and ts.verified=true
                              and ts.source_name=q.translation_source)
             order by q.surah_number, q.verse_number
             limit 1
            """)) {
            p.setString(1, theme);
            try (ResultSet rs = p.executeQuery()) {
                if (!rs.next()) return null;
                return new VerseCandidate(rs.getObject(1, UUID.class), rs.getInt(2), rs.getString(3),
                    rs.getInt(4), rs.getString(5), rs.getString(6), rs.getString(7),
                    rs.getString(8), rs.getString(9), rs.getString(10));
            }
        }
    }
}
