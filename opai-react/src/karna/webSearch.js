// Auto is a one-send opt-in. Only the visible draft is considered, never retrieved context.
const fresh = /\b(latest|current|today|tonight|tomorrow|now|recent|news|weather|live|deadline[s]?|updates?|price[s]?|ippudu|ivala|eeroju|repu|abhi|aaj)\b|ఈరోజు|ఇప్పుడు|తాజా|आज|ताज़ा|अभी/iu;
const sensitive = /@|https?:|\d{7,}|\b(password|secret|token|otp|api[_ -]?key|my|mine|naa|mera|meri)\b/iu;

export function autoQuery(draft) {
  const text = draft.trim();
  if (!fresh.test(text)) return '';
  if (text.length > 250 || sensitive.test(text) || /[\r\n]/.test(text)) return null;
  return text;
}

export function sourceUrl(source) {
  if (source?.kind !== 'web' || typeof source.url !== 'string') return null;
  try {
    const url = new URL(source.url);
    return url.protocol === 'https:' && !url.username && !url.password ? url.href : null;
  } catch { return null; }
}
