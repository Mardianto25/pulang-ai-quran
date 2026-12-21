export type ReflectionResult = {
  reflectionId: string;
  title: string;
  content: string;
  reflectionQuestion: string;
  themeCode: string;
  verse: {
    surahNumber: number;
    surahName: string;
    verseStart: number;
    verseEnd: number;
    arabicText: string;
    translation: string;
    translationSource: string;
    tafsirSource?: string;
    tafsirReference?: string;
  };
};

export async function createReflection(story: string, accessToken: string): Promise<ReflectionResult> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!baseUrl) throw new Error("API base URL is not configured");
  const response = await fetch(`${baseUrl}/api/v1/reflections`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ story }),
  });
  const payload = await response.json();
  if (!response.ok || !payload.success || !payload.data) {
    throw new Error(payload.message ?? "Belum berhasil membuat refleksi.");
  }
  return payload.data as ReflectionResult;
}


export async function deleteReflection(reflectionId: string, accessToken: string): Promise<void> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!baseUrl) throw new Error("API base URL is not configured");
  const response = await fetch(`${baseUrl}/api/v1/reflections/${encodeURIComponent(reflectionId)}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  const payload = await response.json();
  if (!response.ok || !payload.success) {
    throw new Error(payload.message ?? "Cerita belum berhasil dihapus.");
  }
}


export async function verifyBackendSession(accessToken: string): Promise<{ userId: string; role: string }> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!baseUrl) throw new Error("API base URL is not configured");
  const response = await fetch(`${baseUrl}/api/v1/reflections/me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
  });
  const payload = await response.json();
  if (!response.ok || !payload.success || !payload.data) {
    throw new Error(payload.message ?? "Sesi belum dapat diverifikasi oleh backend.");
  }
  return payload.data;
}
