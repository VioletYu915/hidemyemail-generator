<p align="center">
  <img width="180" src="docs/app-icon.png" alt="HideMyEmail Generator app icon">
</p>

<h1 align="center">HideMyEmail Generator</h1>

<p align="center">
  Generate, reserve, and manage iCloud Hide My Email addresses from a native macOS app, optional Android companion, or local CLI.
  <br>
  Includes native macOS sign-in, an Android client, a Windows launcher, iCloud China support, and a local inbox.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2ea44f"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-3776ab?logo=python&logoColor=white">
  <a href="../../releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/rtunazzz/hidemyemail-generator?logo=github"></a>
  <a href="../../releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/rtunazzz/hidemyemail-generator/total?logo=github"></a>
</p>

<p align="center">
  <strong>English</strong>
  ·
  <a href="./README.zh-CN.md">简体中文</a>
  ·
  <a href="./README.ru.md">Русский</a>
</p>

> You need an active iCloud+ subscription to generate Hide My Email addresses.

## Windows All-in-One Toolkit (fork)

<p align="center">
  <a href="https://github.com/VioletYu915/hidemyemail-generator/releases/latest"><strong>Download hidemyemail-toolkit.exe (Windows standalone)</strong></a>
</p>

This fork packages all Windows workflows directly into a **single standalone executable (`hidemyemail-toolkit.exe`, ~15 MB, no Python or `.bat` scripts required)** — place it in its own empty folder and double-click to use:

- **Built-in UTF-8 Mode (`-X utf8`)**: eliminates `UnicodeEncodeError: 'gbk'` crashes and mojibake on Chinese Windows (including Emoji in labels/emails and piped output).
- **In-process execution with full `main` capabilities**: no per-call process startup delay; unlocks native SQLite `batch` tracking, `quota` estimation, and `update-metadata --db-file`.
- **Session warmup & transient retry**: automatically validates the cookie and resolves your real iCloud `maildomain_host` shard before batch generation, with fast retry (`2s → 5s`) on Apple's transient `Cannot connect to iCloud` responses.
- **Unified group pacing**: generates 5 addresses per group (random `30–60 s` gap inside a group), waits 60 minutes between groups, defaults to 10 addresses (customizable at launch), and supports safe `Ctrl+C` pause + resume.

### Quick start (Windows)

