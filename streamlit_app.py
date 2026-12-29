"""OpenScope: industry discovery and real GitHub rankings."""
import csv,html,io,json
from pathlib import Path
from urllib.parse import quote
import streamlit as st
from data_service import snapshot,filter_repos
from industry import INDUSTRIES,SCENARIOS,industry_for,scenario_for,validate_config
st.set_page_config(page_title='OpenScope · 开源工具发现',page_icon='🧭',layout='wide',initial_sidebar_state='collapsed')
ROOT=Path(__file__).resolve().parent
st.markdown('<style>'+(ROOT/'openscope.css').read_text(encoding='utf-8')+'</style>',unsafe_allow_html=True)
def h(x):return html.escape(str(x or ''),quote=True)
def url(r):return 'https://github.com/'+'/'.join(quote(p,safe='') for p in r['name'].split('/'))
def image(r):return f'https://github.com/{quote(r["name"].split("/")[0])}.png?size=80'
def compact(n):return f'{n/1000000:.1f}m' if abs(n)>=1000000 else f'{n/1000:.1f}k' if abs(n)>=1000 else f'{n:,}'
def save_config():
    value=json.dumps({'categories':st.session_state.categories,'assignments':st.session_state.assignments},ensure_ascii=False,separators=(',',':'))
    if len(value)<12000:st.query_params['classify']=value
    else:st.toast('配置较大，请导出 JSON 保存完整内容。')
def assign(name,key):st.session_state.assignments[name]=st.session_state[key];save_config()
def favorite(name):
    if name in st.session_state.saved:st.session_state.saved.remove(name)
    else:st.session_state.saved.add(name)
    st.query_params['saved']=','.join(sorted(st.session_state.saved))
if 'assignments' not in st.session_state:
    try:config=validate_config(json.loads(st.query_params.get('classify','{}')))
    except (ValueError,TypeError):config={'categories':INDUSTRIES.copy(),'assignments':{}}
    st.session_state.assignments=config['assignments'];st.session_state.categories=config['categories']
if 'saved' not in st.session_state:st.session_state.saved=set(st.query_params.get('saved','').split(','))-{''}
@st.dialog('管理行业分类',width='large')
def manage():
    st.caption('个人配置随链接保存，可复制链接跨设备使用，或导出 JSON。不会修改其他访客的分类。')
    names=st.text_area('行业分类（每行一个）','\n'.join(st.session_state.categories),height=220)
    if st.button('保存分类',type='primary'):
        try:
            config=validate_config({'categories':[n.strip() for n in names.splitlines() if n.strip()],'assignments':st.session_state.assignments})
            st.session_state.categories=config['categories'];save_config();st.rerun()
        except ValueError as e:st.error(str(e))
    config={'categories':st.session_state.categories,'assignments':st.session_state.assignments}
    st.download_button('导出分类配置',json.dumps(config,ensure_ascii=False,indent=2),file_name='openscope-categories.json',mime='application/json')
    upload=st.file_uploader('导入配置',type=['json'])
    if upload and st.button('应用导入配置'):
        try:
            config=validate_config(json.load(upload));st.session_state.categories=config['categories'];st.session_state.assignments=config['assignments'];save_config();st.rerun()
        except (ValueError,TypeError) as e:st.error(str(e))
with st.container(key='topnav'):
    a,b,c,d=st.columns([2.2,3.6,4.2,.6],vertical_alignment='center')
    a.markdown('<div class="brand"><span>◈</span> OpenScope</div>',unsafe_allow_html=True)
    with b:page=st.radio('页面',['行业工具库','热度排行榜'],horizontal=True,label_visibility='collapsed',key='page')
    with c:query=st.text_input('搜索开源项目、用途',placeholder='⌕  搜索开源项目、用途…',label_visibility='collapsed',key='search')
    with d:
        with st.popover('◉',help='我的收藏'):
            st.checkbox('只看我的收藏',key='only_saved');st.caption(f'已收藏 {len(st.session_state.saved)} 项，收藏随链接保存。')
