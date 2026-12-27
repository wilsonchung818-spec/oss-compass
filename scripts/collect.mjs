import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { classify, compactHistory, ownGrowth } from '../core.mjs';
import { enrichDashboard } from '../descriptions.mjs';
const now = new Date().toISOString(), root = new URL('../data/', import.meta.url);
await mkdir(root, { recursive: true });
async function read(name, fallback) { try { return JSON.parse(await readFile(new URL(name, root), 'utf8')); } catch { return fallback; } }
const previous = await read('dashboard.json', { repos: [], sources: {}, periodMeta: {} });
const history = await read('history.json', {}), warnings = [], sources = {}, periodMeta = {};
const repos = new Map(previous.repos.map(r => [r.name, { ...r, growth: {} }]));
async function json(url, github = false, body) {
  for (let attempt = 0; attempt < 3; attempt++) {
    const res = await fetch(url, { method: body ? 'POST' : 'GET', headers: { 'User-Agent': 'OSS-Compass', Accept: 'application/vnd.github+json', ...(github && process.env.GITHUB_TOKEN ? { Authorization: `Bearer ${process.env.GITHUB_TOKEN}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) }, body: body && JSON.stringify(body), signal: AbortSignal.timeout(30000) });
    if (res.ok) return res.json();
    if (attempt === 2 || ![429, 500, 502, 503, 504].includes(res.status)) throw Error(`HTTP ${res.status}: ${url}`);
    await new Promise(resolve => setTimeout(resolve, 1500 * (attempt + 1)));
  }
}
function addRadar(r, period, meta) {
  if (!/^[\w.-]+\/[\w.-]+$/.test(r.fullName) || !Number.isFinite(r.stars)) return;
  const old = repos.get(r.fullName), sameCurrent = old && old.updatedAt > meta.at;
  const next = { ...old, name: r.fullName, description: r.description || old?.description || '', language: r.language || old?.language || 'Unknown', topics: r.topics || old?.topics || [], category: r.category || old?.category || '', stars: sameCurrent ? old.stars : r.stars, forks: r.forks ?? old?.forks ?? null, createdAt: r.createdAt || old?.createdAt, pushedAt: r.pushedAt || old?.pushedAt, updatedAt: sameCurrent ? old.updatedAt : meta.at, metadataSource: sameCurrent ? old.metadataSource : 'OSS Radar', growth: { ...old?.growth } };
  const value = period === 'daily' ? r.starsGained24h : period === 'weekly' ? r.starsGained7d : r.starsGained;
  if (Number.isFinite(value)) next.growth[period] = { value, source: 'OSS Radar', at: meta.at, from: meta.from, estimated: r.estimated === true, partial: meta.partial };
  repos.set(r.fullName, next);
}
const y = now.slice(0,4), m = now.slice(0,7);
for (const [key, endpoint] of [['trending','trending'], ['monthly',`monthly/${m}`], ['yearly',`yearly/${y}`]]) {
  try {
    const data = await json(`https://ossradar.net/api/v1/${endpoint}`);
    if (!Array.isArray(data.repos) || !data.repos.length) throw Error('Empty radar response');
    const meta = { at: data.generatedAt || `${data.dataThrough}T23:59:59.000Z`, from: data.from, through: data.dataThrough, partial: key === 'yearly' && data.from !== `${y}-01-01`, complete: data.complete ?? false, url: data.pageUrl || 'https://ossradar.net', count: data.repos.length };
    sources[key] = { ok: true, ...meta };
    if (key === 'trending') for (const period of ['daily','weekly']) { periodMeta[period] = meta; data.repos.forEach(r => addRadar(r,period,meta)); }
    else { periodMeta[key] = meta; data.repos.forEach(r => addRadar(r,key,meta)); }
  } catch (e) {
    warnings.push(`${key}: ${e.message}`); sources[key] = { ...previous.sources[key], ok: false };
    for (const period of key === 'trending' ? ['daily','weekly'] : [key]) {
      const oldFrom = previous.periodMeta[period]?.from;
      if ((period === 'monthly' && oldFrom?.slice(0,7) !== m) || (period === 'yearly' && oldFrom?.slice(0,4) !== y)) continue;
      periodMeta[period] = previous.periodMeta[period];
      previous.repos.forEach(r => { if(r.growth?.[period] && repos.has(r.name)) repos.get(r.name).growth[period] = r.growth[period]; });
    }
  }
}
function addGithub(r) {
  const old = repos.get(r.full_name);
  if (r.archived || r.fork || !r.license) return;
  repos.set(r.full_name, { ...old, name: r.full_name, nodeId: r.node_id, description: r.description || '', topics: r.topics || [], language: r.language || 'Unknown', stars: r.stargazers_count, forks: r.forks_count, license: r.license.spdx_id, createdAt: r.created_at, pushedAt: r.pushed_at, issues: r.open_issues_count, updatedAt: now, metadataSource: 'GitHub API', growth: old?.growth || {} });
  history[r.full_name] = compactHistory([...(history[r.full_name] || []), { t: now, s: r.stargazers_count }], now);
}
const recent = new Date(+new Date(now)-30*86400000).toISOString().slice(0,10);
const queries = ['stars:>10000', 'topic:artificial-intelligence stars:>1000', 'topic:developer-tools stars:>1000', 'topic:frontend stars:>1000', 'topic:database stars:>1000', 'topic:devops stars:>1000', 'topic:mobile stars:>1000', `created:>${recent} stars:>100`];
let successful = 0;
for (const q of queries) {
  try { const result = await json(`https://api.github.com/search/repositories?q=${encodeURIComponent(q+' archived:false fork:false')}&sort=stars&order=desc&per_page=100`, true); if(result.incomplete_results) warnings.push(`Incomplete GitHub search: ${q}`); result.items.forEach(addGithub); successful++; }
  catch(e) { warnings.push(e.message); }
}
// Refresh previously discovered repositories as well, so their series do not stop when they leave search results.
let refreshFailed = false;
if (process.env.GITHUB_TOKEN) {
  const ids = [...repos.values()].filter(r => r.nodeId && r.updatedAt !== now).map(r => r.nodeId);
  for (let i=0; i<ids.length; i+=50) {
    try {
      const result = await json('https://api.github.com/graphql', true, { query: 'query($ids:[ID!]!){nodes(ids:$ids){... on Repository{id nameWithOwner description stargazerCount forkCount isArchived isFork createdAt pushedAt primaryLanguage{name} licenseInfo{spdxId} repositoryTopics(first:20){nodes{topic{name}}}}}}', variables:{ids:ids.slice(i,i+50)} });
      if (result.errors) throw Error('GitHub GraphQL refresh failed');
      for (const r of result.data.nodes.filter(Boolean)) addGithub({full_name:r.nameWithOwner,node_id:r.id,description:r.description,stargazers_count:r.stargazerCount,forks_count:r.forkCount,archived:r.isArchived,fork:r.isFork,created_at:r.createdAt,pushed_at:r.pushedAt,language:r.primaryLanguage?.name,license:r.licenseInfo && {spdx_id:r.licenseInfo.spdxId},topics:r.repositoryTopics.nodes.map(n=>n.topic.name)});
    } catch(e) { refreshFailed = true; warnings.push(e.message); }
  }
}
sources.github = { ok:successful===queries.length && !refreshFailed, at:successful ? now : previous.sources.github?.at, searches:successful, totalSearches:queries.length };
for (const r of repos.values()) {
  r.group = classify(r);
  for (const period of ['daily','weekly','monthly','yearly']) {
    const growth = ownGrowth(history[r.name] || [], now, period);
    if (growth && !r.growth[period]) r.growth[period] = growth;
  }
}
if (![...repos.values()].length || (!successful && !sources.trending?.ok)) throw Error('No fresh data sources; preserving the existing publication');
const output = enrichDashboard({ version:2, generatedAt:now, firstCollectedAt:previous.firstCollectedAt || now, sources, periodMeta, warnings, repos:[...repos.values()] });
await writeFile(new URL('history.json',root),JSON.stringify(history));
await writeFile(new URL('dashboard.json',root),JSON.stringify(output));
console.log(JSON.stringify({repositories:output.repos.length,githubSearches:successful,warnings}));
