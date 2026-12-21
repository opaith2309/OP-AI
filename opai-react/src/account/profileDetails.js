// Optional, account-scoped details. Never infer or prefill from another user.
export const PROFILE_KEY = 'opai-profile-details-v1';
export const GROUPS = [
  { title: 'About you', description: 'Tell OPAI a little about yourself. Every field is optional.', fields: [
    { key: 'phone', label: 'Phone number', type: 'tel', max: 40, autoComplete: 'tel' },
    { key: 'location', label: 'City / location', max: 120, autoComplete: 'address-level2' },
    { key: 'bio', label: 'About me', type: 'textarea', max: 600, wide: true },
  ]},
  { title: 'Education', description: 'Your academic background and current studies.', fields: [
    { key: 'institution', label: 'College / university', max: 160 },
    { key: 'degree', label: 'Degree / course', max: 100 },
    { key: 'branch', label: 'Branch / specialization', max: 100 },
    { key: 'year', label: 'Current year', options: ['1st year','2nd year','3rd year','4th year','5th year or later','Graduated','Other'], max: 40 },
    { key: 'graduation', label: 'Expected graduation year', type: 'text', inputMode: 'numeric', max: 4 },
    { key: 'cgpa', label: 'CGPA / grade (optional)', max: 30 },
  ]},
  { title: 'Career & interests', description: 'Keep your professional information in one place.', fields: [
    { key: 'role', label: 'Target role', max: 120 },
    { key: 'skills', label: 'Skills', max: 500, type: 'textarea', wide: true },
    { key: 'interests', label: 'Areas of interest', max: 400, type: 'textarea', wide: true },
    { key: 'github', label: 'GitHub URL', type: 'url', max: 300 },
    { key: 'linkedin', label: 'LinkedIn URL', type: 'url', max: 300 },
    { key: 'portfolio', label: 'Portfolio URL', type: 'url', max: 300 },
    { key: 'goals', label: 'Career goals', type: 'textarea', max: 600, wide: true },
  ]},
];
export function normalizeDetails(source) {
  const result = {};
  for (const field of GROUPS.flatMap(g => g.fields)) {
    const value = typeof source?.[field.key] === 'string' ? source[field.key].trim().slice(0, field.max) : '';
    result[field.key] = field.options && !field.options.includes(value) ? '' : value;
  }
  return result;
}
export function validateDetails(source) {
  const value = normalizeDetails(source);
  if (value.graduation && !/^\d{4}$/.test(value.graduation)) throw new Error('Enter a four-digit graduation year.');
  for (const field of GROUPS.flatMap(g => g.fields).filter(f => f.type === 'url')) {
    if (!value[field.key]) continue;
    let url;
    try { url = new URL(value[field.key]); } catch { throw new Error(`Enter a valid ${field.label}, starting with https://.`); }
    if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) throw new Error(`Enter a public web URL for ${field.label}.`);
  }
  return value;
}
