import { externalLink } from './smartLinks.js';

// Auto is a one-send opt-in. Only the visible draft is considered, never retrieved context.
const fresh = /\b(latest|current|today|tonight|tomorrow|now|recent|news|weather|live|deadline[s]?|updates?|price[s]?|ippudu|ivala|eeroju|repu|abhi|aaj)\b|ఈరోజు|ఇప్పుడు|తాజా|आज|ताज़ा|अभी/iu;
const resource = /\b(?:you\s*tube|youtu\.be|playlists?|github\s+(?:repos?|repositories)|direct\s+links?|(?:video|pdf|website|channel|repo|download)\s+links?|links?\s+(?:evvu|ivvu|pampu|kavali|cheppu|send|please)|(?:give|send|share|find)\s+(?:me\s+)?(?:a\s+|the\s+)?links?)\b/i;
const sensitive = /@|https?:|\d{7,}|\b(password|secret|token|otp|api[_ -]?key|my|mine|naa|mera|meri)\b/iu;

export function autoQuery(draft) {
  const text = draft.trim();
  if (!fresh.test(text) && !resource.test(text)) return '';
  if (text.length > 250 || sensitive.test(text) || /[\r\n]/.test(text)) return null;
  return text;
}

export function sourceUrl(source) {
  return source?.kind === 'web' ? externalLink(source.url)?.href ?? null : null;
}
