"""OSS Compass: a responsive, snapshot-first Streamlit dashboard."""
from __future__ import annotations
import csv
import html
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st
from data_service import filter_repos, snapshot

st.set_page_config(page_title='OSS Compass · 开源风向标', page_icon='🧭', layout='wide', initial_sidebar_state='collapsed')
ROOT = Path(__file__).resolve().parent
PERIODS = {'每日': 'daily', '每周': 'weekly', '每月': 'monthly', '每年': 'yearly', '累计': 'total'}
GROUPS = {'全部分类': 'all', '人工智能': 'ai', '开发工具': 'dev', 'Web 开发': 'web', '数据与数据库': 'data', '基础设施': 'infra', '移动与桌面': 'mobile', '其他': 'other'}
LABELS = {'daily': '最近 24 小时', 'weekly': '最近 7 天', 'monthly': 'UTC 本自然月', 'yearly': 'UTC 本自然年', 'total': '累计 Star'}

st.markdown('''<style>
.block-container{max-width:1380px;padding-top:2.1rem;padding-bottom:2rem}
[data-testid="stAppViewContainer"]{background:#f6f8f5}
[data-testid="stHeader"]{background:transparent}
h1{font-size:2rem!important;letter-spacing:-1px}h2{font-size:1.22rem!important}h3{font-size:1.05rem!important}
.brand-line{display:flex;align-items:center;gap:12px;font-size:19px;font-weight:700;margin-bottom:24px}.brand-mark{background:#182b20;color:#b8ee7c;border-radius:10px;padding:4px 10px;font-size:24px}.brand-sub{font-size:11px;color:#819378;letter-spacing:2px;font-weight:400;margin-top:2px}
.eyebrow{font-size:10px;letter-spacing:2.4px;color:#7b9372;margin-bottom:8px}
.repo-item{border-bottom:1px solid #e0e8da;padding:21px 0;display:grid;grid-template-columns:37px minmax(0,1fr) 124px;gap:15px}
.repo-rank{font-size:13px;color:#93a486;padding-top:5px}.repo-name{font-size:16px;font-weight:650;color:#30492a!important;text-decoration:none!important;overflow-wrap:anywhere}.repo-name:hover{color:#648d47!important}.repo-explain{font-size:13px;color:#53664a;line-height:1.9;margin-top:7px}.repo-explain b{color:#344c2a;font-weight:550}.repo-meta{font-size:11px;color:#84937a;margin-top:9px;display:flex;gap:13px;flex-wrap:wrap}.repo-score{font-size:20px;color:#527d39;font-weight:600;text-align:right;white-space:nowrap}.repo-score small{font-size:10px;font-weight:400;color:#899d7a;display:block;margin-top:6px}.empty-state{padding:25px;background:white;border:1px solid #e1e8da;border-radius:8px;color:#80916e}
.snapshot-note{font-size:11px;color:#809374;padding-bottom:15px;border-bottom:1px solid #dfe7d8;margin-bottom:18px}.scope{font-size:12px;line-height:1.8;color:#778c69;background:#edf3e7;padding:11px 14px;border-left:3px solid #9fc176;margin:12px 0}.footer{border-top:1px solid #dce6d5;margin-top:25px;padding-top:16px;font-size:11px;color:#8b9b7b}.footer a{color:#64844e}
[data-testid="stMetricValue"]{font-size:1.9rem!important}[data-testid="stMetricLabel"] p{font-size:12px!important;color:#7b906d}
@media(max-width:640px){.block-container{padding:1.3rem 1rem}.brand-line{margin-bottom:18px}h1{font-size:1.6rem!important}.repo-item{grid-template-columns:26px minmax(0,1fr);gap:7px;padding:19px 0}.repo-score{grid-column:2;text-align:left;font-size:17px;margin-top:3px}.repo-score small{display:inline;margin-left:10px}.repo-name{font-size:15px}.repo-explain{font-size:13px}.scope{font-size:11px}[data-testid="stMetricValue"]{font-size:1.55rem!important}[data-testid="stHorizontalBlock"]{gap:.7rem}}
</style>''', unsafe_allow_html=True)

def h(value):
    return html.escape(str(value or ''), quote=True)

def url(name):
    return 'https://github.com/' + '/'.join(quote(p, safe='') for p in name.split('/'))

def date_label(value):
    if not value:
        return '未提供'
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00')).strftime('%Y-%m-%d %H:%M UTC')
    except (ValueError, TypeError):
        return str(value)