data,transport=snapshot()
if not data:st.error('没有可用快照，请稍后刷新。');st.stop()
if transport['error']:st.warning(transport['error'])
repos=[{**r,'industry':industry_for(r,st.session_state.assignments)} for r in data['repos']]
categories=list(dict.fromkeys(st.session_state.categories+[r['industry'] for r in repos]))
filtered=filter_repos(repos,'total',query=query,saved=st.session_state.saved if st.session_state.get('only_saved') else None)
def cards(items):
    for offset in range(0,len(items),2):
        for col,r in zip(st.columns(2,gap='medium'),items[offset:offset+2]):
            with col:
                with st.container(border=True,key='card-'+r['name']):
                    body,star=st.columns([9,1],vertical_alignment='top')
                    body.markdown(f'<div class="tool-head"><img src="{image(r)}" alt=""><div><a href="{url(r)}" target="_blank" rel="noopener noreferrer">{h(r["name"].split("/")[-1])}</a><span class="language">{h(r.get("language","Unknown"))}</span></div></div>',unsafe_allow_html=True)
                    star.button('★' if r['name'] in st.session_state.saved else '☆',key='fav-'+r['name'],on_click=favorite,args=(r['name'],),help='收藏项目')
                    st.markdown(f'<div class="tool-copy"><b>精简介绍：</b>{h(r.get("introduction") or r.get("description") or "暂无描述")}<br><b>用途场景：</b>{h(r.get("useCases") or "用途待确认，请查看 README。")}</div><div class="tool-foot"><span>★ {r["stars"]:,}</span><a href="{url(r)}" target="_blank" rel="noopener noreferrer">GitHub ↗</a></div>',unsafe_allow_html=True)
if page=='行业工具库':
    side,main=st.columns([1,4],gap='large')
    selected=st.session_state.get('industry',INDUSTRIES[0])
    if selected not in categories:selected=categories[0]
    with side:
        with st.container(border=True,key='industries'):
            st.subheader('行业分类')
            for i,label in enumerate(categories):
                if st.button(f'{["▧","⌘","▤","⊞","◇","▱","✎","♧","▥"][i] if i<9 else "◦"}　{label}　›',key='industry-'+label,type='primary' if selected==label else 'secondary',use_container_width=True):st.session_state.industry=label;st.rerun()
            if st.button('⚙ 管理分类',use_container_width=True):manage()
    with main:
        st.title('行业工具库');st.markdown('<p class="subtitle">按行业与真实业务场景发现开源工具</p>',unsafe_allow_html=True)
        with st.container(border=True,key='library'):
            st.header(selected)
            a,b,c=st.columns([3,1.2,1.2])
            with a:local=st.text_input('行业内搜索',placeholder='⌕ 搜索该行业的开源项目…',label_visibility='collapsed')
            with b:language=st.selectbox('编程语言',['全部语言']+sorted({r.get('language','Unknown') for r in repos}),label_visibility='collapsed')
            with c:order=st.selectbox('排序',['推荐','累计 Star','最近更新'],format_func=lambda x:'排序：'+x,label_visibility='collapsed')
            scenario=st.radio('业务场景',SCENARIOS,horizontal=True,label_visibility='collapsed',key='scenario')
            items=[r for r in filtered if r['industry']==selected and (language=='全部语言' or r.get('language')==language) and (not local or local.casefold() in (r['name']+' '+r.get('introduction','')+' '+r.get('useCases','')).casefold()) and (scenario=='全部' or scenario_for(r)==scenario)]
            items.sort(key=(lambda r:r.get('pushedAt') or '') if order=='最近更新' else (lambda r:r['stars']),reverse=True)
            limit=st.session_state.get('library_limit',12);cards(items[:limit])
            if not items:st.info('没有匹配项目，请调整筛选条件。')
            st.caption(f'显示 {min(limit,len(items))} / {len(items)} 个真实项目 · 推荐当前按累计 Star 排序')
            if limit<len(items) and st.button('显示更多项目',key='more_library'):st.session_state.library_limit=limit+12;st.rerun()
