# OSS Compass · 开源风向标

## OpenScope 界面更新

Streamlit 界面按提供的参考图调整为 OpenScope：顶部双页导航、青绿色选中态、浅蓝灰背景。行业工具库提供左侧行业导航、场景标签、语言筛选、双列项目卡片与收藏；热度排行榜提供项目头像、两条说明、增长值与逐行行业归类。

归类优先级为「个人修改 > 公开描述业务规则 > 技术类别映射 > 待归类」。个人分类与收藏随 URL 参数保存，可复制链接跨设备使用；管理分类支持 JSON 导出、导入。超过链接保存容量时提示导出。不是共享公共分类库，应用不持有写入 GitHub 的密钥。推荐排序目前采用累计 Star。排行继续使用真实快照，不使用 UI 图中的示例数值，保留年榜部分年份和估算标记。

行业数据逻辑：`industry.py`；界面样式：`openscope.css`；主入口仍为 `streamlit_app.py`，正式 Streamlit 地址保持不变。

## Streamlit 版（推荐电脑与手机使用）

入口：`streamlit_app.py`。固定依赖：`requirements.txt`；Python 3.12，主题配置在 `.streamlit/config.toml`。

每个项目新增 `introduction`（精简介绍）、`useCases`（用途场景）和 `explanationSource`（说明来源）。约 180 个项目使用依据原描述编写的针对性中文说明，其余按描述和主题规则归纳；缺少依据的用途明确保留未知。原始 description 保留，便于核对，不把规则推断伪装成项目承诺。

Streamlit 首屏同步读取仓库真实快照，在线检查在服务端后台线程运行，不阻塞页面。主源 raw.githubusercontent.com，备用为 GitHub Contents API；超时、坏数据、失败都保留上次有效快照。每 60 秒刷新显示，网络检查间隔至少 5 分钟。没有数据时给出错误与重试入口。

列表视图完整显示两段介绍，手机可自然换行；电脑可切到表格。筛选与 CSV 导出覆盖两段中文说明。收藏保存在当前会话并编码在 `saved` 查询参数中，可复制链接跨设备使用；即时 GitHub 查询仍展示公开原描述，不虚构尚未整理的中文用途。

本地启动：

```sh
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
python -m unittest discover -s tests -p 'test_*.py'
```

Streamlit Community Cloud 部署：登录 `https://share.streamlit.io/` → Create app → Deploy a public app from GitHub → 仓库 `wilsonchung818-spec/oss-compass` → 分支 `main` → 主文件 `streamlit_app.py` → Python 3.12 → Deploy。应用无需填 Secrets。首次登录或新的 GitHub OAuth 授权可能需要账号所有者完成。

旧 Pages 版也已增加可靠性修复：构建时预渲染前 20 项真实榜单并内嵌完整快照，JS 和依赖采用同一内容哈希命名，避免缓存混用；动态脚本加载失败时保留真实列表并显示错误。不能仅用 HTTP 200 或数据文件存在来判断浏览器交互正常。

---

中文 GitHub 开源项目观察看板，独立仓库、独立 GitHub Pages 部署。

**在线访问：https://wilsonchung818-spec.github.io/oss-compass/**

## 第一版功能

- 每日（24h）、每周（7d）、每月（UTC 自然月）、每年（UTC 自然年）增长排行，以及累计 Star 排行。
- 分类与编程语言筛选、项目搜索、最近 30 天新项目、浏览器本地收藏、CSV 导出。
- 项目详情、真实 Star 历史采样图、元数据和增长各自的来源与时间。
- GitHub 即时搜索：关键词或 GitHub 搜索语法；匿名 API 可能限流，仅返回前 100 项。
- GitHub Actions 目标每小时第 17 分钟更新；网页每 5 分钟检查本站快照，调度可能延迟。
- 支持手机、键盘焦点、原生对话框与减少动画偏好。用户浏览不需密钥。

## 数据架构和限制

```text
OSS Radar 公共 API ── 增长与历史范围 ─┐
                                   ├─ GitHub Actions ─ JSON + 历史快照 ─ GitHub Pages
GitHub REST / GraphQL ─ 仓库当前信息 ─┘
```

前端使用原生 ES Modules、CSS、SVG；采集用 Node 22 内置 fetch，无运行时第三方依赖，无单独服务器或数据库。后续可将采集、快照迁移到 Cloudflare Workers Cron + D1，把更新频率提升到 5–15 分钟；全站历史查询则需要更广的发现策略与长期存储预算。

