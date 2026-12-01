/* Everything the Projects page asks of the backend. Projects live in the account (table `projects`), prompts are built on the
   server, answers stream from the server, and GitHub is read by the server. */
import { api } from '../lib/api.js';
import { stream } from '../lib/stream.js';

const strip = (p, ...drop) => { const { id, local, ...rest } = p; drop.forEach((k) => delete rest[k]); return rest; };
const fromServer = (row) => ({ ...row.data, id: row.id });

export const listProjects = async () => (await api('/projects')).map(fromServer);
export const createProject = async (p) => fromServer(await api('/projects', { method: 'POST', body: strip(p) }));
export const saveProject = (p) => api(`/projects/${p.id}`, { method: 'PUT', body: strip(p), timeout: 30000 });
export const deleteProject = (id) => api(`/projects/${id}`, { method: 'DELETE' });

/* prompts and generation never need the (large) generated answers, so they are left out of the request */
export const fetchPrompt = async (p, step, tool) => (await api('/projects/prompt', { method: 'POST', body: { project: strip(p, 'gen'), step, tool } })).prompt;
export const importGithub = (url) => api('/projects/import/github', { method: 'POST', body: { url }, timeout: 40000 });
export const generateStep = (p, step, onDelta, signal) => stream('/projects/generate/stream', { project: strip(p, 'gen'), step }, onDelta, signal);