1. Download **`hidemyemail-toolkit.exe`** from [this fork's latest release](https://github.com/VioletYu915/hidemyemail-generator/releases/latest) and place it in a dedicated empty folder (e.g. `D:\Tools\hidemyemail\`; avoid Desktop/Downloads because runtime files like `config.json`, `hidemyemail.db`, and `logs/` are created next to the EXE).
2. Install **Get cookies.txt LOCALLY** (official links below), export your iCloud cookies, and save as **`cookies.txt`** in the same folder. It must include `X-APPLE-WEBAUTH-TOKEN`, `X-APPLE-WEBAUTH-USER`, and `X-APPLE-DS-WEB-SESSION-TOKEN`.
3. Double-click **`hidemyemail-toolkit.exe`** (if Windows SmartScreen prompts, click **More info → Run anyway**), choose **`1`** for first-time setup (region + cookie verification), then choose **`2`** to start batch generation.

### Installing the cookie extension & exporting `cookies.txt`

Use the open-source, 100% local **Get cookies.txt LOCALLY** extension:

- **Chrome / Edge (Chrome Web Store)**: <https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc>
- **Firefox (Mozilla Add-ons)**: <https://addons.mozilla.org/firefox/addon/get-cookies-txt-locally/>
- **GitHub (source & offline packages)**: <https://github.com/kairi003/Get-cookies.txt-LOCALLY>
  - **Installing an offline `.zip` from GitHub Releases** (extract to a permanent folder first):
    - **Chrome / Edge**: open `chrome://extensions` (`edge://extensions` on Edge) → enable **Developer mode** → click **Load unpacked** → select the extracted folder (containing `manifest.json`).
    - **Firefox**: open `about:debugging#/runtime/this-firefox` → click **Load Temporary Add-on** → select the extracted `manifest.json` (temporary until restart; use Firefox Add-ons for permanent install).

**Usage**

1. Sign in at `https://www.icloud.com.cn` (China) or `https://www.icloud.com` (global).
2. Open the extension and choose **Export → Header string**.
3. Save the output as `cookies.txt` in the same folder as `hidemyemail-toolkit.exe` (single line).

[![get-cookies.png](https://i.postimg.cc/Rhg9X0Pm/get-cookies.png)](https://postimg.cc/hQQHGKWZ)

The tool also accepts `HIDEMYEMAIL_COOKIE_BASE64=...`, Cookie-Editor JSON exports, and `Copy as cURL` text. Netscape-format exports (`# Netscape HTTP Cookie File`) are auto-detected during setup or can be converted via menu `7 → 9` (`toolkit convert-cookies`).

### Interactive menu

Double-clicking `hidemyemail-toolkit.exe` opens the built-in menu (all features are also available via `hidemyemail-toolkit.exe toolkit --help`):

| Menu | Action |
|---|---|
| `1. First-time / edit setup` | Choose region, auto-convert Netscape cookies if needed, validate cookie, write `config.json` |
| `2. Batch generate (new)` | Generate addresses in group mode (default 10; auto-warms session & resolves shard; press `Ctrl+C` anytime to pause safely) |
| `3. Batch generate (resume)` | Resume the previous paused or interrupted batch (backed by SQLite `batch` table) |
| `4. Sync & archive` | Sync cloud aliases → IMAP inbox & verification codes → reconcile deleted cloud aliases to local `trash` → export monthly CSV |
| `5. Batch retag (CSV)` | Export UTF-8 BOM `retag.csv` for Excel → preview changes (GBK-safe) → apply label/note edits to iCloud + local DB (blank = keep, text = update, single `-` = clear) |
| `6. Configure IMAP inbox` | Set up `@icloud.com` + app-specific password once to fetch mail & verification codes (**optional**: without it, option `4` still syncs/reconciles/exports addresses, just skipping mail & codes) |
| `7. Utilities` | Check account (`whoami`), recent codes/messages, local addresses, quota, batch history, cloud lists, Netscape cookie converter |

### Pacing

Apple counts creations over a **rolling 60-minute window**: five spread across the hour cost exactly the same as five in a row. The sixth is rejected (`-41015`) until 60 minutes have passed since the fifth creation. This toolkit uses **group mode** uniformly:

```text
5 addresses per group (random 30–60 s gap) → 60 min cooldown → next group of 5 → …
```

<details>
<summary><strong>Expand: Error handling, logs & output paths</strong></summary>

- **Cold session & shard warmup**: calls `validate` before batch generation to warm up the session and detect your actual `maildomain_host` partition; Apple's transient `Cannot connect to iCloud` JSON errors retry automatically after `2s → 5s`.
- **Persistent network errors**: progressive backoff (`10s → 30s → 60s`, up to 3 retries by default).
- **Rate limit (`-41015`)**: automatically cools down for `max(retry_after, 60 min)` and resumes.
- **Expired session**: stops immediately and prompts you to refresh `cookies.txt`, then resume with option `3`.
- **Runtime files** (next to the EXE): `emails.txt`, `hidemyemail.db`, `logs/<YYYYMMDD>-burst/burst.log`, `logs/<YYYYMMDD>/sync.log`, `exports/<YYYYMM>/addresses.csv` & `messages.csv`.

</details>

<details>
<summary><strong>Expand: config.json reference</strong></summary>

Auto-generated on first setup (relative paths resolve from the EXE directory):

| Key | Default | Description |
|---|---|---|
| `region` | `china` | `china` (`icloud.com.cn`) or `global` (`icloud.com`) |
| `cookie_file` | `cookies.txt` | Path to cookie file |
| `inbox_config` | `inbox_config.json` | IMAP configuration (created by menu `6`) |
| `db_file` | `hidemyemail.db` | Local SQLite database |
| `export_dir` / `log_dir` | `exports` / `logs` | CSV export and log directories |
| `emails_output` | `emails.txt` | Output file for generated addresses |
| `daily_target` | `10` | Default target count per new batch |
| `burst_group_size` | `5` | Addresses per group |
| `burst_group_gap_seconds` | `45` | Base intra-group gap (seconds) |
| `burst_group_jitter_seconds` | `15` | Intra-group jitter → random `30–60 s` |
| `cooldown_minutes` | `60` | Inter-group cooldown (minutes) |
| `network_retry_count` | `3` | Max outer network retries |
| `network_retry_seconds` | `60` | Max backoff cap (seconds) |
| `reconcile_enabled` | `true` | Mark cloud-deleted aliases as local `trash` during sync |

</details>

<details>
<summary><strong>Expand: FAQ</strong></summary>

- **Q: Why is `7 → 2` (recent verification codes) empty before setting up option `6`?**
  A: `cookies.txt` only manages Hide My Email aliases and cannot read inbox emails. Configure your `@icloud.com` address and app-specific password once in option `6`, then run option `4` to sync mail and extract codes (skipping option `6` does not affect address syncing/reconciliation/export in option `4`).
- **Q: How often do cookies expire?**
  A: Usually days to weeks. When expired, refresh `cookies.txt` and resume with option `3`.
- **Q: Does batch retagging consume creation quota?**
  A: No, it only updates metadata and does not affect forwarding.
- **Q: What is deletion reconciliation?**
  A: Option `4` compares iCloud's full active + inactive lists against the local DB and marks cloud-deleted addresses as `trash` (never physically deletes local rows; safely skipped if either cloud list fails).

</details>

<details>
<summary><strong>Expand: Fork changes & building from source</strong></summary>

| File | Changes |
|---|---|
| `src/hidemyemail_generator/toolkit.py` | All-in-one Windows toolkit module (interactive `0–7` menu + `toolkit` CLI group) |
| `src/hidemyemail_generator/__main__.py` | Windows CP65001 UTF-8 console init; opens toolkit menu on double-click, CLI when args are passed |
| `src/hidemyemail_generator/hidemyemail.py` | Fast transient retry (`2s → 5s`) on Apple's `Cannot connect to iCloud` JSON errors |
| `src/hidemyemail_generator/main.py` | Playwright `capture-cookie` fix; `toolkit` CLI registration & pre-resolved shard passthrough; Windows `emails.txt` double-CR fix |
| `scripts/build-windows-exe.ps1` & `.github/workflows/windows-toolkit.yml` | Python 3.12 + PyInstaller (`--python-option "X utf8"`) standalone EXE build |

Build locally (requires [uv](https://astral.sh/uv)):

```powershell
git clone https://github.com/VioletYu915/hidemyemail-generator.git
cd hidemyemail-generator
powershell -ExecutionPolicy Bypass -File .\scripts\build-windows-exe.ps1
```

Output: `dist\hidemyemail-toolkit.exe`. For Playwright `capture-cookie`, run from source with `uv sync --python 3.12 --extra capture`.

</details>

> ⚠️ Cookies grant full web access to the account. Keep `cookies.txt`, `inbox_config.json`, `config.json`, `hidemyemail.db`, `emails.txt`, `logs/`, and `exports/` out of Git (`.gitignore` covers them).

> Everything below this section is the upstream project documentation for macOS, Android and the CLI.

## App Preview

<p align="center">
  <a href="https://github.com/rtunazzz/hidemyemail-generator/releases/latest/download/HideMyEmail-Generator-macOS-Apple-Silicon.dmg"><strong>Download for Apple Silicon (.dmg)</strong></a>
  ·
  <a href="https://github.com/rtunazzz/hidemyemail-generator/releases/latest/download/HideMyEmail-Generator-macOS-Intel.dmg"><strong>Download for Intel (.dmg)</strong></a>
</p>

<p align="center">
  <img width="100%" src="docs/screenshots/generate.png" alt="Generate Hide My Email addresses from the native macOS app">
</p>

- Generate one address or a batch with a custom label.
- Manage local `unused`, `used`, and `trash` addresses alongside the live active
  or inactive iCloud inventory.
- Connect a receiving mailbox, sync forwarded messages, and copy extracted
  verification codes without leaving the app.
- Copy individual addresses, copy everything, or export local history and CSV data.
- Schedule larger batches; the app pauses and resumes when Apple rate-limits creation.
- Sign in natively, keep the session in Keychain, and see connection status at a glance.
- Keep everything private: address history stays local and the app collects no telemetry.

<p align="center">
  <img width="49%" src="docs/screenshots/addresses.png" alt="Local address manager with state, source, copy, sync, and export controls">
  <img width="49%" src="docs/screenshots/inbox.png" alt="Local inbox with message context and extracted verification codes">
</p>

## Overview

HideMyEmail Generator is a local macOS app, optional Android companion, and command-line utility for Apple's
iCloud Hide My Email service. It generates and reserves new addresses, lists
active or inactive ones, and inspects the account behind the current iCloud
session.

Alongside the basics it provides:

- region-aware iCloud API targeting for `global` and `china`;
- automatic iCloud partition detection;
- a native SwiftUI macOS app with in-app iCloud sign-in;
- an optional Android client for phone-first alias management;
- a one-click Windows launcher;
- bilingual English / Simplified Chinese launcher and CLI output;
- account-aware cookie management with browser-assisted capture;
- a local IMAP inbox with verification-code extraction;
- local address state management (`unused`, `used`, `trash`);
- CSV export for addresses and received messages;
- longer timeouts and automatic retries for slower iCloud responses.

## Contents

- [Windows Toolkit (fork)](#windows-toolkit-fork)
- [App Preview](#app-preview)
- [Highlights](#highlights)
- [Quick Start](#quick-start)
- [macOS App](#macos-app)
- [Android App](#android-app)
- [Windows Launcher](#windows-launcher)
- [CLI Reference](#cli-reference)
- [Cookie Management](#cookie-management)
- [Local Inbox and Codes](#local-inbox-and-codes)
- [Configuration](#configuration)
- [Generated Files](#generated-files)
- [Troubleshooting](#troubleshooting)
- [Security and Privacy](#security-and-privacy)
- [Rate Limits](#rate-limits)
- [Disclaimer](#disclaimer)
- [Acknowledgements](#acknowledgements)
- [License](#license)

## Highlights

| Capability | Description |
| --- | --- |
| Generate addresses | Create and reserve iCloud Hide My Email addresses with a label. |
| List addresses | List active or inactive Hide My Email addresses. |
| Account check | Show the Apple ID, DSID, user partition, and Hide My Email availability for the saved cookie. |
| iCloud China support | Use `icloud.com.cn` origins, setup validation, and maildomain hosts. |
| Partition detection | Derive the correct `pNNN-maildomainws` host from captured requests or account validation. |
| Native macOS app | Generate batches, browse and export local history, and automatically wait through rate limits. |
| Android app | Phone-first companion for global and China iCloud, alias generation, and local address-state tracking. |
| Windows launcher | Double-click menu for generation, listing, and cookie management. |
| Bilingual UI | Launcher and CLI help include English and Simplified Chinese text. |
| Cookie capture | Open iCloud Plus, click Hide My Email, capture the app request, and save the cookie locally. |
| Local inbox | Fetch forwarded mail through IMAP and extract verification codes locally. |
| Status workflow | Track addresses as `unused`, `used`, or `trash`. |
| CSV export | Export local address and message data for spreadsheet workflows. |

## Quick Start

### Download a prebuilt binary

Grab a standalone binary from the [upstream latest release](https://github.com/rtunazzz/hidemyemail-generator/releases/latest) — no Python or `uv` required.

- **Windows:** download the Windows toolkit zip from this fork's [release](../../releases/latest) — it bundles the EXE, the launchers and the cookie extensions — then unzip it anywhere and run `setup.bat`. For CLI usage, run `hidemyemail-windows.exe --help` from the unzipped folder.
- **macOS app:** download the
  [Apple Silicon DMG](https://github.com/rtunazzz/hidemyemail-generator/releases/latest/download/HideMyEmail-Generator-macOS-Apple-Silicon.dmg)
  for M-series Macs or the
  [Intel DMG](https://github.com/rtunazzz/hidemyemail-generator/releases/latest/download/HideMyEmail-Generator-macOS-Intel.dmg)
  for Intel Macs, then right-click the app and choose **Open** the first time.
- **macOS CLI:** download `hidemyemail-macos` for Apple Silicon or `hidemyemail-macos-x86_64` for Intel. Make it executable with `chmod +x`, then run it from Terminal.
- **Android app:** build the source under [`android/`](android/).

The native app captures its own iCloud session after you sign in. Prebuilt CLI
binaries still use manual cookie capture; Playwright capture is available only
when running the CLI from source.

### Run from source

```bash
git clone https://github.com/rtunazzz/hidemyemail-generator.git
cd hidemyemail-generator
uv sync --python 3.12
```

On Windows, double-click `start-hidemyemail.bat`. For direct CLI usage:

```bash
uv run hidemyemail --help
```

## macOS App

The app requires macOS 13 or newer. It bundles the CLI helper, so Python and
`uv` are not required.

1. Open the app and choose **Connect iCloud**.
2. Complete Apple's system account prompt or fallback sign-in form. The iCloud
   session is captured from the authenticated Hide My Email request before its
   page loads. The window closes automatically when the session validates.
3. Use **Generate** for one address or a batch, manage local and live iCloud
   inventory from **Addresses**, connect a receiving mailbox under **Inbox**,
   or use **Scheduler** to create addresses at a configurable interval until a
   target is reached.

The session cookie is validated locally and stored in macOS Keychain. Every
helper invocation receives it through an owner-only temporary file that is
deleted immediately afterward. Generated addresses are also appended to
`~/Library/Application Support/HideMyEmail Generator/emails.txt`. The
**History** scope stores each address, label, and generation time in a local
owner-only history file. Address workflow state, inbox metadata, and extracted
codes stay in `hidemyemail.db` in the same Application Support directory.

The app stores an optional IMAP password or app password in macOS Keychain and
keeps only non-secret inbox settings in app preferences. It creates an
owner-only temporary CLI config for each inbox sync and deletes it immediately.
This is intentionally separate from the CLI's `inbox_config.json` workflow.

If Apple rate-limits creation, the app preserves completed addresses, shows a
countdown, and retries after at least 30 minutes while the app remains open.
Use **Import Cookie File…** only if embedded sign-in does not provide the
required cookie.

To build the unsigned app from source:

```bash
scripts/build-macos-app.sh "$(uname -m)"
```

Run this after every change to the Swift app. It removes and regenerates the
matching app under `build/` and its ZIP and DMG under `dist/`, so those folders
never continue to serve an older UI.

The script builds one exact architecture and refuses cross-architecture
packaging. Run it on Apple Silicon for the Apple Silicon app and on an Intel
Mac (or the matching GitHub runner) for the Intel app.

### Releasing

macOS updates use Sparkle and are published only from version tags. The
verification public key is embedded in `macos/Info.plist`.

1. Bump the version in `pyproject.toml`, `uv.lock`, and `macos/Info.plist`.
2. Merge the tested change to `main`.
3. Tag that commit with the matching `v`-prefixed version, such as `v2.1.1`.

The release workflow rejects mismatched tags or a missing signing key, builds
both Mac architectures, signs their appcasts, and publishes only after every
artifact passes.

## Android App

The optional Android client targets Android 6.0 (API 23) or newer and gives
Android users a phone-first interface for their own iCloud+ Hide My Email
aliases. It supports global and China iCloud endpoints, raw `Cookie` header or
browser **Copy as cURL** import, account validation, alias generation,
active/inactive address lists, editable labels and notes, deactivate/reactivate
controls, and local `unused` / `used` / `trash` tracking. The UI follows the
device language with English and Simplified Chinese resources.

Build it from this repository with:

```bash
cd android
bash ./gradlew testDebugUnitTest
bash ./gradlew assembleDebug
```

On Windows, use `./gradlew.bat` instead. The debug APK is written to
`android/app/build/outputs/apk/debug/app-debug.apk`.

## Windows Launcher

The Windows launcher is the recommended entry point for Windows users.

```text
1. Generate emails
2. List active emails
3. List inactive emails
4. Manage iCloud cookie
5. Local inbox and codes
6. Exit
```

Cookie management:

```text
1. Show current cookie account
2. Replace iCloud cookie
3. Auto capture iCloud cookie
4. Back
```

Inbox management:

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

The launcher defaults to the `global` region. To target iCloud China, set the
environment variable before launching:

```text
HIDEMYEMAIL_REGION=china
```

## CLI Reference

Commands default to the `global` region. Add `--region china` (or set
`HIDEMYEMAIL_REGION=china`) to target iCloud China.

### Generate

```bash
uv run hidemyemail generate --label test --count 1 --cookie-file cookies.txt
```

Options:

| Option | Description |
| --- | --- |
| `--label` | Label assigned to generated addresses. Required. |
| `--count` | Number of addresses to generate. Defaults to `1`. |
| `--cookie-file` | Path to the saved cookie file. Defaults to `cookies.txt`. |
| `--output` | File used to append generated addresses. Defaults to `emails.txt`. |
| `--no-output-file` | Print results without writing to an output file. |
| `--region` | `global` (default) or `china`. |
| `--result-json` | Write a machine-readable result for integrations such as the macOS app. |

### List

```bash
uv run hidemyemail list --active --cookie-file cookies.txt
uv run hidemyemail list --inactive --cookie-file cookies.txt
```

### Manage an Address

```bash
uv run hidemyemail deactivate abc123@icloud.com
uv run hidemyemail reactivate abc123@icloud.com
uv run hidemyemail update-metadata abc123@icloud.com --label "Newsletter" --note "Signed up 2026-07"
```

Deactivating stops an address from forwarding mail without giving up the address;
it stays on your account and can be reactivated later. `update-metadata` keeps
whichever of `--label` / `--note` you leave out.

Each command looks the address up by its email, so no identifier is needed. That
costs one extra `list` call per invocation.

### Account Check

```bash
uv run hidemyemail whoami --cookie-file cookies.txt
```

Example output:

```text
Current iCloud Cookie
Apple ID       user@example.com
Name           Example User
DSID           ***********
Hide My Email  Available
User Partition 68
Maildomain     p68-maildomainws.icloud.com
```

### Auto Capture Cookie

```bash
uv sync --extra capture
uv run hidemyemail capture-cookie --cookie-file cookies.txt
```

### Local Inbox

Configure the receiving mailbox used by iCloud Hide My Email forwarding:

```bash
uv run hidemyemail inbox setup
```

Sync the latest inbox messages and show extracted verification codes:

```bash
uv run hidemyemail inbox sync --limit 100 --show-codes
```

Show recent codes:

```bash
uv run hidemyemail inbox codes --limit 30
```

Sync existing iCloud Hide My Email addresses into the local database:

```bash
uv run hidemyemail inbox sync-hme --cookie-file cookies.txt
```

Track address state:

```bash
uv run hidemyemail inbox addresses --state unused
uv run hidemyemail inbox mark example@icloud.com used
uv run hidemyemail inbox mark example@icloud.com trash
```

Export local CSV files:

```bash
uv run hidemyemail inbox export
```

## Cookie Management

The tool needs an authenticated iCloud browser cookie. Cookies stay local in
`cookies.txt`, which is ignored by Git.

### Automatic Capture

1. Run `start-hidemyemail.bat`.
2. Choose `4. Manage iCloud cookie`.
3. Choose `3. Auto capture iCloud cookie`.
4. Log in in the opened browser window if needed.
5. The tool opens iCloud Plus, clicks Hide My Email, captures the app request,
   validates the cookie, and writes `cookies.txt`.

The capture flow listens for the Hide My Email app request:

```text
https://www.icloud.com/applications/hidemyemail/current/en-us/index.html?rootDomain=www
```

For iCloud China the host is `www.icloud.com.cn` and the locale segment is
`zh-cn`.

It uses a separate browser profile:

```text
.cookie-browser-profile
```

It does not read your everyday browser profile. If a new cookie is captured,
the previous file is backed up as:

```text
cookies.txt.bak
```

### Manual Capture

1. Open `https://www.icloud.com/icloudplus/` (use `www.icloud.com.cn` for China).
2. Press `F12`.
3. Open `Network`.
4. Click the `Hide My Email` tile (`隐藏邮件地址` on China).
5. Find the request ending with:

   ```text
   /applications/hidemyemail/current/en-us/index.html?rootDomain=www
   ```

6. Right-click the request and choose `Copy` -> `Copy as cURL`.
7. Paste the entire copied text into `cookies.txt`.

Raw `Cookie:` header strings also work.

## Local Inbox and Codes

The local inbox feature uses IMAP to read the mailbox that receives forwarded
mail from iCloud Hide My Email. It stores message metadata, matched Hide My Email
addresses, and extracted verification codes in a local SQLite database.

What it does:

- connects to your receiving mailbox through IMAP;
- fetches new messages from the configured folder;
- extracts likely verification codes from subjects and message bodies;
- links messages to known Hide My Email addresses when possible;
- tracks local address state as `unused`, `used`, or `trash`;
- exports `addresses.csv` and `messages.csv`.

What it does not do:

- it does not upload mail or codes to any server;
- it does not require public deployment;
- it does not read your everyday browser profile;
- it does not bypass Apple or mailbox provider rate limits.

For many mail providers, you should use an app password instead of your normal
mailbox password.

## Configuration

| Setting | Values | Notes |
| --- | --- | --- |
| `--region` | `china`, `global` | Selects iCloud China or global iCloud endpoints. |
| `HIDEMYEMAIL_REGION` | `china`, `global` | Optional default region for the CLI and launcher. Defaults to `global`. |
| `cookies.txt` | local file | Stores the captured cookie in a Git-ignored file. |
| `emails.txt` | local file | Stores generated addresses unless `--no-output-file` is used. |
| `inbox_config.json` | local file | Stores IMAP settings for the receiving mailbox. |
| `hidemyemail.db` | local file | SQLite database for addresses, message metadata, and codes. |

## Generated Files

These files are local-only and ignored by Git:

- `cookies.txt`
- `cookies.txt.bak`
- `emails.txt`
- `hidemyemail.db`
- `hidemyemail.db-*`
- `inbox_config.json`
- `exports/`
- `.cookie-browser-profile/`
- `.venv/`

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `Missing X-APPLE-WEBAUTH-USER cookie` | Capture the Hide My Email app request instead of `feedbackws/reportStats`. |
| `Request timed out` | Retry. The CLI uses longer timeouts and retries, but iCloud may still be slow. |
| Cookie account is wrong | Use launcher option `4 -> 1` to verify, then `4 -> 3` to capture a new cookie. |
| Browser does not open for capture | Install Microsoft Edge, then run `uv sync --extra capture` or `uv run playwright install chromium`. |
| Chinese text looks garbled in old consoles | Use the launcher; it switches the console to UTF-8. |
| IMAP login fails | Enable IMAP in your mailbox provider and use an app password if required. |
| No verification code is detected | Open `hidemyemail inbox messages` and inspect the subject/body preview; some providers use non-standard formats. |

## Security and Privacy

- Cookies are stored locally and ignored by Git.
- The macOS app stores its validated session in Keychain and never stores or logs the Apple Account password.
- IMAP secrets entered in the macOS app are stored in Keychain, never in app preferences or process arguments.
- The macOS app uses owner-only temporary cookie files and deletes them after each helper invocation.
- The macOS app contains no analytics, telemetry, advertising, or crash-reporting SDK. It connects only to Apple's iCloud endpoints and, when Inbox is configured, the user's chosen IMAP server.
- IMAP configuration and local mailbox data are stored locally and ignored by Git.
- Automatic capture uses a separate browser profile.
- The project does not intentionally collect, upload, or share your cookies, email data, or verification codes.
- Do not commit `cookies.txt`, `cookies.txt.bak`, `emails.txt`, `inbox_config.json`, `hidemyemail.db`, exports, or browser profile data.
- If a token or cookie is accidentally exposed, revoke it from the provider dashboard.

## Rate Limits

Apple may rate-limit Hide My Email creation. Observed limits are roughly
`5 * number of people in your iCloud family` new addresses every 30 minutes,
with a total cap around 700 addresses.

The macOS app does not bypass this limit. It generates sequentially and resumes
after a cooldown when Apple returns error `-41015`.

## Disclaimer

This project is an independent community tool and is not affiliated with,
endorsed by, or sponsored by Apple Inc. Apple, iCloud, and Hide My Email are
trademarks of Apple Inc.

## Acknowledgements

- iCloud China support, the Windows launcher, local inbox, and Android companion were
  contributed by [@never-seek](https://github.com/never-seek).
- Thanks to all other [community contributors](https://github.com/rtunazzz/hidemyemail-generator/graphs/contributors).

## License

MIT. See [LICENSE](./LICENSE).