else:
    st.title('热度排行榜');st.markdown('<p class="subtitle">发现正在升温的 GitHub 开源项目</p>',unsafe_allow_html=True)
    with st.container(key='rank-controls'):
        a,b,c,d=st.columns([3.6,1.6,1.6,1.2],vertical_alignment='center')
        with a:period_label=st.radio('排名周期',['每日','每周','每月','每年','累计'],horizontal=True,label_visibility='collapsed',key='period')
        with b:industry=st.selectbox('行业',['全部行业']+categories,label_visibility='collapsed')
        with c:sort=st.selectbox('热度排序',['新增 Star','累计 Star'],label_visibility='collapsed')
        with d:
            if st.button('⚙ 管理分类',use_container_width=True):manage()
    period={'每日':'daily','每周':'weekly','每月':'monthly','每年':'yearly','累计':'total'}[period_label]
    items=filter_repos(filtered,period)
    if industry!='全部行业':items=[r for r in items if r['industry']==industry]
    if sort=='累计 Star':items.sort(key=lambda r:r['stars'],reverse=True)
    meta=data.get('periodMeta',{}).get(period,{})
    st.caption((f'上游实际覆盖 {meta.get("from","未知")} → {meta.get("through","未知")}'+(' · 仅部分年份，非完整全年增长' if meta.get('partial') else '')) if period in ('monthly','yearly') else '真实快照 · 已追踪项目范围，非 GitHub 全站排名 · '+('累计 Star' if period=='total' else '最近 24 小时净增量' if period=='daily' else '最近 7 天净增量'))
    widths=[.5,2.1,2.2,2.2,1.1,1.8]
    with st.container(border=True,key='rank-table'):
        with st.container(key='table-head'):
            for col,label in zip(st.columns(widths),['排名','开源项目','精简介绍','用途场景','热度','行业归类']):col.markdown('**'+label+'**')
        limit=st.session_state.get('rank_limit',20)
        for i,r in enumerate(items[:limit],1):
            with st.container(key='rank-row-'+r['name']):
                cols=st.columns(widths,vertical_alignment='center')
                cols[0].markdown(f'<div class="rank {"top" if i<4 else ""}">{i:02}</div>',unsafe_allow_html=True)
                cols[1].markdown(f'<div class="rank-project"><img src="{image(r)}" alt=""><div><a href="{url(r)}" target="_blank" rel="noopener noreferrer">{h(r["name"].split("/")[-1])}</a><small>{h(r["name"])}</small></div></div>',unsafe_allow_html=True)
                cols[2].markdown(f'<div class="cell-copy">{h(r.get("introduction") or r.get("description") or "暂无描述")}</div>',unsafe_allow_html=True)
                cols[3].markdown(f'<div class="cell-copy">{h(r.get("useCases") or "用途待确认")}</div>',unsafe_allow_html=True)
                g=r.get('growth',{}).get(period,{})
                value=r['stars'] if period=='total' else g['value']
                cols[4].markdown(f'<div class="heat"><span>↗</span> {"+" if period!="total" and value>=0 else ""}{compact(value)}'+('<small>估算</small>' if g.get('estimated') else '')+'</div>',unsafe_allow_html=True)
                options=list(dict.fromkeys(categories+[r['industry']]))
                key='classify-'+r['name']
                cols[5].selectbox('行业归类 '+r['name'],options,index=options.index(r['industry']),label_visibility='collapsed',key=key,on_change=assign,args=(r['name'],key))
        if not items:st.info('当前条件暂无增长记录，可切换累计榜查看。')
    st.caption(f'显示 {min(limit,len(items))} / {len(items)} 个项目')
    if limit<len(items) and st.button('显示更多项目',key='more_rank'):st.session_state.rank_limit=limit+20;st.rerun()
    out=io.StringIO();writer=csv.writer(out);writer.writerow(['排名','项目','精简介绍','用途场景','行业','累计 Star','周期新增'])
    for i,r in enumerate(items,1):
        row=[i,r['name'],r.get('introduction',''),r.get('useCases',''),r['industry'],r['stars'],r.get('growth',{}).get(period,{}).get('value','')]
        writer.writerow(["'"+str(v) if str(v).lstrip().startswith(('=','+','-','@')) else v for v in row])
    st.download_button('↓ 导出当前榜单',('\ufeff'+out.getvalue()).encode('utf-8'),file_name='openscope-ranking.csv',mime='text/csv')
with st.expander('数据来源与说明'):
    st.write(f'快照：{data.get("generatedAt")} · 已载入 {len(repos)} 项。采集目标每小时一次；在线更新由后台检查，重新打开或刷新后显示。')
    if st.button('↻ 检查最新快照'):snapshot(force=True);st.toast('正在后台检查更新，现有数据继续保留。')
    st.write('月年榜按 UTC 自然周期，缺少全年覆盖时标注实际范围。行业与场景为公开描述归纳，个人归类保存在链接和导出配置中。')
    st.markdown('[OSS Radar](https://ossradar.net) · [GitHub 仓库](https://github.com/wilsonchung818-spec/oss-compass)')