def age_hours(value):
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(value.replace('Z', '+00:00'))).total_seconds()/3600
    except (ValueError, TypeError, AttributeError):
        return float('inf')

def signed(value):
    return '—' if value is None else f'{value:+,}'

def csv_export(repos, period):
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(['排名','项目','精简介绍','用途场景','语言','累计 Star','周期新增','增长来源','增长采样时间','是否估算','说明来源'])
    for i, r in enumerate(repos, 1):
        g = r.get('growth', {}).get(period if period != 'total' else 'daily', {})
        row = [i,r['name'],r.get('introduction',''),r.get('useCases',''),r.get('language',''),r['stars'],g.get('value',''),g.get('source',''),g.get('at',''),'是' if g.get('estimated') else '否',r.get('explanationSource','')]
        writer.writerow(["'"+str(v) if re.match(r'^\s*[=+@\-]', str(v)) else v for v in row])
    return ('\ufeff' + out.getvalue()).encode('utf-8')

@st.cache_data(ttl=600, show_spinner=False)
def search_github(query):
    q = query.strip().removeprefix('repo:').removeprefix('https://github.com/').rstrip('/')
    exact = re.fullmatch(r'[\w.-]+/[\w.-]+', q)
    endpoint = f'https://api.github.com/repos/{q}' if exact else 'https://api.github.com/search/repositories?q='+quote(query+' archived:false fork:false')+'&sort=stars&per_page=50'
    with urlopen(Request(endpoint, headers={'User-Agent':'OSS-Compass/2.0'}), timeout=10) as response:
        data = json.load(response)
    return [data] if exact else data.get('items', [])

@st.dialog('项目详情', width='large')
def show_detail(repo):
    st.subheader(repo['name'])
    st.markdown(f"**精简介绍：** {repo.get('introduction') or repo.get('description') or '尚未提供'}")
    st.markdown(f"**用途场景：** {repo.get('useCases') or '用途资料不足，请查看 README。'}")
    st.caption(repo.get('explanationSource') or '项目原描述')
    c1,c2,c3=st.columns(3)
    c1.metric('累计 Star',f"{repo['stars']:,}")
    c2.metric('Fork',f"{repo['forks']:,}" if repo.get('forks') is not None else '—')
    c3.metric('最近 24h',signed(repo.get('growth',{}).get('daily',{}).get('value')))
    st.caption(f"元数据：{repo.get('metadataSource','公开快照')} · {date_label(repo.get('updatedAt'))} · 许可证：{repo.get('license') or '未提供'}")
    if repo.get('description'):
        with st.expander('项目原描述'):
            st.write(repo['description'])
    history_path=ROOT/'data/history.json'
    try:
        points=json.loads(history_path.read_text(encoding='utf-8')).get(repo['name'],[])
    except (OSError, ValueError):
        points=[]
    if len(points)>=2:
        st.caption('自有真实 Star 快照，不补造缺失日期。')
        frame=pd.DataFrame({'时间':[pd.to_datetime(p['t']) for p in points],'Star':[p['s'] for p in points]})
        st.line_chart(frame,x='时间',y='Star',color='#799f50')
    else:
        st.info('自有历史采样仍在积累。')
    st.link_button('打开 GitHub ↗',url(repo['name']),use_container_width=True)
    is_saved=repo['name'] in st.session_state.favorites
    if st.button('★ 取消收藏' if is_saved else '☆ 收藏项目',use_container_width=True):
        if is_saved: st.session_state.favorites.discard(repo['name'])
        else: st.session_state.favorites.add(repo['name'])
        if st.session_state.favorites: st.query_params['saved']=','.join(sorted(st.session_state.favorites))
        elif 'saved' in st.query_params: del st.query_params['saved']
        st.rerun()

if 'favorites' not in st.session_state:
    st.session_state.favorites={name for name in st.query_params.get('saved','').split(',') if re.fullmatch(r'[\w.-]+/[\w.-]+',name)}

st.markdown('<div class="brand-line"><span class="brand-mark">↗</span><div>OSS Compass<div class="brand-sub">开源风向标 · STREAMLIT</div></div></div>',unsafe_allow_html=True)
st.markdown('<div class="eyebrow">OPEN SOURCE INTELLIGENCE</div>',unsafe_allow_html=True)
st.title('开源项目趋势看板')
st.caption('查看真实增长、读懂项目用途。电脑与手机使用同一个地址。')

