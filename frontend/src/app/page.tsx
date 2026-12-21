"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { createReflection, deleteReflection, verifyBackendSession, ReflectionResult } from "@/lib/api";

export default function HomePage() {
  const [email, setEmail] = useState("");
  const [story, setStory] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<ReflectionResult | null>(null);
  const [signedIn, setSignedIn] = useState(false);
  const supabase = useMemo(() => createClient(), []);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSignedIn(Boolean(data.session)));
    const { data: listener } = supabase.auth.onAuthStateChange((_event, session) => setSignedIn(Boolean(session)));
    return () => listener.subscription.unsubscribe();
  }, [supabase]);

  async function signIn(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    setMessage(error ? error.message : "Tautan masuk sudah dikirim ke email kamu.");
    setBusy(false);
  }

  async function submitStory(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const { data, error } = await supabase.auth.getSession();
      if (error || !data.session) {
        setSignedIn(false);
        throw new Error("Silakan masuk menggunakan email terlebih dahulu.");
      }
      setSignedIn(true);
      await verifyBackendSession(data.session.access_token);
      const reflection = await createReflection(story, data.session.access_token);
      setResult(reflection);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Terjadi kesalahan.");
    } finally {
      setBusy(false);
    }
  }

  async function removeReflection() {
    if (!result || !window.confirm("Hapus cerita dan refleksi ini secara permanen?")) return;
    setBusy(true);
    setMessage("");
    try {
      const { data, error } = await supabase.auth.getSession();
      if (error || !data.session) throw new Error("Sesi login sudah berakhir. Silakan masuk kembali.");
      await deleteReflection(result.reflectionId, data.session.access_token);
      setResult(null);
      setStory("");
      setMessage("Cerita dan refleksi berhasil dihapus.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Cerita belum berhasil dihapus.");
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    await supabase.auth.signOut();
    setSignedIn(false);
    setResult(null);
    setMessage("Kamu sudah keluar.");
  }

  return (
    <main className="shell">
      <nav className="nav"><span className="brand">PULANG<span>.</span></span><span className="nav-note">Sebuah jalan kecil untuk kembali</span></nav>
      <section className="hero">
        <p className="eyebrow">RUANG CERITA & REFLEKSI</p>
        <h1>Tidak apa-apa.<br/><em>Kita mulai pelan-pelan.</em></h1>
        <p className="intro">Tidak harus tahu harus membaca apa. Mulailah dari apa yang sedang kamu rasakan.</p>
      </section>
      {!signedIn ? (
        <section className="panel">
          <h2>Masuk dengan email</h2>
          <p className="muted">Kami akan mengirim tautan masuk. Ceritamu tetap bersifat pribadi.</p>
          <form onSubmit={signIn} className="stack">
            <label htmlFor="email">Alamat email</label>
            <input id="email" type="email" required value={email} onChange={e => setEmail(e.target.value)} placeholder="nama@email.com"/>
            <button disabled={busy}>{busy ? "Mengirim..." : "Kirim tautan masuk"}</button>
          </form>
        </section>
      ) : (
        <section className="panel">
          <div className="panel-head"><h2>Ada sesuatu yang ingin kamu ceritakan?</h2><button className="ghost" onClick={signOut}>Keluar</button></div>
          <p className="muted">Ceritakan dengan bahasamu sendiri. Tidak ada jawaban benar atau salah.</p>
          <form onSubmit={submitStory} className="stack">
            <textarea required minLength={10} maxLength={5000} rows={6} value={story} onChange={e => setStory(e.target.value)} placeholder="Hari ini saya merasa..."/>
            <div className="form-foot"><span className="muted">{story.length}/5000</span><button disabled={busy || story.trim().length < 10}>{busy ? "Mencari refleksi..." : "Temukan pintu untuk kembali"}</button></div>
          </form>
        </section>
      )}
      {message && <p className="notice" role="status">{message}</p>}
      {result && <section className="result">
        <p className="eyebrow">SATU AYAT UNTUK DIRENUNGKAN</p>
        <h2>{result.title}</h2>
        <p className="muted">Tema: {result.themeCode}</p>
        <div className="verse">
          <p className="arabic" dir="rtl" lang="ar">{result.verse.arabicText}</p>
          <p>{result.verse.translation}</p>
          <small className="source-line">QS. {result.verse.surahName} {result.verse.surahNumber}:{result.verse.verseStart}{result.verse.verseEnd !== result.verse.verseStart ? `–${result.verse.verseEnd}` : ""}</small>
          <small className="source-line">Sumber terjemahan: {result.verse.translationSource}</small>
          {result.verse.tafsirSource && <small className="source-line">Sumber tafsir: {result.verse.tafsirSource}{result.verse.tafsirReference ? ` — ${result.verse.tafsirReference}` : ""}</small>}
        </div>
        <p>{result.content}</p>
        <div className="question"><strong>Mari renungkan</strong><p>{result.reflectionQuestion}</p></div>
        <p className="muted small">Bacalah ayat ini melalui mushaf dan periksa sumber terjemahan/tafsir yang tercantum. PULANG bukan pengganti ulama atau tafsir.</p>
        <button className="danger" onClick={removeReflection} disabled={busy}>Hapus cerita dan refleksi</button>
      </section>}
      <footer>Tujuan kami bukan membuatmu terus menggunakan AI, tetapi menemanimu kembali membuka mushaf.</footer>
    </main>
  );
}