**范围**：不是 GitHub 全站排名，也不是 GitHub 官方 Trending 公式。GitHub API 按 8 个搜索条件发现热门/新项目，单条件前 100 项，存在重叠、搜索截断与索引延迟。GitHub 发现结果排除 fork、归档和未提供许可证的仓库；OSS Radar 项目遵循其自身精选范围，不保证每个项目都有开源许可证。分类由主题与描述规则自动归类。即时搜索不自动加入服务器追踪；需要长期追踪的项目可扩展采集发现条件。

**增长**：OSS Radar 提供即时可用的有限项目增长数据。每日、每周为滚动窗口，月年采用对应自然周期且通常截至最近一个完成日；其年榜可能只覆盖部分年份，页面必须显示 `from` 和 `dataThrough`，不得称为完整全年新增。标记 `estimated` 的数据始终显示「估算」。月榜前 25、年榜前 50，与日榜前 100 的覆盖不同，不可视为同一全量集合。

自有快照仅对有足够起点历史的仓库计算净增量，允许负增长。起点快照最多偏离周期边界 2 小时，最新快照不超过 2 小时；不满足条件时留空，绝不从累计 Star 推造历史。在已有上游增长时优先保留上游口径，自有快照只补充缺失值。自有历史保留约 400 天，近 8 天按小时、较早按日压缩；较早基线精度受日采样影响，缺少边界附近样本时继续留空。

**时间**：页面发布成功时间不等于每个源的数据时间。来源状态、明细和月年范围均显示原始采样时间。来源请求失败保留旧值，标识降级；小时源超过 3 小时、月年源超过 48 小时提示滞后。若 GitHub 搜索和日周上游同时失败，任务失败并保留既有站点，Actions 提供错误记录。公共 API 无 SLA。

**数据许可与归属**：[OSS Radar](https://ossradar.net) 免费 API 要求回链，页面与此文档均保留。[API 文档](https://ossradar.net/developers)。GitHub 仓库元数据来自[官方 API](https://docs.github.com/en/rest)。外部项目描述及元数据遵循各来源条款，不适用本仓库 MIT 代码许可。

2026-12 核实时，[trending.co 原项目](https://github.com/mitchellfarley/trending) 已归档，数据冻结；[OSSInsight 公共 API](https://ossinsight.io/blog/ossinsight-is-shutting-down) 已停用，因此不作为在线主源。

## 本地运行

```sh
node --version # >= 22
npm test
# 首次采集建议设置 GITHUB_TOKEN（仅在服务端环境），避免匿名限流
npm run collect
npm start # http://127.0.0.1:4173
npm run build # 输出 dist/
```

不将 GitHub token 写入文件、前端、JSON 或日志；Actions 使用仓库自带 `GITHUB_TOKEN`。本地无需安装 npm 依赖。提交初始真实快照，允许无 token 本地直接查看。

## 部署与运维

1. 将仓库的 Settings → Pages → Source 设为 **GitHub Actions**。
2. 允许 Actions 对仓库 Contents 写入；工作流已声明最小所需的 Contents、Pages、OIDC 权限。
3. 推送 main 或手动运行 `Collect data and publish Pages`。采集、测试、保存 JSON、构建与 Pages 发布在同一流水线完成。
4. 定时任务 `17 * * * *`。GitHub 调度可能延迟，公共仓库长期无活动的定时任务也可能被平台禁用，需检查 Actions。

数据快照提交带 `[skip ci]`；默认 `GITHUB_TOKEN` 推送也不会再触发 push 流水线；部署在当前采集流水线内完成，避免循环。完整采集失败阻止新部署，旧站点保留。单源失败但另一个在线时允许降级发布，并展示原始时间。

仓库文件：`app.mjs` / `styles.css` 为前端，`core.mjs` 是共享排名与快照逻辑，`scripts/collect.mjs` 为采集器，`data/dashboard.json` 和 `data/history.json` 保存可追溯数据。

## 后续方向

支持用户增添持续追踪的仓库、固定日期历史榜、跨设备收藏、变化提醒、更多精选集合。若需要真正分钟级更新，使用独立 Cron 服务与数据库，而不是依赖 Pages 的小时任务。
