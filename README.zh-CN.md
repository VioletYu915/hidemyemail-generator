<p align="center">
  <img width="180" src="docs/app-icon.png" alt="HideMyEmail Generator 应用图标">
</p>

<h1 align="center">HideMyEmail Generator</h1>

<p align="center">
  通过原生 macOS 应用、可选 Android 配套客户端或本地命令行生成、保留和管理 iCloud「隐藏邮件地址」。
  <br>
  包含 macOS 原生登录、Android 客户端、Windows 启动器、iCloud 中国区支持和本地收件台。
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2ea44f"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-3776ab?logo=python&logoColor=white">
  <a href="../../releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/rtunazzz/hidemyemail-generator?logo=github"></a>
  <a href="../../releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/rtunazzz/hidemyemail-generator/total?logo=github"></a>
</p>

<p align="center">
  <a href="./README.md">English</a>
  ·
  <strong>简体中文</strong>
  ·
  <a href="./README.ru.md">Русский</a>
</p>

> 需要有效的 iCloud+ 订阅，才能生成「隐藏邮件地址」。

## Windows 一体化工具箱（fork）

<p align="center">
  <a href="https://github.com/VioletYu915/hidemyemail-generator/releases/latest"><strong>下载 hidemyemail-toolkit.exe（Windows 单文件）</strong></a>
</p>

本 fork 已将 Windows 端的全部常用工作流原生整合进**单个可执行文件 `hidemyemail-toolkit.exe`（约 15 MB，无需 Python，也无需额外 `.bat` / PowerShell 脚本）**，放到独立空文件夹双击即可通过中文交互菜单一站式使用：

- **编译期内置 UTF-8 模式（`-X utf8`）**：彻底解决中文 Windows 下输出中文、Emoji（如 `:star:`）或重定向日志时触发 `UnicodeEncodeError: 'gbk'` 崩溃和乱码的问题。
- **进程内直调 + 完整 `main` 能力**：刷号不再反复重启进程（零启动开销），原生支持 SQLite `batch` 精确批次记账、`quota` 配额估算和 `update-metadata --db-file`。
- **会话预热 + 真实分区解析 + 瞬态自愈**：刷号前自动校验并解析账号真实 `maildomain_host` 分区，遇到苹果服务端偶发的瞬态 `Cannot connect to iCloud` 自动短退避重试（`2 秒 → 5 秒`）。
- **统一组模式**：每组 5 个、组内随机等待 **30~60 秒**、每满 5 个冷却 **60 分钟**；默认生成 10 个（启动时直接回车或手输目标数），运行中随时按 **`Ctrl+C`** 安全暂停并保存进度，下次一键续跑。

### 快速开始（Windows）

