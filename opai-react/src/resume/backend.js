import { api } from '../lib/api.js';

export const resumeApi = (path, method = 'GET', body, timeout = 20000) => api(`/resume${path}`, { method, body, timeout });
export async function extractResume(file) {
  if (file.size > 2 * 1024 * 1024) throw new Error('Upload a file up to 2 MB. For larger files, paste the extracted text.');
  const content = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1]);
    reader.onerror = () => reject(new Error('Could not read the file.'));
    reader.readAsDataURL(file);
  });
  return resumeApi('/extract', 'POST', { filename: file.name, content }, 45000);
}
export async function exportResume(resume, format, tpl) {
  const out = await resumeApi('/export', 'POST', { resume, format, tpl });
  const bytes = Uint8Array.from(atob(out.content), c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes], { type: out.content_type }));
  const a = document.createElement('a'); a.href = url; a.download = out.filename; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
