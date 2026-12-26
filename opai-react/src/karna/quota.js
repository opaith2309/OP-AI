export function dailyQuota(data) {
  if (!data?.quotas_enforced) return null;
  const limit = data.limits?.ai_day;
  const used = data.usage?.ai_day;
  if (!Number.isInteger(limit) || limit <= 0 || !Number.isInteger(used) || used < 0) return null;
  // Older deployments return the UTC day but no explicit reset timestamp.
  const reset = data.ai_resets_at ? Date.parse(data.ai_resets_at)
    : Date.parse(data.day + 'T00:00:00Z') + 86400000;
  if (!Number.isFinite(reset)) return null;
  return { remaining: Math.max(0, limit - used), limit, reset };
}

export function isDailyLimit(message) {
  return /^(Ai day quota reached|Daily AI limit reached)/i.test(message);
}
