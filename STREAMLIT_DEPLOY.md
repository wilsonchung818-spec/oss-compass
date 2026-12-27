# Streamlit 发布配置

| 项目 | 值 |
|---|---|
| GitHub 仓库 | `wilsonchung818-spec/oss-compass` |
| 分支 | `main` |
| 入口文件 | `streamlit_app.py` |
| Python | `3.12` |
| 依赖 | `requirements.txt` |
| Secrets | 无需填写 |
| 推荐子域名 | `oss-compass-wilson`（以平台可用性为准） |

进入 [Streamlit Community Cloud](https://share.streamlit.io/)，创建公开 GitHub 应用并填写上表。点击 Deploy 后，等待依赖安装和应用启动。分享平台实际生成的 `.streamlit.app` URL，即可用 PC 与手机打开。

应用读取公共仓库数据，不需要把 GitHub Token 配给 Streamlit。每小时采集继续由 GitHub Actions 负责。

上线验收：首屏显示项目数量和采样时间；列表每项有“精简介绍”“用途场景”；切换日/周/月/年/累计；搜索中文用途；手机列表不横向溢出；导出 CSV 含两条说明。年榜部分覆盖必须保留提示。
