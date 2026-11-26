# hidemyemail-generator · Windows 一体化工具箱

本目录包含 [rtunazzz/hidemyemail-generator](https://github.com/rtunazzz/hidemyemail-generator) Windows 一体化工具箱的文档、一键编译脚本与浏览器 Cookie 扩展安装包。

> ⚠️ 本项目仅用于管理你自己的 iCloud Hide My Email 地址。请遵守 Apple 的服务条款，风险自担。仓库内不包含任何账号数据。

---

## 这个 fork 改了什么

| 位置 | 改动 |
|---|---|
| `src/hidemyemail_generator/toolkit.py` | **新增 Windows 一体化工具箱模块**：将原多脚本流程（首次配置、组模式批量刷号与断点续跑、同步归档与删除对账、Excel CSV 批量改标签/备注、IMAP 收件配置、Netscape Cookie 转换）原生整合进主程序，提供双击中文交互菜单（`0~7`）与 `toolkit` CLI 子命令 |
| `src/hidemyemail_generator/__main__.py` | 启动即启用 Windows UTF-8 控制台（`SetConsoleOutputCP(65001)` + UTF-8 流重配）；无参数双击直接进入一体化菜单，带参数走完整 CLI |
| `src/hidemyemail_generator/hidemyemail.py` | 底层 `_request_json` 针对苹果服务端偶发的瞬态 HTTP 200 JSON 错误（`Cannot connect to iCloud`）增加 `2 秒 → 5 秒` 快速重试（不重试 `-41015` 限速和鉴权错误） |
| `src/hidemyemail_generator/main.py` | 1）修复 `capture-cookie` 在较新 Playwright 下抓不到 Cookie 的问题；2）注册 `toolkit` 子命令并支持传入预热解析的真实 `maildomain_host` 分区；3）修复 Windows 下写入 `emails.txt` 产生 `\r\r\n` 双回车及 `cookies.txt` 编码读取问题 |
| `contrib/windows/build-exe.ps1` & `.github/workflows/windows-toolkit.yml` | 使用 Python 3.12 + PyInstaller（内置 `--python-option "X utf8"`）编译单文件 **`hidemyemail-toolkit.exe`**，彻底消除中文 Windows 下的 GBK/Emoji `UnicodeEncodeError` 崩溃与乱码 |

macOS / Android 用法与上游完全一致，见仓库根目录的 README。

---

## 快速上手（无需 Python，解压即用）

1. 从本 fork 的 [Release](https://github.com/VioletYu915/hidemyemail-generator/releases/latest) 下载 Windows 工具包压缩包（`.zip`，约 15 MB）
2. 解压到任意固定目录（例如 `D:\Tools\hidemyemail\`，路径避免特殊符号）——压缩包内已包含 `hidemyemail-toolkit.exe`、`README.md`、`get-cookies.png` 与 `extensions/` 浏览器扩展安装包
   - *说明：运行后会在程序同目录生成 `config.json`、`hidemyemail.db`、`emails.txt`、`logs/`、`exports/` 等文件，请勿直接解压到桌面或下载目录。*
3. 用 `extensions/` 中附带的浏览器扩展导出 iCloud Cookie，保存为解压目录下的 **`cookies.txt`**（见下一节）
4. 双击 **`hidemyemail-toolkit.exe`**（若 Windows SmartScreen 弹出提示，点「更多信息 → 仍要运行」）：
   - 选 **`1. 首次配置 / 修改配置`**（选国区/国际区、自动校验 Cookie、生成 `config.json`）
   - 选 **`2. 批量刷号 - 新建任务`**（默认 10 个，直接回车或手输目标数即可开始）

---

## 获取 cookies.txt

### 推荐：浏览器扩展导出 Header string

使用 **Get cookies.txt LOCALLY v0.7.2**（开源、本地处理、不上传）。`extensions/` 子目录已附带安装包：

- Chrome / Edge：`extensions/get-cookies.txt-locally_v0.7.2_chrome.zip`
- Firefox：`extensions/get-cookies.txt-locally_v0.7.2_firefox.zip`

**安装（Chrome / Edge，解压加载）**

1. 解压 zip 到一个固定目录（如 `D:\Tools\get-cookies`）
2. 地址栏打开 `chrome://extensions`（Edge 为 `edge://extensions`）
3. 打开右上角「开发者模式」
4. 点「加载已解压的扩展程序」，选择解压后的文件夹（里面应有 `manifest.json`）
5. 可点扩展图标旁的图钉固定到工具栏

**安装（Firefox）**

1. 地址栏打开 `about:debugging#/runtime/this-firefox`
2. 点「临时载入附加组件」，选择解压后的 `manifest.json`
3. 注意：临时载入在浏览器重启后失效；需要长期使用请从 Firefox Add-ons 安装正式版

> 官方来源：<https://github.com/kairi003/Get-cookies.txt-LOCALLY>（也可直接从 Chrome Web Store / Firefox Add-ons 安装）

**导出步骤**

1. 在浏览器登录 `https://www.icloud.com.cn`（国区）或 `https://www.icloud.com`（国际区）
2. 打开扩展，选择 **Export → Header string**
3. 保存为与 `hidemyemail-toolkit.exe` 同级的 **`cookies.txt`**

![使用 Get cookies.txt LOCALLY 导出 Header string](get-cookies.png)

**必须包含的字段**（缺一会认证失败）：

- `X-APPLE-WEBAUTH-TOKEN`
- `X-APPLE-WEBAUTH-USER`
- `X-APPLE-DS-WEB-SESSION-TOKEN`

**其他支持的格式**：

- 单行 Cookie header（`name=value; name2=value2...`）
- `HIDEMYEMAIL_COOKIE_BASE64=<base64>`
- Cookie-Editor 的 JSON 导出
- 浏览器「Copy as cURL」整段命令
- **Netscape 格式**（以 `# Netscape HTTP Cookie File` 开头）：选 `1. 首次配置` 时会自动识别并询问一键转换为单行 Header 格式；也可通过菜单 `7 → 9`（或命令行 `hidemyemail-toolkit.exe toolkit convert-cookies exported.txt`）手动转换

---

## 主菜单功能说明

双击 `hidemyemail-toolkit.exe` 即可打开交互式中文主菜单：

| 序号 | 菜单项 | 说明 |
|---|---|---|
| `1` | 首次配置 / 修改配置 | 选择国区/国际区、检测并转换 Netscape Cookie、调用 `whoami` 校验账号、写入 `config.json` |
| `2` | 批量刷号 - 新建任务 | 按组模式批量生成地址（默认 10 个，支持手输数量；启动前自动预热会话并解析账号真实分区） |
| `3` | 批量刷号 - 续跑上个批次 | 从上次 `Ctrl+C` 暂停或异常中断的批次断点续跑（结合 SQLite `batch` 表精确续跑） |
| `4` | 同步归档（入库/收件/对账/导出） | 依次执行：云端地址入库 → IMAP 收件与验证码提取 → 云端已删地址本地标 `trash` 对账 → 导出 `exports\<年月>\addresses.csv` 与 `messages.csv` |
| `5` | 批量改标签/备注（CSV 模板） | 1）导出 UTF-8 BOM `retag.csv`（Excel 打开不乱码）；2）预览变更（兼容 Excel 另存 GBK）；3）逐条更新云端并同步本地库。规则：`留空=保持，填文字=修改，单个减号=清空` |
| `6` | 配置 IMAP 收件（用于拉取邮件和验证码） | 一次性配置 `@icloud.com` 主邮箱与 Apple 应用专用密码（在 `appleid.apple.com` 生成）并试收校验登录；配好后选项 `4` 即可拉取邮件与提取验证码。**不配置也不影响使用选项 `4` 进行云端地址入库、删除对账和导出地址 CSV，只是会跳过邮件同步（不会导出邮件内容和验证码）** |
| `7` | 实用工具（查看账号/配额/历史/Cookie转换） | 查看当前 Cookie 账号、本地历史验证码、最近收件、本地地址、剩余配额估算、历史批次、云端活跃/停用列表、Netscape Cookie 转换 |
| `0` | 退出 | 退出程序 |

- **如何随时暂停刷号**：刷号运行期间直接按 **`Ctrl+C`**，程序会自动保存进度并将批次标为 `paused`，下次选 **`3. 批量刷号 - 续跑上个批次`** 即可接着刷。
- **日志与导出路径**：
  - 日志：`logs\<日期>-burst\burst.log`、`logs\<日期>\sync.log`
  - 生成地址：`emails.txt`
  - 导出表格：`exports\<年月>\addresses.csv`、`messages.csv`
- **命令行用法**：同时支持全部原生 CLI 子命令和 `toolkit` 命令组，运行 `.\hidemyemail-toolkit.exe --help` 或 `.\hidemyemail-toolkit.exe toolkit --help` 查看。

---

## 限速原理与组模式

苹果对 Hide My Email 的限制约为 **每滚动 60 分钟最多创建 5 个**，且是**计数型**——连发 5 个和一小时内摊开生成 5 个完全等价，第 6 个必被拦（`-41015`），必须从第 5 个完成时刻起冷却满 60 分钟。

因此本工具统一采用**组模式**：

```text
每组生成 5 个（组内随机 30~60 秒） → 冷却 60 分钟 → 下一组 5 个 → …
```

### 异常自动处理

- **冷会话与分区抖动**：刷号启动前自动调用 `validate` 预热会话并解析该账号的真实 `maildomain_host` 分区；若苹果仍偶发返回瞬态 `Cannot connect to iCloud`，底层自动在 **2 秒 → 5 秒**内快速重试。
- **持续网络波动**：若底层快速重试仍未恢复，上层按 **10 秒 → 30 秒 → 60 秒** 阶梯退避自动重试（默认最多 3 次）。
- **撞限速（`-41015`）**：自动冷却 `max(苹果要求, 60 分钟)` 后继续。
- **会话失效**：立即停止并提示重新导出覆盖 `cookies.txt`，更新后选 `3` 续跑即可。

---

## 配置说明（config.json）

首次运行菜单 `1` 自动生成，相对路径均按 EXE 所在目录解析：

| 键 | 默认 | 说明 |
|---|---|---|
| `region` | `china` | `china`（`icloud.com.cn`）或 `global`（`icloud.com`） |
| `cookie_file` | `cookies.txt` | Cookie 文件路径 |
| `inbox_config` | `inbox_config.json` | IMAP 配置文件（由菜单 `6` 生成） |
| `db_file` | `hidemyemail.db` | 本地 SQLite 数据库 |
| `export_dir` / `log_dir` | `exports` / `logs` | CSV 导出与日志目录 |
| `emails_output` | `emails.txt` | 生成的地址追加写入到此文件 |
| `daily_target` | `10` | 每次新建刷号任务的默认数量 |
| `burst_group_size` | `5` | 每组生成数 |
| `burst_group_gap_seconds` | `45` | 组内基础间隔（秒） |
| `burst_group_jitter_seconds` | `15` | 组内抖动幅度 → 默认 `30~60` 秒随机 |
| `cooldown_minutes` | `60` | 组间冷却（分钟） |
| `network_retry_count` | `3` | 上层网络错误最大重试次数 |
| `network_retry_seconds` | `60` | 上层网络重试等待上限（秒） |
| `reconcile_enabled` | `true` | 同步归档时是否执行「云端已删 → 本地标 `trash`」对账 |

---

## 从源码自行编译 EXE（进阶）

如果你希望自行审查源码并重新打包，需要安装 [uv](https://astral.sh/uv)（Python 3.12 会由 `uv` 自动管理）：

```powershell
git clone https://github.com/VioletYu915/hidemyemail-generator.git
cd hidemyemail-generator
powershell -ExecutionPolicy Bypass -File .\contrib\windows\build-exe.ps1
```

编译产物位于 `dist\hidemyemail-toolkit.exe`（自动内置 `--python-option "X utf8"` 与应用图标）。
若需使用 `capture-cookie`（Playwright 自动抓 Cookie），请按源码模式运行：`uv sync --python 3.12 --extra capture` 后执行 `uv run hidemyemail capture-cookie --region china`。

---

## FAQ

**Q：为什么没配过菜单 `6`，进菜单 `7 → 2` 看不到验证码？**
A：`cookies.txt` 只能管理隐藏邮箱地址，读不到邮件内容。必须先运行一次菜单 `6` 配置 `@icloud.com` 邮箱与应用专用密码，之后用菜单 `4` 同步收件，本地才会保存并提取验证码。

**Q：cookie 多久失效一次？**
A：通常数天到数周不等。失效时刷号会提示“会话失效”并停止，用浏览器扩展重新导出覆盖 `cookies.txt` 后选 `3. 续跑上个批次` 即可。

**Q：生成到一半提示到达上限，正常吗？**
A：正常。苹果限制每滚动 60 分钟约 5 个，程序会自动冷却 60 分钟后继续。

**Q：批量改标签/备注会消耗创建配额吗？**
A：不会，仅修改元数据，不影响邮件转发。

**Q：归档时「删除对账」是什么？**
A：对比苹果云端列表与本地库，云端已删除的地址会在本地标记为 `trash`（不会物理删除本地历史记录）。若云端列表拉取不完整会自动跳过，防止误标。

---

## 文件与隐私

**切勿提交或分享以下运行时文件**（`.gitignore` 已忽略）：

- `cookies.txt`（账号凭据）
- `inbox_config.json`（应用专用密码）
- `hidemyemail.db`（本地地址与邮件库）
- `config.json`、`emails.txt`、`burst-state.json`、`burst.pid`、`retag.csv`、`exports/`、`logs/`

---

## 许可与致谢

- 本项目基于 [rtunazzz/hidemyemail-generator](https://github.com/rtunazzz/hidemyemail-generator)（MIT License），保留原许可证与署名
- 本 fork 新增的 Windows 一体化模块与脚本同样以 MIT 协议发布
- 使用本工具产生的任何后果由使用者自行承担