with st.sidebar:
    st.subheader('工作区')
    view=st.radio('页面',['趋势看板','我的收藏','新项目发现'],label_visibility='collapsed')
    st.caption('收藏随当前链接保存，复制带 saved 参数的链接可在其他设备继续查看。')
    st.divider()
    st.markdown('**数据来源**')
    st.markdown('[OSS Radar](https://ossradar.net) · [GitHub API](https://docs.github.com/en/rest)')
    st.link_button('独立 GitHub 仓库 ↗','https://github.com/wilsonchung818-spec/oss-compass')

@st.fragment(run_every='60s')
def dashboard():
    data, transport=snapshot()
    if not data:
        st.error('没有可用快照。请检查仓库 data/dashboard.json；网络更新会在后台继续尝试。')
        if st.button('重试读取数据'): snapshot(force=True)
        return
    if transport['error']: st.warning(transport['error'])
    if age_hours(data.get('generatedAt'))>3:
        st.warning('当前显示较早的真实快照。自动更新可能延迟，请查看下方采样时间。')
    st.markdown(f'<div class="snapshot-note">已载入 {len(data["repos"]):,} 个项目 · 快照 {h(date_label(data.get("generatedAt")))} · {"正在后台检查更新" if transport["running"] else "后台每 5 分钟检查更新"}</div>',unsafe_allow_html=True)
    c1,c2=st.columns([5,1])
    with c1:
        period_label=st.radio('排名周期',list(PERIODS),horizontal=True,label_visibility='collapsed',key='period')
    with c2:
        if st.button('↻ 刷新',use_container_width=True):
            snapshot(force=True)
            st.toast('正在后台检查新快照，现有数据继续保留。')
    period=PERIODS[period_label]
    a,b,c=st.columns([2,2,4])
    with a: category=GROUPS[st.selectbox('分类',list(GROUPS),key='category')]
    with b: language=st.selectbox('语言',['全部语言']+sorted({r.get('language','Unknown') for r in data['repos']}),key='language')
    with c: query=st.text_input('筛选项目','',placeholder='搜索名称、中文介绍、用途或主题',key='query')
    saved=st.session_state.favorites if view=='我的收藏' else None
    repos=filter_repos(data['repos'],period,category,'' if language=='全部语言' else language,query,saved,view=='新项目发现')
    meta=data.get('periodMeta',{}).get(period,{})
    if period in ('monthly','yearly'):
        scope=f'{LABELS[period]} · 上游实际覆盖 {meta.get("from","暂无起点")} → {meta.get("through","暂无截止日期")}'
        if meta.get('partial'): scope+=' · 仅部分年份，不是完整全年'
    elif period=='total': scope='已追踪项目的累计 Star，不代表 GitHub 全站排名。'
    else: scope=f'{LABELS[period]}净增量 · 上游采样 {date_label(meta.get("at"))} · 估算值单独标注'
    st.markdown(f'<div class="scope">{h(scope)}</div>',unsafe_allow_html=True)
    m1,m2,m3=st.columns(3)
    m1.metric('当前榜单',f'{len(repos):,} 项')
    total=sum(r['stars'] if period=='total' else r['growth'][period]['value'] for r in repos)
    m2.metric('累计 Star 合计' if period=='total' else '本周期净新增',f'{total:,}' if period=='total' else f'{total:+,}')
    m3.metric('收藏',f'{len(st.session_state.favorites)} 项')
    if not repos:
        st.info('当前条件没有可用项目。增长历史尚不足的项目不会进入增长榜，可切换「累计」查看。' if view!='我的收藏' else '收藏列表为空或当前周期没有增长记录。可在项目详情中添加收藏，再切换累计查看。')
    else:
        st.subheader('项目排行榜')
        with st.expander('查看 Top 10 增长分布'):
            frame=pd.DataFrame({'项目':[r['name'].split('/')[-1] for r in repos[:10]],'Star':[r['stars'] if period=='total' else r['growth'][period]['value'] for r in repos[:10]]})
            st.bar_chart(frame,x='项目',y='Star',color='#86a95a',horizontal=True)
        display=st.radio('展示方式',['项目列表','数据表格'],horizontal=True,key='display')
        count=st.selectbox('展示数量',[20,50,100,len(repos)] if len(repos)>100 else [20,50,100],key='count')
        if display=='数据表格':
            rows=[]
            for i,r in enumerate(repos[:count],1):
                growth=r.get('growth',{}).get(period if period!='total' else 'daily',{})
                rows.append({'排名':i,'项目':r['name'],'精简介绍':r.get('introduction') or r.get('description') or '暂无描述','用途场景':r.get('useCases') or '请查看 README','语言':r.get('language','Unknown'),'累计 Star':r['stars'],'周期新增':growth.get('value'),'估算':'是' if growth.get('estimated') else '否','GitHub':url(r['name'])})
            st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True,column_config={'GitHub':st.column_config.LinkColumn('GitHub',display_text='打开 ↗'),'精简介绍':st.column_config.TextColumn(width='large'),'用途场景':st.column_config.TextColumn(width='large')})
        else:
            markup=[]
            for i,r in enumerate(repos[:count],1):
                g=r.get('growth',{}).get(period if period!='total' else 'daily',{})
                score=f'{r["stars"]:,}' if period=='total' else signed(g.get('value'))
                note='累计 Star' if period=='total' else '新增 Star'+(' · 估算' if g.get('estimated') else '')
                intro=r.get('introduction') or r.get('description') or '暂无描述'
                use=r.get('useCases') or '用途资料不足，请查看 README。'
                mark=' ★' if r['name'] in st.session_state.favorites else ''
                markup.append(f'<article class="repo-item"><div class="repo-rank">{i:02}</div><div><a class="repo-name" href="{url(r["name"])}" target="_blank" rel="noopener noreferrer">{h(r["name"])}{mark} ↗</a><div class="repo-explain"><b>精简介绍</b>　{h(intro)}<br><b>用途场景</b>　{h(use)}</div><div class="repo-meta"><span>{h(r.get("language","Unknown"))}</span><span>★ {r["stars"]:,}</span><span title="{h(r.get("explanationSource"))}">说明依据公开资料</span></div></div><div class="repo-score">{score}<small>{note}</small></div></article>')
            st.markdown(''.join(markup),unsafe_allow_html=True)
        st.caption(f'显示 {min(count,len(repos))} / {len(repos)} 项。规则归纳的说明仅供快速了解，具体能力以 README 为准。')
        st.download_button('↓ 导出当前完整榜单 CSV',csv_export(repos,period),file_name=f'oss-compass-{period}.csv',mime='text/csv')
        selected=st.selectbox('选择项目查看详情 / 收藏',[r['name'] for r in repos],index=None,placeholder='选择一个项目…',key='detail_select')
        if selected and st.button('查看项目详情',key='open_detail'):
            show_detail(next(r for r in repos if r['name']==selected))
    with st.expander('在 GitHub 精确查询其他项目'):
        with st.form('github-search'):
            search=st.text_input('项目地址、owner/repo 或关键词',placeholder='例如 facebook/react')
            submit=st.form_submit_button('查询 GitHub')
        if submit and search.strip():
            try:
                results=search_github(search)
                if not results: st.info('没有匹配的仓库。')
                for r in results[:10]:
                    st.markdown(f'**[{r["full_name"]}]({url(r["full_name"])})** · ★ {r["stargazers_count"]:,}')
                    st.write(r.get('description') or '项目未提供描述。')
                    st.caption('即时查询的原描述；尚未生成中文归纳，也未加入服务器长期追踪。')
            except Exception:
                st.error('GitHub 查询暂时不可用，可能为限流或网络超时。已有榜单不受影响。')
    with st.expander('数据来源、更新时间与口径'):
        st.write('每日 / 每周为滚动 24 小时 / 7 天；月 / 年按 UTC 自然周期。年榜若缺少全年历史会标注实际覆盖范围。只在具备真实起点快照时计算增长，缺失历史不推造。')
        st.write('仓库内置快照保证首屏有数据；在线快照由服务端后台获取，失败保留现有数据。界面每 60 秒更新，网络检查间隔至少 5 分钟；采集目标每小时一次，调度可能延迟。')
        st.write('精简介绍与用途场景依据项目公开描述整理；部分为按主题自动归纳，详情中显示说明来源。不确定的用途保留未知。')
        for name, source in data.get('sources',{}).items():
            stale=age_hours(source.get('at'))>(48 if name in ('monthly','yearly') else 3)
            st.caption(f'{name} · {"请求成功" if source.get("ok") else "采集降级"} · {date_label(source.get("at"))}'+(' · 数据滞后' if stale else ''))
    st.markdown('<div class="footer">OSS Compass · 数据来自 <a href="https://ossradar.net" target="_blank">OSS Radar</a> 与 GitHub API。非 GitHub 官方榜单。</div>',unsafe_allow_html=True)

dashboard()
