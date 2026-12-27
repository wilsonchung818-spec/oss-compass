import test from 'node:test';
import assert from 'node:assert/strict';
import { ownGrowth, compactHistory, selectRepos, csvCell, classify, exactRepoName } from '../core.mjs';
test('growth requires a real baseline near the complete window boundary',()=>{
  const now='2026-12-27T12:00:00.000Z';
  assert.equal(ownGrowth([{t:now,s:120}],now,'daily'),null);
  assert.equal(ownGrowth([{t:'2026-12-26T06:00:00.000Z',s:100},{t:now,s:120}],now,'daily'),null);
  assert.equal(ownGrowth([{t:'2026-12-26T11:00:00.000Z',s:130},{t:now,s:120}],now,'daily').value,-10);
  assert.equal(ownGrowth([{t:'2026-12-26T11:00:00.000Z',s:100},{t:now,s:120}],now,'yearly'),null);
});
test('calendar boundaries use UTC and reject stale latest observations',()=>{
  const now='2026-12-27T12:00:00.000Z';
  assert.equal(ownGrowth([{t:'2026-11-30T23:00:00.000Z',s:100},{t:now,s:150}],now,'monthly').value,50);
  assert.equal(ownGrowth([{t:'2026-11-30T23:00:00.000Z',s:100},{t:'2026-12-26T12:00:00.000Z',s:150}],now,'monthly'),null);
});
test('compaction retains latest hourly and daily snapshots without fabricated points',()=>{
  const now='2026-12-27T12:00:00.000Z';
  const series=[{t:'2026-12-26T11:00:00Z',s:1},{t:'2026-12-26T11:30:00Z',s:2},{t:'2026-12-26T12:00:00Z',s:3},{t:'2026-12-15T11:00:00Z',s:4},{t:'2026-12-15T12:00:00Z',s:5},{t:'2024-01-01T00:00:00Z',s:6}];
  assert.deepEqual(compactHistory(series,now).map(p=>p.s),[5,2,3]);
});
test('ranking distinguishes missing growth from zero and sorts negative changes correctly',()=>{
  const repos=[{name:'a/a',stars:100,group:'ai',language:'Rust',growth:{daily:{value:0}}},{name:'b/b',stars:200,group:'web',language:'Rust',growth:{}},{name:'c/c',stars:5,group:'ai',language:'Python',growth:{daily:{value:-2}}}];
  assert.deepEqual(selectRepos(repos,{period:'daily'}).map(r=>r.name),['a/a','c/c']);
  assert.deepEqual(selectRepos(repos,{period:'total',category:'ai',language:'Rust',saved:new Set(['a/a'])}).map(r=>r.name),['a/a']);
  assert.equal(selectRepos(repos,{period:'total'})[0].name,'b/b');
});
test('CSV formula and quote handling',()=>{assert.equal(csvCell('=IMPORTXML("x")'),'"\'=IMPORTXML(""x"")"');assert.equal(csvCell('a,b'),'"a,b"');});
test('classification uses topics rather than fabricated metadata',()=>{assert.equal(classify({topics:['llm','mcp']}),'ai');assert.equal(classify({topics:['database']}),'data');assert.equal(classify({topics:[]}),'other');});
test('repository names and GitHub links resolve exactly without confusing keyword searches',()=>{
  assert.equal(exactRepoName('facebook/react'),'facebook/react');
  assert.equal(exactRepoName('repo:facebook/react'),'facebook/react');
  assert.equal(exactRepoName('https://github.com/facebook/react/'),'facebook/react');
  assert.equal(exactRepoName('react stars:>1000'),null);
  assert.equal(exactRepoName('https://evil.test/facebook/react'),null);
});
