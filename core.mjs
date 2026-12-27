export const periods = { daily: '每日', weekly: '每周', monthly: '每月', yearly: '每年', total: '累计' };
export const categories = { all: '全部项目', ai: '人工智能', dev: '开发工具', web: 'Web 开发', data: '数据与数据库', infra: '基础设施', mobile: '移动与桌面', other: '其他' };
export function classify(r) {
  const s = `${r.category || ''} ${(r.topics || []).join(' ')} ${r.description || ''}`.toLowerCase();
  if (/\b(ai|llm|rag|gpt|agent|agents|mcp|machine-learning|deep-learning)\b/.test(s)) return 'ai';
  if (/database|vector|analytics|data-engineering|sql|redis/.test(s)) return 'data';
  if (/kubernetes|devops|docker|infrastructure|cloud-native|monitoring/.test(s)) return 'infra';
  if (/react|vue|frontend|front-end|web-framework|nextjs|css/.test(s)) return 'web';
  if (/android|ios|flutter|desktop|mobile|electron/.test(s)) return 'mobile';
  if (/developer|editor|terminal|compiler|cli|coding|programming|git/.test(s)) return 'dev';
  return 'other';
}
export function ownGrowth(points, now, period) {
  const t = +new Date(now), d = new Date(now);
  const start = period === 'daily' ? t - 86400000 : period === 'weekly' ? t - 7 * 86400000 : period === 'monthly' ? Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1) : Date.UTC(d.getUTCFullYear(), 0, 1);
  const sorted = [...points].sort((a,b) => a.t.localeCompare(b.t));
  const baseline = sorted.filter(p => +new Date(p.t) <= start).at(-1);
  const latest = sorted.at(-1);
  // A baseline must be within 2h of the boundary; never extrapolate missing history.
  if (!baseline || !latest || start - +new Date(baseline.t) > 7200000 || t - +new Date(latest.t) > 7200000) return null;
  return { value: latest.s - baseline.s, source: 'snapshot', at: latest.t, from: baseline.t, estimated: false };
}
export function compactHistory(points, now) {
  const cutoff = +new Date(now) - 400 * 86400000, hourly = +new Date(now) - 8 * 86400000;
  const buckets = new Map();
  for (const p of [...points].sort((a,b)=>a.t.localeCompare(b.t))) {
    if (+new Date(p.t) < cutoff) continue;
    buckets.set(p.t.slice(0, +new Date(p.t) > hourly ? 13 : 10), p);
  }
  return [...buckets.values()];
}
export function selectRepos(repos, { period = 'daily', category = 'all', language = '', query = '', saved = null, onlyNew = false, now = Date.now() } = {}) {
  const q = query.toLowerCase();
  return repos.filter(r => (category === 'all' || r.group === category) && (!language || r.language === language) && (!q || `${r.name} ${r.description} ${r.introduction || ''} ${r.useCases || ''} ${(r.topics || []).join(' ')}`.toLowerCase().includes(q)) && (!saved || saved.has(r.name)) && (!onlyNew || (r.createdAt && now - +new Date(r.createdAt) <= 30*86400000)) && (period === 'total' || r.growth?.[period]?.value != null)).sort((a,b) => (period === 'total' ? b.stars - a.stars : b.growth[period].value - a.growth[period].value) || b.stars - a.stars);
}
export function csvCell(v) { const s = String(v ?? ''); return '"' + (/^[=+@\-\t\r]/.test(s) ? "'" : '') + s.replaceAll('"', '""') + '"'; }
export function exactRepoName(input) {
  const name = input.trim().replace(/^repo:/i,'').replace(/^https:\/\/github\.com\//i,'').replace(/\/$/,'');
  return /^[\w.-]+\/[\w.-]+$/.test(name) ? name : null;
}
