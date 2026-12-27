import { periods, categories, selectRepos, classify, csvCell, exactRepoName } from './core.mjs';
import { explainRepo } from './descriptions.mjs';
const $ = s => document.querySelector(s), esc = value => String(value ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num = n => Number(n || 0).toLocaleString('en-US'), compact = n => Intl.NumberFormat('en',{notation:'compact',maximumFractionDigits:1}).format(n || 0);
const when = s => s && Number.isFinite(+new Date(s)) ? new Date(s).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}) : '暂无数据';
const repoURL = name => 'https://github.com/' + name.split('/').map(encodeURIComponent).join('/');
let data, visible=[], shown=30, view='ranking', period='daily', category='all', extra=[], remote=false, refreshing=false;
let stored={}; try{stored=JSON.parse(localStorage.getItem('oss-compass:saved:v1') || '{}');if(!stored || Array.isArray(stored)||typeof stored!=='object')stored={};}catch{}
const saved = new Set(Object.keys(stored));
function toast(message){$('#toast').textContent=message;$('#toast').classList.add('visible');clearTimeout(toast.timer);toast.timer=setTimeout(()=>$('#toast').classList.remove('visible'),3200);}
const sourceAge = (at, maxHours=3) => !at || Date.now() - +new Date(at) > maxHours*3600000;
function updateSaved(name){
  if(saved.has(name)){saved.delete(name);delete stored[name];}else{saved.add(name);stored[name]=allRepos().find(r=>r.name===name);}
  try{localStorage.setItem('oss-compass:saved:v1',JSON.stringify(stored));}catch{toast('浏览器无法保存收藏，本次会话仍可使用');}
  render();toast(saved.has(name)?'已加入我的收藏':'已移出收藏');
}
function allRepos(){const map=new Map(Object.values(stored).filter(r=>r?.name).map(r=>[r.name,r]));for(const r of data?.repos || [])map.set(r.name,r);for(const r of extra)map.set(r.name,r);return [...map.values()];}
function periodText(){return {daily:'最近 24 小时',weekly:'最近 7 天',monthly:'本自然月 · UTC',yearly:'本自然年 · UTC',total:'累计 Star'}[period];}
function growthText(r){const g=r.growth?.[period];return g?`${g.value>=0?'+':''}${num(g.value)}`:'—';}
function coverageText(){
  if(remote)return 'GitHub 即时搜索结果 · 按累计 Star 排序 · 搜索仅返回前 100 项，尚无历史增长数据。';
  if(period==='total')return `已追踪 ${num(allRepos().length)} 个项目的累计 Star 排名 · 覆盖精选发现范围，不代表 GitHub 全站。`;
  const meta=data.periodMeta?.[period];
  if(!meta)return `${periodText()} · 自有快照覆盖完整周期后生成增长榜；暂无可用的上游周期数据。`;
  if(period==='monthly'||period==='yearly')return `${periodText()} · 上游范围 ${meta.from || '未知'} → ${meta.through || '未知'}${meta.partial?' · 仅部分年份，非完整全年增长':''} · OSS Radar 精选范围${!meta.complete?' · 周期进行中':''}；自有快照满足完整周期后补充。`;
  return `${periodText()} Star 净增量 · OSS Radar 精选范围 + 已覆盖完整周期的自有快照 · 上游 ${when(meta.at)}${sourceAge(meta.at)?' · 数据滞后':''} · 估算值单独标注。`;
}
function render(){
  if(!data)return;
  const all=allRepos();
  visible=selectRepos(remote?extra:all,{period,category,language:$('#language').value,query:remote?'':$('#search').value,saved:view==='saved'?saved:null,onlyNew:view==='new'});
  $('#saved-count').textContent=saved.size;
  const title={ranking:'开源趋势看板',saved:'我的收藏',new:'新项目发现'}[view];
  $('#page-title').innerHTML=`${title}<span class="version">BETA</span>`;$('#breadcrumb-current').textContent={ranking:'趋势看板',saved:'我的收藏',new:'新项目发现'}[view];
  $('#subtitle').textContent=view==='saved'?'在同一处跟踪你关注的项目，收藏保存在本机。':view==='new'?'发现最近 30 天创建、已被数据源收录的新项目。':'发现值得关注的开源项目，跟踪每一次增长。';
  $('#ranking-title').firstChild.textContent=remote?'GitHub 查询结果 ':view==='saved'?'收藏项目排行榜 ':'项目排行榜 ';
  $('#result-count').textContent=`${visible.length} 个项目`;
  $('#period-tabs').innerHTML=Object.entries(periods).map(([key,label])=>`<button data-period="${key}" class="${period===key?'active':''}" aria-pressed="${period===key}">${label}</button>`).join('');
  $('#categories').innerHTML=Object.entries(categories).map(([key,label])=>`<button data-category="${key}" class="${category===key?'active':''}" aria-pressed="${category===key}">${label}<b>${key==='all'?all.length:all.filter(r=>r.group===key).length}</b></button>`).join('');
  $('#category-mobile').value=category;
  document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('active',b.dataset.view===view));
  const totalGrowth=visible.reduce((sum,r)=>sum+(r.growth?.[period]?.value || 0),0);
  const languageCount=new Set(visible.map(r=>r.language).filter(l=>l!=='Unknown')).size;
  const stats=[['◫','当前榜单项目',num(visible.length),`已追踪 ${num(all.length)} 个开源项目`],['☆',period==='total'?'榜单累计 Star':'本周期新增 Star',period==='total'?compact(visible.reduce((sum,r)=>sum+r.stars,0)):`${totalGrowth>=0?'+':''}${compact(totalGrowth)}`,period==='total'?'当前已追踪范围合计':'仅当前筛选结果 · 含标记的估算值'],['⌘','编程语言',num(languageCount),'覆盖当前榜单主要语言'],['↻','更新频率','每小时',`最近发布 ${when(data.generatedAt)}`]];
  $('#stats').innerHTML=stats.map(([icon,label,value,sub])=>`<div class="stat"><div class="stat-label"><span>${icon}</span>${label}</div><div class="stat-value">${value}</div><div class="stat-sub">${esc(sub)}</div></div>`).join('');
  $('#chart-period').textContent=periodText();
  const top=visible.slice(0,10), max=Math.max(1,...top.map(r=>period==='total'?r.stars:Math.max(0,r.growth[period].value)));
  $('#chart').innerHTML=top.length?top.map(r=>{const n=period==='total'?r.stars:r.growth[period].value;return `<button class="bar-wrap" data-detail="${esc(r.name)}" aria-label="${esc(r.name)} ${num(n)} Star"><span class="bar" style="height:${Math.max(2,Math.max(0,n)/max*100)}%"><span class="bar-number">${compact(n)}</span></span><span class="bar-name">${esc(r.name.split('/')[1])}</span></button>`;}).join(''):'<div class="empty">当前筛选范围暂无可用排名</div>';
  $('.legend').innerHTML=`<i></i> Top 10 ${period==='total'?'累计':'新增'} Star`;
  $('.chart-foot').firstElementChild.textContent=period==='total'?'各项目累计 Star 对比':'各项目本周期新增 Star 对比';
  $('.chart-foot').lastElementChild.textContent=period==='total'?'按累计 Star 降序':'按增长量降序';
  const leader=top[0];
  $('#spotlight').innerHTML=leader?`<div class="spotlight-label">↗ ${period==='total'?'累计榜首':'本期领跑项目'}</div><div class="spotlight-owner">${esc(leader.name.split('/')[0])} /</div><h3>${esc(leader.name.split('/')[1])}</h3><p>${esc(leader.description || '暂无项目描述')}</p><div class="spotlight-bottom"><div class="spotlight-gain">${period==='total'?compact(leader.stars):growthText(leader)}<small>${period==='total'?'累计 Star':periodText()+'新增'}${leader.growth?.[period]?.estimated?' · 估算':''}</small></div><button data-detail="${esc(leader.name)}" aria-label="查看领跑项目">↗</button></div>`:'<div class="spotlight-label">↗ 项目聚焦</div><p>调整筛选条件，或切换累计榜查看已追踪项目。</p>';
  $('#coverage').textContent=coverageText();$('#coverage').classList.toggle('warning',Boolean(data.periodMeta?.[period]?.partial)||sourceAge(data.periodMeta?.[period]?.at,['monthly','yearly'].includes(period)?48:3)&&period!=='total');
  $('#growth-heading').textContent=period==='total'?'最近 24h':'周期新增';
  $('#repos').innerHTML=visible.slice(0,shown).map((r,i)=>`<tr><td class="rank ${i<3?'top':''}">${String(i+1).padStart(2,'0')}</td><td><div class="repo-main"><div class="repo-avatar">${esc(r.name[0].toUpperCase())}</div><div class="repo-copy"><button class="repo-name" data-detail="${esc(r.name)}" title="${esc(r.name)}"><span>${esc(r.name.split('/')[0])} / </span>${esc(r.name.split('/')[1])}</button><div class="repo-desc" title="${esc(r.description)}"><b>精简介绍：</b>${esc(r.introduction||r.description||'暂无项目描述')}</div><div class="repo-desc"><b>用途场景：</b>${esc(r.useCases||'请查看 README')}</div></div></div></td><td class="language"><i></i>${esc(r.language==='Unknown'?'未标明':r.language)}</td><td class="number">${compact(r.stars)}</td><td class="number gain">${period==='total'?(r.growth?.daily?`${r.growth.daily.value>=0?'+':''}${num(r.growth.daily.value)}`:'—'):growthText(r)}${r.growth?.[period==='total'?'daily':period]?.estimated?'<small class="estimated">估算</small>':''}</td><td><button class="save-button ${saved.has(r.name)?'saved':''}" data-save="${esc(r.name)}" aria-label="${saved.has(r.name)?'取消收藏':'收藏'} ${esc(r.name)}" aria-pressed="${saved.has(r.name)}">${saved.has(r.name)?'★':'☆'}</button></td></tr>`).join('')||`<tr><td colspan="6" class="empty">${view==='saved'&&saved.size===0?'还没有收藏。点击项目右侧 ☆，建立你的观察清单。':'当前条件下没有可用项目。试试其他语言、分类或累计榜。'}</td></tr>`;
  $('#table-summary').textContent=`显示 ${Math.min(shown,visible.length)} / ${visible.length} 个项目`;
  $('#load-more').hidden=shown>=visible.length;
  $('#update-time').textContent=`快照 ${when(data.generatedAt)} · 每 5 分钟检查`;
  const sourceProblems=Object.values(data.sources || {}).some(s=>!s.ok)||sourceAge(data.generatedAt)||sourceAge(data.sources?.trending?.at)||sourceAge(data.sources?.github?.at);
  $('#sync-label').textContent=sourceProblems?'部分数据源延迟 / 降级':`已更新 ${when(data.generatedAt)}`;
  $('.live-dot').style.background=sourceProblems?'#c7a36a':'#79a661';
  $('#source-status').innerHTML=`<h3>采集状态</h3>${Object.entries(data.sources||{}).map(([name,s])=>`<div class="source-state">${esc(name)} · ${s.ok?'请求成功':'请求失败，保留缓存'} · ${when(s.at)}${sourceAge(s.at,['yearly','monthly'].includes(name)?48:3)?' · 数据滞后':''}</div>`).join('')}<p>自有快照起点：${esc(data.firstCollectedAt?.slice(0,10))} · 当前 ${all.length} 个项目。${data.warnings?.length?`本次采集有 ${data.warnings.length} 条警告，详见仓库 Actions。`:''}</p>`;
}
async function load(silent=false){
  if(refreshing)return;refreshing=true;$('#refresh').disabled=true;
  try{const res=await fetch(`./data/dashboard.json?t=${Date.now()}`,{cache:'no-store',signal:AbortSignal.timeout(20000)});if(!res.ok)throw Error('HTTP '+res.status);const next=await res.json();if(!Array.isArray(next.repos))throw Error('Invalid data');data=next;
    const language=$('#language').value;$('#language').innerHTML='<option value="">全部语言</option>'+[...new Set(allRepos().map(r=>r.language))].filter(Boolean).sort().map(l=>`<option value="${esc(l)}">${esc(l)}</option>`).join('');$('#language').value=language;render();if(!silent)toast('已检查最新快照');
  }catch{if(data)toast('更新失败，继续显示上次快照');else{$('#repos').innerHTML='<tr><td colspan="6" class="empty">数据暂时不可用，请点击右上角刷新重试。</td></tr>';$('#coverage').textContent='无法连接本站数据快照。';$('#sync-label').textContent='连接失败';$('#stats').textContent='数据加载失败';$('#chart').innerHTML='<div class="empty">暂无数据</div>';$('#spotlight').innerHTML='<p>数据加载失败，请刷新重试。</p>';}}
  finally{refreshing=false;$('#refresh').disabled=false;}
}
let detailRequest=0, lastFocus;
function openDialog(dialog){lastFocus=document.activeElement;dialog.showModal();dialog.querySelector('.close-dialog').focus();}
function closeDialog(dialog){dialog.close();lastFocus?.focus();}
function lineChart(points){
  const sorted=[...new Map(points.map(p=>[p.date,p])).values()].sort((a,b)=>a.date.localeCompare(b.date));
  if(sorted.length<2)return '<div class="empty">快照尚不足 2 个时间点，历史趋势正在积累。</div>';
  const nums=sorted.map(p=>p.stars), min=Math.min(...nums),max=Math.max(...nums), range=Math.max(1,max-min),w=560,h=125;
  const coordinates=sorted.map((p,i)=>`${20+i/(sorted.length-1)*(w-40)},${20+(1-(p.stars-min)/range)*80}`).join(' ');
  return `<svg class="detail-chart" role="img" aria-label="真实 Star 历史，从 ${esc(sorted[0].date)} 到 ${esc(sorted.at(-1).date)}，${num(nums[0])} 至 ${num(nums.at(-1))}" viewBox="0 0 ${w} ${h}"><path d="M20 100H540" stroke="#e5ecdf"/><polyline points="${coordinates}" fill="none" stroke="#83a85e" stroke-width="2.5" stroke-linejoin="round"/><text x="20" y="14">${num(max)} ★</text><text x="20" y="122">${esc(sorted[0].date)}</text><text x="540" y="122" text-anchor="end">${esc(sorted.at(-1).date)}</text></svg>`;
}
async function showDetail(name){
  const r=allRepos().find(r=>r.name===name);if(!r)return;
  const request=++detailRequest;
  $('#detail-content').innerHTML=`<div class="eyebrow">REPOSITORY OVERVIEW</div><h2>${esc(name)}</h2><p><b>精简介绍：</b>${esc(r.introduction||r.description||'暂无描述')}<br><b>用途场景：</b>${esc(r.useCases||'用途资料不足，请查看 README。')}</p><p>${esc(r.explanationSource||'项目公开描述')}</p><div class="detail-tags"><span>${esc(categories[r.group]||'其他')}</span><span>${esc(r.language)}</span>${(r.topics||[]).slice(0,8).map(t=>`<span>${esc(t)}</span>`).join('')}</div><div class="detail-stats"><div><small>累计 Star</small><strong>${num(r.stars)}</strong></div><div><small>Fork</small><strong>${r.forks==null?'—':num(r.forks)}</strong></div><div><small>${period==='total'?'最近 24h':periodText()}新增</small><strong>${period==='total'?(r.growth?.daily?'+'+num(r.growth.daily.value):'—'):growthText(r)}</strong></div></div><p>元数据来源 ${esc(r.metadataSource||'GitHub')} · ${when(r.updatedAt)}${sourceAge(r.updatedAt)?' · 数据滞后':''}<br>许可证 ${esc(r.license||'未提供')} · 最近提交 ${r.pushedAt?esc(r.pushedAt.slice(0,10)):'未提供'}${r.growth?.[period]?.at?`<br>增长来源 ${esc(r.growth[period].source)} · ${when(r.growth[period].at)}${r.growth[period].estimated?' · 估算值':''}`:''}</p><h3>Star 历史</h3><div id="history-chart" class="empty">正在读取历史快照…</div><p id="history-source"></p><div class="detail-actions"><a class="primary-button" href="${repoURL(name)}" target="_blank" rel="noopener noreferrer">访问 GitHub ↗</a><button class="outline-button" data-save="${esc(name)}">${saved.has(name)?'★ 已收藏':'☆ 收藏项目'}</button></div>`;
  openDialog($('#detail'));
  let points=[], attribution='自有 GitHub 快照';
  try{
    const result=await fetch('./data/history.json',{signal:AbortSignal.timeout(10000)});if(result.ok){const own=await result.json();points=(own[name]||[]).map(p=>({date:p.t.slice(0,16).replace('T',' '),stars:p.s}));}
    if(points.length<2){try{const res=await fetch(`https://ossradar.net/api/v1/repo/${name.split('/').map(encodeURIComponent).join('/')}`,{signal:AbortSignal.timeout(10000)});if(res.ok){const other=await res.json();if(other.repo?.starHistory?.length>points.length){points=other.repo.starHistory;attribution='OSS Radar · 日快照';}}}catch{}}
  }catch{}
  if(request!==detailRequest||!$('#detail').open)return;
  $('#history-chart').className='';$('#history-chart').innerHTML=lineChart(points);$('#history-source').textContent=`${attribution} · ${points.length} 个真实采样点。未记录的日期不补造数据。`;
}
$('#category-mobile').innerHTML=Object.entries(categories).map(([key,label])=>`<option value="${key}">${label}</option>`).join('');
document.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  if(b.dataset.period){period=b.dataset.period;remote=false;shown=30;render();}
  if(b.dataset.category){category=b.dataset.category;shown=30;render();}
  if(b.dataset.view){view=b.dataset.view;remote=false;extra=[];category='all';shown=30;$('#search').value='';$('#language').value='';render();}
  if(b.dataset.save){updateSaved(b.dataset.save);if($('#detail').open){const d=$('#detail-content [data-save]');if(d)d.textContent=saved.has(d.dataset.save)?'★ 已收藏':'☆ 收藏项目';}}
  if(b.dataset.detail)showDetail(b.dataset.detail);
  if(b.classList.contains('close-dialog'))closeDialog(b.closest('dialog'));
});
$('#language').addEventListener('change',()=>{shown=30;render();});
$('#category-mobile').addEventListener('change',e=>{category=e.target.value;shown=30;render();});
$('#search').addEventListener('input',()=>{remote=false;extra=[];shown=30;render();});
$('#sort-stars').addEventListener('click',()=>{period='total';shown=30;render();});
$('#refresh').addEventListener('click',()=>load());
$('#load-more').addEventListener('click',()=>{shown+=30;render();});
function method(){if(!$('#method').open)openDialog($('#method'));}
$('#method-button').addEventListener('click',method);$('#mobile-method').addEventListener('click',method);
for(const d of document.querySelectorAll('dialog')){d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeDialog(d);}});d.addEventListener('cancel',()=>lastFocus?.focus());}
$('#export').addEventListener('click',()=>{if(!visible.length)return toast('当前没有可导出的项目');const exportPeriod=period==='total'?'daily':period;const rows=[['排名','项目','精简介绍','用途场景','描述','语言','累计Star',(period==='total'?'最近 24h':periodText())+'新增','增长来源','增长采样时间','是否估算','元数据采样时间'],...visible.map((r,i)=>[i+1,r.name,r.introduction,r.useCases,r.description,r.language,r.stars,r.growth?.[exportPeriod]?.value??'',r.growth?.[exportPeriod]?.source??'',r.growth?.[exportPeriod]?.at??'',r.growth?.[exportPeriod]?.estimated?'是':'否',r.updatedAt])];const blob=new Blob(['\uFEFF'+rows.map(row=>row.map(csvCell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`oss-compass-${period}-${new Date().toISOString().slice(0,10)}.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);toast('榜单已导出为 CSV');});
$('#search-form').addEventListener('submit',async e=>{
  e.preventDefault();const q=$('#search').value.trim();if(!q)return toast('先输入项目关键词或 owner/repo');const b=e.submitter;b.disabled=true;b.textContent='正在查询…';
  try{const exact=exactRepoName(q); const endpoint=exact?`https://api.github.com/repos/${exact.split('/').map(encodeURIComponent).join('/')}`:`https://api.github.com/search/repositories?q=${encodeURIComponent(q+' archived:false fork:false')}&sort=stars&per_page=100`; const res=await fetch(endpoint,{signal:AbortSignal.timeout(20000)});if(!res.ok)throw Error(res.status===403||res.status===429?'GitHub 匿名访问已限流，请稍后重试':`GitHub 查询失败 (${res.status})`);const json=await res.json();if(q!==$('#search').value.trim())return;extra=(exact?[json]:json.items).map(r=>{const repo={name:r.full_name,description:r.description||'',topics:r.topics||[],language:r.language||'Unknown',stars:r.stargazers_count,forks:r.forks_count,license:r.license?.spdx_id,createdAt:r.created_at,pushedAt:r.pushed_at,updatedAt:new Date().toISOString(),metadataSource:'GitHub 即时搜索',growth:{}};repo.group=classify(repo);Object.assign(repo,explainRepo(repo));return repo;});remote=true;view='ranking';period='total';category='all';$('#language').value='';shown=30;render();toast(json.incomplete_results?'GitHub 返回部分搜索结果':'GitHub 查询已完成');}catch(err){toast(err.message);}finally{b.disabled=false;b.textContent='在 GitHub 查询 ↗';}
});
try{const boot=document.getElementById('dashboard-boot');if(boot){const cached=JSON.parse(boot.textContent);if(Array.isArray(cached.repos)){data=cached;$('#language').innerHTML='<option value="">全部语言</option>'+[...new Set(data.repos.map(r=>r.language))].filter(Boolean).sort().map(l=>`<option value="${esc(l)}">${esc(l)}</option>`).join('');render();}}}catch{}
window.compassReady=true;
await load(true);setInterval(()=>{if(!document.hidden)load(true);},300000);
