import { api } from './api.js';

// Render's sleeping service can take longer than the usual 20s request timeout.
// Keep these calls authenticated through the existing API client; never fall back
// to fabricated workspace data or automatically replay a write.
export async function workspaceApi(path, options = {}) {
  try {
    return await api(path, { timeout: 75000, ...options });
  } catch (error) {
    if (error?.name === 'TimeoutError' || error?.name === 'AbortError') {
      throw new Error('The backend did not respond in time. Retry after the Render service is ready. For a save, reload to check whether it completed before retrying.');
    }
    if (error instanceof TypeError) {
      throw new Error('Could not connect to the OPAI backend. Check your connection, Render status, VITE_API_URL and allowed frontend origin.');
    }
    throw error;
  }
}