1. 从本 fork 的 [Release](https://github.com/VioletYu915/hidemyemail-generator/releases/latest) 下载 **`hidemyemail-toolkit.exe`**，放进一个**单独的空文件夹**（例如 `D:\Tools\hidemyemail\`，路径避免特殊符号；运行后会在同目录生成配置、数据库与日志，请勿直接放桌面或下载目录）。
2. 安装 **Get cookies.txt LOCALLY** 浏览器扩展并导出 iCloud Cookie（见下），保存为同目录下的 **`cookies.txt`**（必须包含 `X-APPLE-WEBAUTH-TOKEN`、`X-APPLE-WEBAUTH-USER`、`X-APPLE-DS-WEB-SESSION-TOKEN`）。
3. 双击 **`hidemyemail-toolkit.exe`**（若 Windows SmartScreen 弹出提示，点「更多信息 → 仍要运行」）：先选 **`1. 首次配置 / 修改配置`** 完成区域选择与 Cookie 验证，再选 **`2. 批量刷号 - 新建任务`** 即可开始。

### 安装扩展与获取 `cookies.txt`

推荐使用开源、完全本地处理不上传数据的 **Get cookies.txt LOCALLY**：

- **Chrome / Edge（Chrome Web Store）**：<https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc>
- **Firefox（Mozilla Add-ons）**：<https://addons.mozilla.org/firefox/addon/get-cookies-txt-locally/>
- **GitHub 官方仓库（源码 / 离线安装包）**：<https://github.com/kairi003/Get-cookies.txt-LOCALLY>
  - **离线包安装方法**（从上方 GitHub 的 Releases 下载对应浏览器 `.zip` 并解压到固定目录）：
    - **Chrome / Edge**：打开 `chrome://extensions`（Edge 为 `edge://extensions`）→ 开启右上角「开发者模式」→ 点「加载已解压的扩展程序」→ 选择解压后的文件夹（内含 `manifest.json`）。
    - **Firefox**：打开 `about:debugging#/runtime/this-firefox` → 点「临时载入附加组件」→ 选择解压后的 `manifest.json`（仅临时生效，长期使用建议从 Firefox Add-ons 安装）。

**导出步骤**

1. 在浏览器登录 `https://www.icloud.com.cn`（国区）或 `https://www.icloud.com`（国际区）
2. 打开扩展，选择 **Export → Header string**
3. 保存为与 `hidemyemail-toolkit.exe` 同级的 **`cookies.txt`**（单行文本）

[![get-cookies.png](https://i.postimg.cc/Rhg9X0Pm/get-cookies.png)](https://postimg.cc/hQQHGKWZ)

程序同样支持 `HIDEMYEMAIL_COOKIE_BASE64=...`、Cookie-Editor JSON 导出、浏览器 Copy as cURL；若导出的是 Netscape 格式（以 `# Netscape HTTP Cookie File` 开头），选 `1. 首次配置` 时会自动识别并提示一键转换，也可在菜单 `7 → 9` 中直接转换为单行 Header 格式。

### 主菜单功能一览

双击 `hidemyemail-toolkit.exe` 即可打开中文交互主菜单（全部功能也支持 `hidemyemail-toolkit.exe toolkit --help` 命令行调用）：

| 菜单项 | 作用 |
|---|---|
| `1. 首次配置 / 修改配置` | 选择国区/国际区、检测并转换 Netscape Cookie、校验账号、生成 `config.json` |
| `2. 批量刷号 - 新建任务` | 按组模式批量生成（默认 10 个，可手输数量；启动前自动预热会话并解析真实分区；随时按 `Ctrl+C` 安全暂停） |
| `3. 批量刷号 - 续跑上个批次` | 从上次 `Ctrl+C` 暂停或异常中断的批次断点续跑（结合 SQLite `batch` 表精确续跑） |
| `4. 同步归档（入库/收件/对账/导出）` | 云端地址入库 → IMAP 收件与验证码提取 → 云端已删地址本地标 `trash` 对账 → 导出月度 CSV |
| `5. 批量改标签/备注（CSV 模板）` | 导出 UTF-8 BOM `retag.csv`（Excel 不乱码）→ 预览变更（兼容 GBK）→ 批量更新云端并同步本地库；规则：`留空=保持，填文字=修改，单个减号=清空` |
| `6. 配置 IMAP 收件（用于拉取邮件和验证码）` | 一次性配置 `@icloud.com` 邮箱与应用专用密码以启用收件与验证码提取；**不配置也不影响选项 `4` 归档对账与导出地址，仅跳过邮件和验证码同步** |
| `7. 实用工具（查看账号/配额/历史/Cookie转换）` | 查看当前账号、本地历史验证码/收件、本地地址、配额估算、历史批次、云端列表、Netscape Cookie 转换 |

### 节奏与限速说明

苹果对地址创建采用 **滚动 60 分钟计数**：一次连发 5 个和每小时摊开生成 5 个，可用额度完全一样——第 5 个之后必被拦（`-41015`），必须从第 5 个的时间点起冷却满 60 分钟才能再创建。因此本工具统一采用**组模式**：

```text
每组生成 5 个（组内随机 30~60 秒） → 冷却 60 分钟 → 下一组 5 个 → …
```

<details>
<summary><strong>展开查看：异常自动处理、日志与导出路径</strong></summary>

- **冷会话与分区抖动**：刷号启动前自动调用 `validate` 预热会话并解析该账号的真实 `maildomain_host` 分区；若苹果仍偶发返回瞬态 `Cannot connect to iCloud`，底层自动在 **2 秒 → 5 秒**内快速重试。
- **持续网络波动**：若底层快速重试仍未恢复，上层按 **10 秒 → 30 秒 → 60 秒** 阶梯退避自动重试（默认最多 3 次）。
- **撞限速（`-41015`）**：自动冷却 `max(苹果要求, 60 分钟)` 后继续。
- **会话失效**：立即停止并提示重新导出覆盖 `cookies.txt`，更新后选 `3. 续跑上个批次` 即可。
- **运行时产出路径**（均位于 EXE 同目录）：
  - 生成地址：`emails.txt`
  - 本地数据库：`hidemyemail.db`
  - 运行日志：`logs\<日期>-burst\burst.log`、`logs\<日期>\sync.log`
  - 导出表格：`exports\<年月>\addresses.csv`、`messages.csv`

</details>

<details>
<summary><strong>展开查看：config.json 配置项说明</strong></summary>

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

</details>

<details>
<summary><strong>展开查看：常见问题 FAQ</strong></summary>

- **Q：为什么没配过菜单 `6`，进菜单 `7 → 2` 看不到验证码？**
  A：`cookies.txt` 只能管理隐藏邮箱地址，读不到邮件内容。必须先运行一次菜单 `6` 配置 `@icloud.com` 邮箱与应用专用密码，之后用菜单 `4` 同步收件，本地才会保存并提取验证码（不配置也不影响菜单 `4` 归档对账与导出地址）。
- **Q：Cookie 多久失效一次？**
  A：通常数天到数周不等。失效时刷号会提示“会话失效”并停止，用浏览器扩展重新导出覆盖 `cookies.txt` 后选 `3. 续跑上个批次` 即可。
- **Q：生成到一半提示到达上限，正常吗？**
  A：正常。苹果限制每滚动 60 分钟约 5 个，程序会自动冷却 60 分钟后继续。
- **Q：批量改标签/备注会消耗创建配额吗？**
  A：不会，仅修改元数据，不影响邮件转发。
- **Q：归档时「删除对账」是什么？**
  A：对比苹果云端列表与本地库，云端已删除的地址会在本地标记为 `trash`（不会物理删除本地历史记录）。若云端列表拉取不完整会自动跳过，防止误标。

</details>

<details>
<summary><strong>展开查看：本 fork 改动清单与从源码自行编译</strong></summary>

| 位置 | 改动 |
|---|---|
| `src/hidemyemail_generator/toolkit.py` | 新增 Windows 一体化工具箱模块（中文主菜单 `0~7` + `toolkit` CLI 全套工作流） |
| `src/hidemyemail_generator/__main__.py` | 启动即启用 Windows UTF-8 控制台（`SetConsoleOutputCP(65001)` + UTF-8 流重配）；无参数双击进菜单，带参数走 CLI |
| `src/hidemyemail_generator/hidemyemail.py` | 底层 `_request_json` 针对苹果瞬态 `Cannot connect to iCloud` 增加 `2 秒 → 5 秒` 快速重试 |
| `src/hidemyemail_generator/main.py` | 修复 Playwright `capture-cookie`；注册 `toolkit` 子命令并支持传入预热解析分区；修复 Windows `emails.txt` 双回车问题 |
| `scripts/build-windows-exe.ps1` & `.github/workflows/windows-toolkit.yml` | Python 3.12 + PyInstaller（内置 `--python-option "X utf8"`）一键编译单文件 EXE |

如需自行审查源码并重新编译（需先安装 [uv](https://astral.sh/uv)）：

```powershell
git clone https://github.com/VioletYu915/hidemyemail-generator.git
cd hidemyemail-generator
powershell -ExecutionPolicy Bypass -File .\scripts\build-windows-exe.ps1
```

编译产物位于 `dist\hidemyemail-toolkit.exe`。如需使用 `capture-cookie` 自动抓 Cookie，请按源码模式运行：`uv sync --python 3.12 --extra capture` 后执行 `uv run hidemyemail capture-cookie --region china`。

</details>

> ⚠️ Cookie 等于账号的完整网页访问权；`cookies.txt`、`inbox_config.json`、`config.json`、`hidemyemail.db`、`emails.txt`、`logs/`、`exports/` 等本机运行文件切勿分享或提交到 Git（`.gitignore` 已覆盖）。

> 本节以下均为上游项目文档（macOS、Android、命令行）。

## 应用预览

<p align="center">
  <a href="https://github.com/rtunazzz/hidemyemail-generator/releases/latest/download/HideMyEmail-Generator-macOS-Apple-Silicon.dmg"><strong>下载 Apple 芯片版（.dmg）</strong></a>
  ·
  <a href="https://github.com/rtunazzz/hidemyemail-generator/releases/latest/download/HideMyEmail-Generator-macOS-Intel.dmg"><strong>下载 Intel 版（.dmg）</strong></a>
</p>

<p align="center">
  <img width="100%" src="docs/screenshots/generate.png" alt="在原生 macOS 应用中生成隐藏邮件地址">
</p>

- 使用自定义标签，一次生成一个或一批地址。
- 复制单个地址、复制全部地址，或导出本地历史记录。
- 安排大批量生成；遇到 Apple 频率限制时自动暂停并恢复。
- 使用原生 iCloud 登录，将会话保存在钥匙串，并随时查看连接状态。
- 地址历史仅保存在本机，应用不收集遥测数据。

<p align="center">
  <img width="49%" src="docs/screenshots/emails.png" alt="包含复制和导出功能的本地地址历史">
  <img width="49%" src="docs/screenshots/scheduler.png" alt="可感知频率限制的定时生成">
</p>

## 目录

- [Windows 工具包（fork）](#windows-工具包fork)
- [应用预览](#应用预览)
- [功能亮点](#功能亮点)
- [快速开始](#快速开始)
- [macOS 应用](#macos-应用)
- [Android 应用](#android-应用)
- [Windows 启动器](#windows-启动器)
- [命令行用法](#命令行用法)
- [Cookie 管理](#cookie-管理)
- [本地收件台和验证码](#本地收件台和验证码)
- [配置](#配置)
- [本地文件](#本地文件)
- [故障排查](#故障排查)
- [安全和隐私](#安全和隐私)
- [频率限制](#频率限制)
- [免责声明](#免责声明)
- [致谢](#致谢)
- [许可证](#许可证)

## 功能亮点

| 功能 | 说明 |
| --- | --- |
| 生成地址 | 按指定标签创建并保留 iCloud「隐藏邮件地址」。 |
| 查看地址 | 查看使用中或已停用的隐藏邮件地址。 |
| 查看账号 | 显示当前 Cookie 对应的 Apple ID、DSID、用户分区和功能可用性。 |
| iCloud 中国区 | 使用 `icloud.com.cn` 的 Origin、校验接口和 maildomain 主机。 |
| 分区检测 | 从捕获请求或账号校验结果推导正确的 `pNNN-maildomainws` 主机。 |
| 原生 macOS 应用 | 批量生成、浏览并导出本地历史记录，并在遇到频率限制时自动等待。 |
| Android 应用 | 为 Android 用户提供国际区/中国区 iCloud、地址生成和本地状态管理。 |
| Windows 启动器 | 双击即可生成、查看和管理 Cookie。 |
| 双语界面 | 启动器和 CLI 帮助包含英文和简体中文。 |
| 自动捕获 Cookie | 打开 iCloud+，点击「隐藏邮件地址」，捕获应用请求并保存 Cookie。 |
| 本地收件台 | 通过 IMAP 拉取转发邮件，并在本地提取验证码。 |
| 状态管理 | 将地址标记为 `unused`、`used` 或 `trash`。 |
| 表格导出 | 导出本地地址和邮件数据，便于表格管理。 |

## 快速开始

### 下载预构建二进制

从[上游最新发行版](https://github.com/rtunazzz/hidemyemail-generator/releases/latest)下载独立二进制文件，无需安装 Python 或 `uv`。

- **Windows：** 从本 fork 的 [Release](../../releases/latest) 下载 Windows 工具包压缩包（内含 exe、启动脚本和 cookie 扩展），解压到任意目录后双击 `setup.bat`。命令行用法：在解压目录运行 `hidemyemail-windows.exe --help`。
- **macOS 应用：** M 系列 Mac 下载
  [Apple 芯片版 DMG](https://github.com/rtunazzz/hidemyemail-generator/releases/latest/download/HideMyEmail-Generator-macOS-Apple-Silicon.dmg)，
  Intel Mac 下载
  [Intel 版 DMG](https://github.com/rtunazzz/hidemyemail-generator/releases/latest/download/HideMyEmail-Generator-macOS-Intel.dmg)。
  首次启动时，请在访达中右键点击应用并选择**打开**。
- **macOS 命令行：** Apple 芯片下载 `hidemyemail-macos`，Intel 下载
  `hidemyemail-macos-x86_64`。执行 `chmod +x` 后从终端运行。
- **Android 应用：** 构建 [`android/`](android/) 目录中的源码。

原生应用会在登录后捕获自己的 iCloud 会话。预构建的命令行二进制仍需手动获取
Cookie；自动获取（Playwright）仅在源码运行时可用。

### 源码运行

```bash
git clone https://github.com/rtunazzz/hidemyemail-generator.git
cd hidemyemail-generator
uv sync --python 3.12
```

Windows 下双击 `start-hidemyemail.bat`。直接使用命令行：

```bash
uv run hidemyemail --help
```

## macOS 应用

应用需要 macOS 13 或更高版本，并内置命令行辅助程序，无需安装 Python 或
`uv`。

1. 打开应用并选择 **Connect iCloud**。
2. 完成 Apple 系统账号提示或备用登录表单。会话验证成功后，登录窗口会自动关闭。
3. 使用 **Generate** 生成一个或一批地址，在 **Emails** 中查看、复制和导出，
   或使用 **Scheduler** 按设定间隔持续生成。

会话会在本地验证并存储到 macOS 钥匙串。每次调用辅助程序时，会话只会通过仅限
当前用户读取的临时文件传递，并在调用后立即删除。生成记录存储在本机。

如果 Apple 限制生成频率，应用会保留已完成的地址、显示倒计时，并在至少 30 分钟
后自动重试；调度运行期间需要保持应用开启。

## Android 应用

可选 Android 客户端支持 Android 6.0（API 23）及以上版本，为 Android 用户提供
管理自己 iCloud+「隐藏邮件地址」的移动端界面。它支持国际区和中国大陆区 iCloud、
原始 `Cookie` Header 或浏览器 **Copy as cURL** 导入、账号校验、地址生成、使用中/
已停用地址列表、标签和备注编辑、停用/重新启用，以及本地 `unused` / `used` / `trash`
状态管理。界面提供英文和简体中文资源，并会跟随设备语言。

在本仓库中构建：

```bash
cd android
bash ./gradlew testDebugUnitTest
bash ./gradlew assembleDebug
```

Windows 下使用 `./gradlew.bat`。生成的 Debug APK 位于
`android/app/build/outputs/apk/debug/app-debug.apk`。

## Windows 启动器

推荐在 Windows 上使用启动器。

```text
1. Generate emails
2. List active emails
3. List inactive emails
4. Manage iCloud cookie
5. Local inbox and codes
6. Exit
```

Cookie 管理菜单：

```text
1. Show current cookie account
2. Replace iCloud cookie
3. Auto capture iCloud cookie
4. Back
```

收件台菜单：

```text
1. Configure inbox IMAP account
2. Sync inbox and show verification codes
3. Show recent verification codes
4. Show recent inbox messages
5. List unused local emails
6. Mark email as used
7. Move email to trash
8. Sync iCloud HME addresses to local DB
9. Export CSV files
10. Back
```

启动器默认使用 `global` 区域。如需使用 iCloud 中国区，请在启动前设置环境变量：

```text
HIDEMYEMAIL_REGION=china
```

## 命令行用法

命令默认使用 `global` 区域。加上 `--region china`（或设置
`HIDEMYEMAIL_REGION=china`）即可切换到 iCloud 中国区。

### 生成地址

```bash
uv run hidemyemail generate --label test --count 1 --cookie-file cookies.txt
```

常用参数：

| 参数 | 说明 |
| --- | --- |
| `--label` | 生成地址的标签，必填。 |
| `--count` | 生成数量，默认 `1`。 |
| `--cookie-file` | Cookie 文件路径，默认 `cookies.txt`。 |
| `--output` | 生成结果追加写入文件，默认 `emails.txt`。 |
| `--no-output-file` | 只打印结果，不写文件。 |
| `--region` | `global`（默认）或 `china`。 |

### 查看地址

```bash
uv run hidemyemail list --active --cookie-file cookies.txt
uv run hidemyemail list --inactive --cookie-file cookies.txt
```

### 查看当前账号

```bash
uv run hidemyemail whoami --cookie-file cookies.txt
```

示例输出：

```text
Current iCloud Cookie
Apple ID       +86 ***********
Name           Example User
DSID           ***********
Hide My Email  Available
User Partition 217
Maildomain     p217-maildomainws.icloud.com.cn
```

### 自动捕获 Cookie

```bash
uv sync --extra capture
uv run hidemyemail capture-cookie --cookie-file cookies.txt
```

### 本地收件台

配置接收 iCloud 转发邮件的邮箱：

```bash
uv run hidemyemail inbox setup
```

同步最新邮件并显示验证码：

```bash
uv run hidemyemail inbox sync --limit 100 --show-codes
```

查看最近验证码：

```bash
uv run hidemyemail inbox codes --limit 30
```

同步 iCloud 里已有的隐藏邮箱到本地数据库：

```bash
uv run hidemyemail inbox sync-hme --cookie-file cookies.txt
```

管理地址状态：

```bash
uv run hidemyemail inbox addresses --state unused
uv run hidemyemail inbox mark example@icloud.com used
uv run hidemyemail inbox mark example@icloud.com trash
```

导出 CSV：

```bash
uv run hidemyemail inbox export
```

## Cookie 管理

工具需要已登录 iCloud 的浏览器 Cookie。Cookie 只保存在本地 `cookies.txt`，
并已加入 Git 忽略。

### 自动捕获

1. 运行 `start-hidemyemail.bat`。
2. 选择 `4. Manage iCloud cookie`。
3. 选择 `3. Auto capture iCloud cookie`。
4. 如果打开的浏览器要求登录，请登录 iCloud。
5. 工具会打开 iCloud+ 页面，点击「隐藏邮件地址」，捕获应用请求，校验 Cookie，
   并写入 `cookies.txt`。

自动捕获监听的隐藏邮件地址应用请求：

```text
https://www.icloud.com/applications/hidemyemail/current/en-us/index.html?rootDomain=www
```

中国区对应的主机为 `www.icloud.com.cn`，语言段为 `zh-cn`。

它使用独立浏览器配置目录：

```text
.cookie-browser-profile
```

它不会读取你的日常浏览器配置。如果成功捕获新 Cookie，旧文件会备份为：

```text
cookies.txt.bak
```

### 手动捕获

1. 打开 `https://www.icloud.com/icloudplus/`（中国区使用 `www.icloud.com.cn`）。
2. 按 `F12`。
3. 打开 `Network / 网络`。
4. 点击「Hide My Email / 隐藏邮件地址」卡片。
5. 找到以下请求：

   ```text
   /applications/hidemyemail/current/en-us/index.html?rootDomain=www
   ```

6. 右键请求，选择 `Copy / 复制` -> `Copy as cURL / 复制为 cURL`。
7. 将整段内容粘贴到 `cookies.txt`。

直接粘贴原始 `Cookie:` 请求头也可以。

## 本地收件台和验证码

本地收件台通过 IMAP 读取接收 iCloud 隐藏邮箱转发邮件的邮箱。它会把邮件元数据、
匹配到的隐藏邮箱地址和提取出的验证码保存到本地 SQLite 数据库。

它会做：

- 连接你配置的接收邮箱 IMAP；
- 从指定文件夹同步新邮件；
- 从邮件标题和正文中提取可能的验证码；
- 尽量把邮件关联到已知隐藏邮箱；
- 将隐藏邮箱标记为 `unused`、`used` 或 `trash`；
- 导出 `addresses.csv` 和 `messages.csv`。

它不会做：

- 不上传邮件或验证码到任何服务器；
- 不需要公网部署；
- 不读取你的日常浏览器配置；
- 不绕过 Apple 或邮箱服务商的频率限制。

很多邮箱服务商要求使用“应用专用密码”，不要直接使用网页登录密码。

## 配置

| 配置 | 值 | 说明 |
| --- | --- | --- |
| `--region` | `china`, `global` | 选择 iCloud 中国区或全球区接口。 |
| `HIDEMYEMAIL_REGION` | `china`, `global` | 命令行和启动器的可选默认区域，默认 `global`。 |
| `cookies.txt` | 本地文件 | 保存捕获到的 Cookie。 |
| `emails.txt` | 本地文件 | 保存生成的隐藏邮件地址。 |
| `inbox_config.json` | 本地文件 | 保存接收邮箱 IMAP 配置。 |
| `hidemyemail.db` | 本地文件 | 保存地址、邮件元数据和验证码的 SQLite 数据库。 |

## 本地文件

以下文件只在本地使用，已加入 Git 忽略：

- `cookies.txt`
- `cookies.txt.bak`
- `emails.txt`
- `hidemyemail.db`
- `hidemyemail.db-*`
- `inbox_config.json`
- `exports/`
- `.cookie-browser-profile/`
- `.venv/`

## 故障排查

| 现象 | 处理方式 |
| --- | --- |
| `Missing X-APPLE-WEBAUTH-USER cookie` | 捕获「隐藏邮件地址」应用请求，不要使用 `feedbackws/reportStats`。 |
| `Request timed out` | 重试。命令行已经增加超时和重试，但 iCloud 偶尔仍会慢。 |
| Cookie 对应账号不对 | 用启动器 `4 -> 1` 查看账号，再用 `4 -> 3` 重新捕获。 |
| 自动捕获无法打开浏览器 | 安装 Microsoft Edge，然后运行 `uv sync --extra capture` 或 `uv run playwright install chromium`。 |
| 中文在旧控制台里乱码 | 使用启动器；启动器会切换到 UTF-8。 |
| IMAP 登录失败 | 确认邮箱已开启 IMAP，并按邮箱服务商要求使用应用专用密码。 |
| 没有识别出验证码 | 用 `hidemyemail inbox messages` 查看标题和正文预览；有些服务商格式不标准。 |

## 安全和隐私

- Cookie 只保存在本地，并已被 Git 忽略。
- IMAP 配置和本地收件数据只保存在本地，并已被 Git 忽略。
- 自动捕获使用独立浏览器配置。
- 项目不会主动收集、上传或分享你的 Cookie、邮件数据或验证码。
- 不要提交 `cookies.txt`、`cookies.txt.bak`、`emails.txt`、`inbox_config.json`、`hidemyemail.db`、导出目录或浏览器配置目录。
- 如果 token 或 Cookie 被意外公开，请到对应平台撤销或重新生成。

## 频率限制

Apple 可能限制「隐藏邮件地址」创建频率。经验值大约是：
每 30 分钟可创建 `5 * iCloud 家庭人数` 个地址，观察到的总量上限约为 700 个。

## 免责声明

本项目是独立社区工具，不隶属于 Apple Inc.，也未获得 Apple Inc. 的认可或赞助。
Apple、iCloud 和 Hide My Email 是 Apple Inc. 的商标。

## 致谢

- iCloud 中国区支持、Windows 启动器、本地收件台和 Android 配套客户端由 [@never-seek](https://github.com/never-seek) 贡献。
- 同时感谢其他[社区贡献者](https://github.com/rtunazzz/hidemyemail-generator/graphs/contributors)。

## 许可证

MIT。见 [LICENSE](./LICENSE)。
