"""Integrated Windows toolkit workflows and interactive menu for hidemyemail-generator.

Replaces the external PowerShell/BAT wrapper scripts (setup, start-burst, stop-burst,
sync, retag, inbox, convert-cookies) with native in-process Python implementations.
"""

from __future__ import annotations

import asyncio
import base64
import csv
import datetime
import getpass
import io
import json
import os
import random
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Optional

import click
from rich.console import Console


TOOLKIT_VERSION = "2.1.0-custom"

DEFAULT_TOOLKIT_CONFIG: dict[str, Any] = {
    "run_mode": "exe",
    "hme_exe": "hidemyemail-toolkit.exe",
    "hme_src": "../hidemyemail",
    "uv_path": "",
    "region": "china",
    "cookie_file": "cookies.txt",
    "inbox_config": "inbox_config.json",
    "db_file": "hidemyemail.db",
    "export_dir": "exports",
    "log_dir": "logs",
    "emails_output": "emails.txt",
    "reconcile_enabled": True,
    "cooldown_minutes": 60,
    "burst_mode": "group",
    "burst_group_size": 5,
    "burst_group_gap_seconds": 45,
    "burst_group_jitter_seconds": 15,
    "network_retry_count": 3,
    "network_retry_seconds": 60,
    "daily_target": 10,
}

REQUIRED_COOKIE_KEYS = (
    "X-APPLE-WEBAUTH-TOKEN",
    "X-APPLE-WEBAUTH-USER",
    "X-APPLE-DS-WEB-SESSION-TOKEN",
)

NETWORK_ERROR_MARKERS = (
    "cannot connect",
    "connection reset",
    "connection refused",
    "timed out",
    "timeout",
    "getaddrinfo",
    "name resolution",
    "temporary failure",
    "network is unreachable",
    "server disconnected",
    "clientconnector",
    "connect call failed",
    "ssl",
)

AUTH_ERROR_MARKERS = (
    "invalid global session",
    "invalid session",
    "x-apple-webauth-user",
    "cookie",
)


def configure_utf8_console() -> None:
    """Forces UTF-8 on Windows console and standard streams to prevent GBK crashes."""
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleOutputCP(65001)
            kernel32.SetConsoleCP(65001)
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def app_root() -> Path:
    """Returns the executable directory when frozen, or current working directory otherwise."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd().resolve()


def default_config_path() -> Path:
    return app_root() / "config.json"


def resolve_cfg_path(value: str | Path | None, base_dir: Path) -> Path:
    text = str(value or "").strip()
    if not text:
        return base_dir
    p = Path(text)
    if p.is_absolute():
        return p
    return (base_dir / p).resolve()


def load_raw_config(config_path: Path) -> dict[str, Any]:
    cfg = dict(DEFAULT_TOOLKIT_CONFIG)
    if config_path.exists():
        raw = config_path.read_text(encoding="utf-8-sig")
        loaded = json.loads(raw)
        if isinstance(loaded, dict):
            cfg.update(loaded)
    return cfg


def save_raw_config(cfg: dict[str, Any], config_path: Path) -> None:
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def resolve_paths(cfg: dict[str, Any], base_dir: Path) -> dict[str, Any]:
    resolved = dict(cfg)
    for key in (
        "cookie_file",
        "inbox_config",
        "db_file",
        "export_dir",
        "log_dir",
        "emails_output",
    ):
        resolved[key] = str(resolve_cfg_path(cfg.get(key, DEFAULT_TOOLKIT_CONFIG[key]), base_dir))
    resolved["_base_dir"] = str(base_dir)
    return resolved


def is_auth_error(message: str | None) -> bool:
    if not message:
        return False
    low = message.lower()
    return any(marker in low for marker in AUTH_ERROR_MARKERS)


def is_network_error(message: str | None) -> bool:
    if not message:
        return False
    low = message.lower()
    return any(marker in low for marker in NETWORK_ERROR_MARKERS)


def _network_retry_delay(attempt: int, max_seconds: int) -> int:
    """Progressive backoff (10s -> 30s -> 60s), capped by configured max_seconds."""
    cap = max(1, int(max_seconds))
    schedule = (10, 30, 60)
    base = schedule[min(max(int(attempt), 1) - 1, len(schedule) - 1)]
    return min(base, cap)


def is_netscape_cookie_text(text: str) -> bool:
    if not text:
        return False
    first_lines = [line.strip() for line in text.splitlines()[:10] if line.strip()]
    if any(line.lower().startswith("# netscape http cookie file") for line in first_lines):
        return True
    tab_rows = 0
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if len(line.split("\t")) >= 7:
            tab_rows += 1
    return tab_rows >= 3


def convert_netscape_cookies(
    source: Path, out: Path, as_base64: bool = False
) -> tuple[int, list[str]]:
    """Converts a Netscape cookie file into a Cookie header or HIDEMYEMAIL_COOKIE_BASE64 file."""
    text = source.read_text(encoding="utf-8-sig", errors="replace")
    pairs: list[str] = []
    names: set[str] = set()
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 7:
            name = parts[5].strip()
            value = parts[6].strip()
            if name:
                pairs.append(f"{name}={value}")
                names.add(name)
    if not pairs:
        raise ValueError("未解析到任何 cookie（请确认源文件是 Netscape 格式）")

    header = "; ".join(pairs)
    if as_base64:
        b64 = base64.b64encode(header.encode("utf-8")).decode("ascii")
        content = f"HIDEMYEMAIL_COOKIE_BASE64={b64}\n"
    else:
        content = header + "\n"

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    missing = [k for k in REQUIRED_COOKIE_KEYS if k not in names]
    return len(pairs), missing


def _pid_file_for_db(db_file: str | Path) -> Path:
    return Path(db_file).resolve().parent / "burst.pid"


def _state_file_for_db(db_file: str | Path) -> Path:
    return Path(db_file).resolve().parent / "burst-state.json"


def is_pid_running(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes

            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
            if not handle:
                return False
            try:
                exit_code = ctypes.c_ulong()
                if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    return exit_code.value == STILL_ACTIVE
                return False
            finally:
                kernel32.CloseHandle(handle)
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def terminate_pid(pid: int) -> bool:
    if pid <= 0 or pid == os.getpid():
        return False
    if os.name == "nt":
        res = subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return res.returncode == 0
    try:
        os.kill(pid, signal.SIGTERM)
        return True
    except OSError:
        return False


def _write_log_line(message: str, log_file: Path | None = None) -> None:
    stamp = datetime.datetime.now().strftime("%H:%M:%S")
    line = f"[{stamp}] {message}"
    print(line, flush=True)
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def _sleep_interruptible(
    total_seconds: int,
    log_file: Path | None = None,
    progress_prefix: str = "",
    report_interval: int = 300,
) -> None:
    """Sleeps in 1s slices so Ctrl+C responds immediately, logging every report_interval."""
    remaining = max(0, int(total_seconds))
    since_report = 0
    while remaining > 0:
        time.sleep(1)
        remaining -= 1
        since_report += 1
        if progress_prefix and remaining > 0 and since_report >= report_interval:
            since_report = 0
            mins = (remaining + 59) // 60
            _write_log_line(f"  {progress_prefix}剩余 {mins} 分钟", log_file)


def read_csv_smart(path: Path) -> str:
    """Reads CSV supporting UTF-8 BOM, UTF-8 without BOM, and Excel GBK/GB18030."""
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("gb18030", errors="replace")


def _load_state(state_file: Path) -> dict[str, Any] | None:
    if not state_file.exists():
        return None
    try:
        return json.loads(state_file.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def _save_state(
    state_file: Path, batch_id: str, target: int, label: str, created: int
) -> None:
    state_file.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "batch_id": batch_id,
        "target": int(target),
        "label": label,
        "created": int(created),
    }
    state_file.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _append_emails(emails_output: str, emails: list[str]) -> None:
    if not emails_output or not emails:
        return
    out_path = Path(emails_output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "a", encoding="utf-8") as f:
        for email in emails:
            f.write(f"{email}\n")


def _ensure_config_exists(config_path: Path) -> bool:
    if config_path.exists():
        return True
    print(f"[ERR] 未找到配置文件: {config_path}")
    print("      请先运行「1. 首次配置 / 修改配置」或执行 `toolkit setup` 生成 config.json。")
    return False


# ---------------------------------------------------------------------------
# 1. Setup wizard (replaces setup.bat / setup.ps1)
# ---------------------------------------------------------------------------


def run_setup(config_path: Path | None = None) -> int:
    from hidemyemail_generator.main import _whoami

    cfg_path = config_path or default_config_path()
    base_dir = cfg_path.parent
    cfg = load_raw_config(cfg_path)

    print("=== hidemyemail Windows 一体化工具箱 · 首次配置 ===")
    print(f"配置路径: {cfg_path}")
    print()

    # 1. Region
    cur_region = str(cfg.get("region") or "china").lower()
    region_choice = input(
        f"iCloud 区域：1) 中国区 icloud.com.cn  2) 全球 icloud.com [当前 {cur_region}]: "
    ).strip()
    if region_choice == "1":
        region = "china"
    elif region_choice == "2":
        region = "global"
    else:
        region = cur_region if cur_region in ("china", "global") else "china"

    # 2. Cookie file
    cur_cookie = str(cfg.get("cookie_file") or "cookies.txt")
    cookie_path = resolve_cfg_path(cur_cookie, base_dir)
    if not cookie_path.exists():
        print()
        print(f"未找到 {cookie_path}。")
        print("获取方法：用浏览器扩展 Get cookies.txt LOCALLY 导出 Header string，保存为 cookies.txt。")
        entered = input("cookies.txt 路径（直接回车保持默认并跳过验证）: ").strip()
        if entered:
            cur_cookie = entered
            cookie_path = resolve_cfg_path(entered, base_dir)

    # Auto-detect Netscape cookie format and offer in-place conversion
    if cookie_path.exists():
        try:
            raw_cookie_text = cookie_path.read_text(encoding="utf-8-sig", errors="replace")
            if is_netscape_cookie_text(raw_cookie_text):
                print()
                print(f"[INFO] 检测到 {cookie_path.name} 是 Netscape 格式的 Cookie 文件。")
                conv = input("是否自动转换为单行 Header 格式（原文件备份为 .netscape.bak）？[Y/n]: ").strip().lower()
                if conv in ("", "y", "yes"):
                    bak = cookie_path.with_name(cookie_path.name + ".netscape.bak")
                    bak.write_bytes(cookie_path.read_bytes())
                    count, missing = convert_netscape_cookies(bak, cookie_path, as_base64=False)
                    print(f"[OK] 已转换 {count} 条 cookie 到 {cookie_path}（备份：{bak.name}）")
                    if missing:
                        print(f"[WARN] 缺少关键字段: {', '.join(missing)}")
        except Exception as e:
            print(f"[WARN] 检查 Cookie 文件时出现提示: {e}")

    # 3. Validate cookie via whoami
    if cookie_path.exists():
        print()
        print("== 验证 Cookie ==")
        try:
            res = asyncio.run(_whoami(str(cookie_path), region))
            if res.get("ok") and res.get("account"):
                acc = res["account"]
                print(f"[OK] Cookie 有效，Apple ID: {acc.get('apple_id')}")
            elif res.get("error"):
                print(f"[WARN] Cookie 验证失败: {res['error'].get('message')}")
        except Exception as e:
            print(f"[WARN] Cookie 验证异常: {e}")
    else:
        print(f"[WARN] 尚未找到 {cookie_path}，已跳过验证（放入 cookies.txt 后即可刷号）。")

    # 4. Save config.json (unified group mode: 5 per group, 30~60s gap, 60min cooldown, default 10)
    new_cfg = dict(cfg)
    new_cfg["run_mode"] = "exe"
    if getattr(sys, "frozen", False):
        new_cfg["hme_exe"] = Path(sys.executable).name
    new_cfg["region"] = region
    new_cfg["cookie_file"] = cur_cookie
    new_cfg["burst_mode"] = "group"
    new_cfg["daily_target"] = int(new_cfg.get("daily_target") or 10)
    save_raw_config(new_cfg, cfg_path)

    print()
    print(f"[OK] 配置已写入: {cfg_path}")
    print("     默认刷号策略：组模式（默认 10 个，每组 5 个，组内随机 30~60 秒，组间冷却 60 分钟）")
    return 0


# ---------------------------------------------------------------------------
# 2. Burst generator (replaces start-burst.bat / start-burst.ps1)
# ---------------------------------------------------------------------------


def run_burst(
    config_path: Path | None = None,
    target: int = 0,
    label: str = "",
    cooldown_minutes: int = 0,
    max_consecutive_rate_limits: int = 20,
    resume: bool = False,
    interactive_prompt: bool = True,
) -> int:
    from hidemyemail_generator.inbox import connect_db, create_batch, get_batch, set_batch_state
    from hidemyemail_generator.main import _generate, account_summary, fetch_account_info

    cfg_path = config_path or default_config_path()
    if not _ensure_config_exists(cfg_path):
        return 1

    raw_cfg = load_raw_config(cfg_path)
    cfg = resolve_paths(raw_cfg, cfg_path.parent)

    default_target = int(cfg.get("daily_target") or 10)
    if not target and not resume and interactive_prompt:
        entered = input(f"本次刷几个？[默认 {default_target}，直接回车即可或输入数字]: ").strip()
        if entered.isdigit() and int(entered) > 0:
            target = int(entered)
    if not target:
        target = default_target
    if not cooldown_minutes:
        cooldown_minutes = int(cfg.get("cooldown_minutes") or 60)

    group_size = max(1, int(cfg.get("burst_group_size") or 5))
    group_gap = max(1, int(cfg.get("burst_group_gap_seconds") or 45))
    group_jitter = max(0, int(cfg.get("burst_group_jitter_seconds") or 15))
    net_retry_count = max(0, int(cfg.get("network_retry_count") or 3))
    net_retry_seconds = max(1, int(cfg.get("network_retry_seconds") or 60))

    db_file = cfg["db_file"]
    cookie_file = cfg["cookie_file"]
    emails_output = cfg["emails_output"]
    region = str(cfg.get("region") or "china").lower()

    date_str = datetime.datetime.now().strftime("%Y%m%d")
    log_dir = Path(cfg["log_dir"]) / f"{date_str}-burst"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "burst.log"

    state_file = _state_file_for_db(db_file)
    pid_file = _pid_file_for_db(db_file)

    # Guard against concurrent burst runs
    if pid_file.exists():
        try:
            pid_info = json.loads(pid_file.read_text(encoding="utf-8-sig"))
            existing_pid = int(pid_info.get("pid", 0))
            if existing_pid != os.getpid() and is_pid_running(existing_pid):
                _write_log_line(
                    f"[WARN] 检测到已有刷号任务正在运行（PID {existing_pid}）。请先在原窗口按 Ctrl+C 停止，或命令行执行 toolkit stop。",
                    log_file,
                )
                return 1
        except Exception:
            pass

    batch_id: Optional[str] = None
    db_batch_id: Optional[str] = None
    created = 0

    # ── 0. Create or resume batch ──
    if resume and state_file.exists():
        state = _load_state(state_file) or {}
        batch_id = str(state.get("batch_id") or "")
        if not label and state.get("label"):
            label = str(state["label"])
        if target == int(cfg.get("daily_target") or 10) and state.get("target"):
            target = int(state["target"])

        conn = connect_db(db_file)
        try:
            row = get_batch(conn, batch_id) if batch_id else None
            if row is not None:
                db_batch_id = row["id"]
                batch_id = row["id"]
                created = int(row["reserved"])
                set_batch_state(conn, db_batch_id, "running")
            else:
                created = int(state.get("created") or 0)
                if not batch_id:
                    batch_id = "local-" + datetime.datetime.now().strftime("%y%m%d-%H%M")
        finally:
            conn.close()

        if not label:
            label = "burst-" + datetime.datetime.now().strftime("%y%m%d-%H%M")
        _write_log_line(
            f"续跑：batch {batch_id}，已创建 {created} / {target}，label={label}",
            log_file,
        )
    else:
        if not label:
            label = "burst-" + datetime.datetime.now().strftime("%y%m%d-%H%M")
        conn = connect_db(db_file)
        try:
            row = create_batch(
                conn,
                label=label,
                target=target,
                interval_seconds=cooldown_minutes * 60,
            )
            batch_id = row["id"]
            db_batch_id = row["id"]
        finally:
            conn.close()
        _save_state(state_file, batch_id, target, label, 0)
        _write_log_line(
            f"新建 batch {batch_id}（target={target}, cooldown={cooldown_minutes}min, label={label}）",
            log_file,
        )

    if created >= target:
        _write_log_line("已达目标，无需运行", log_file)
        return 0

    low_gap = max(1, group_gap - group_jitter)
    high_gap = group_gap + group_jitter
    mode_text = f"组模式（每组 {group_size} 个，组内 {low_gap}~{high_gap} 秒，组间冷却 {cooldown_minutes} 分钟）"
    _write_log_line(f"模式：目标 {target} 个 ｜ {mode_text}", log_file)
    _write_log_line(
        "提示：运行期间随时按 Ctrl+C 可安全暂停并保存进度，下次选「3. 批量刷号 - 续跑上个批次」继续。",
        log_file,
    )

    # Write PID lock file
    pid_file.parent.mkdir(parents=True, exist_ok=True)
    pid_file.write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "batch_id": batch_id,
                "label": label,
                "target": target,
                "started_at": datetime.datetime.now().isoformat(),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    consecutive_rate_limits = 0
    group_count = 0
    net_retries = 0
    exit_code = 0
    resolved_maildomain_host = ""

    try:
        # Warm up cold iCloud session & resolve account's real maildomain partition
        if Path(cookie_file).exists():
            try:
                warmup = asyncio.run(fetch_account_info(cookie_file, region))
                if isinstance(warmup, dict) and "error" not in warmup:
                    info = account_summary(warmup)
                    resolved_maildomain_host = info.get("maildomain_host") or ""
                    shard_desc = resolved_maildomain_host or "默认分区"
                    _write_log_line(
                        f"会话预热完成：Apple ID={info.get('apple_id')}，分区={shard_desc}",
                        log_file,
                    )
                elif isinstance(warmup, dict) and warmup.get("error"):
                    werr = str(warmup["error"])
                    if (
                        is_auth_error(werr)
                        or "421" in werr
                        or "authentication" in werr.lower()
                    ):
                        _write_log_line(f"会话失效：{werr}", log_file)
                        _write_log_line(
                            "请更新 cookies.txt（浏览器扩展重新导出 Header string），再用「续跑上个批次」或 `--resume` 续跑",
                            log_file,
                        )
                        return 2
                    _write_log_line(f"会话预热跳过（将使用默认分区继续）：{werr}", log_file)
            except Exception as e:
                _write_log_line(f"会话预热跳过（将使用默认分区继续）：{e}", log_file)

        while created < target:
            res = asyncio.run(
                _generate(
                    label=label,
                    count=1,
                    cookie_file=cookie_file,
                    output_file=emails_output,
                    no_output_file=True,
                    region=region,
                    db_file=db_file,
                    no_db=False,
                    batch_id=db_batch_id,
                    maildomain_host=resolved_maildomain_host,
                )
            )

            if res.get("ok"):
                emails = list(res.get("emails") or [])
                created += len(emails) if emails else 1
                consecutive_rate_limits = 0
                net_retries = 0
                group_count += 1
                _append_emails(emails_output, emails)
                _save_state(state_file, batch_id or "", target, label, created)
                first_email = emails[0] if emails else "(unknown)"
                _write_log_line(f"已创建 {created} / {target} : {first_email}", log_file)

                if created >= target:
                    break

                if group_count >= group_size:
                    group_count = 0
                    wait_secs = cooldown_minutes * 60
                    until = (
                        datetime.datetime.now() + datetime.timedelta(seconds=wait_secs)
                    ).strftime("%H:%M:%S")
                    _write_log_line(
                        f"本组完成（第 {group_size} 个）：冷却 {cooldown_minutes} 分钟，预计 {until} 开始下一组（{created} / {target}）",
                        log_file,
                    )
                    _sleep_interruptible(wait_secs, log_file, progress_prefix="组间冷却")
                else:
                    low_gap = max(1, group_gap - group_jitter)
                    high_gap = max(low_gap, group_gap + group_jitter)
                    gap = random.randint(low_gap, high_gap)
                    next_at = (
                        datetime.datetime.now() + datetime.timedelta(seconds=gap)
                    ).strftime("%H:%M:%S")
                    _write_log_line(
                        f"本组小间隔 {gap} 秒（预计 {next_at} 创建本组第 {group_count + 1} 个）",
                        log_file,
                    )
                    _sleep_interruptible(gap, log_file)
                continue

            err = res.get("error") or {}
            err_code = str(err.get("code") or "")
            err_msg = str(err.get("message") or "Unknown error")

            if err_code == "-41015":
                consecutive_rate_limits += 1
                if consecutive_rate_limits > max_consecutive_rate_limits:
                    _write_log_line(
                        f"连续 {consecutive_rate_limits} 次限速仍未成功，终止（防止空转）",
                        log_file,
                    )
                    exit_code = 1
                    break
                retry_after = float(err.get("retry_after") or 0)
                cooldown_secs = int(max(retry_after, cooldown_minutes * 60))
                until = (
                    datetime.datetime.now() + datetime.timedelta(seconds=cooldown_secs)
                ).strftime("%H:%M:%S")
                mins = (cooldown_secs + 59) // 60
                _write_log_line(
                    f"撞限速（-41015）：冷却 {mins} 分钟，预计 {until} 自动续跑（{created} / {target}）",
                    log_file,
                )
                _sleep_interruptible(cooldown_secs, log_file, progress_prefix="冷却")
                continue

            if is_network_error(err_msg):
                net_retries += 1
                if net_retries > net_retry_count:
                    _write_log_line(f"网络错误连续 {net_retries} 次，终止：{err_msg}", log_file)
                    exit_code = 1
                    break
                retry_wait = _network_retry_delay(net_retries, net_retry_seconds)
                until = (
                    datetime.datetime.now() + datetime.timedelta(seconds=retry_wait)
                ).strftime("%H:%M:%S")
                _write_log_line(
                    f"网络错误（{err_msg}）：{retry_wait} 秒后重试（第 {net_retries} / {net_retry_count} 次），预计 {until}（{created} / {target}）",
                    log_file,
                )
                _sleep_interruptible(retry_wait, log_file)
                continue

            if is_auth_error(err_msg):
                _write_log_line(f"会话失效：{err_msg}", log_file)
                _write_log_line(
                    "请更新 cookies.txt（浏览器扩展重新导出 Header string），再用「续跑上个批次」或 `--resume` 续跑",
                    log_file,
                )
                exit_code = 2
                break

            _write_log_line(f"其它错误，终止：{err_msg}", log_file)
            exit_code = 1
            break

        if exit_code == 0 and created >= target:
            if db_batch_id:
                conn = connect_db(db_file)
                try:
                    set_batch_state(conn, db_batch_id, "finished")
                finally:
                    conn.close()
            _write_log_line(f"完成：共创建 {created} 个（batch {batch_id}）", log_file)
            _write_log_line(f"地址见 {emails_output}；日志：{log_file}", log_file)
    except KeyboardInterrupt:
        _save_state(state_file, batch_id or "", target, label, created)
        if db_batch_id:
            conn = connect_db(db_file)
            try:
                set_batch_state(conn, db_batch_id, "paused")
            finally:
                conn.close()
        _write_log_line(
            f"已手动中断（已创建 {created} / {target}，batch {batch_id}），下次可选择「续跑上个批次」继续。",
            log_file,
        )
        exit_code = 130
    finally:
        try:
            if pid_file.exists():
                cur_info = json.loads(pid_file.read_text(encoding="utf-8-sig"))
                if int(cur_info.get("pid", 0)) == os.getpid():
                    pid_file.unlink(missing_ok=True)
        except Exception:
            pass

    return exit_code


# ---------------------------------------------------------------------------
# 3. Stop burst (replaces stop-burst.bat / stop-burst.ps1)
# ---------------------------------------------------------------------------


def run_stop(config_path: Path | None = None) -> int:
    cfg_path = config_path or default_config_path()
    base_dir = cfg_path.parent
    raw_cfg = load_raw_config(cfg_path)
    cfg = resolve_paths(raw_cfg, base_dir)

    db_file = cfg["db_file"]
    pid_file = _pid_file_for_db(db_file)
    state_file = _state_file_for_db(db_file)

    stopped_any = False
    if pid_file.exists():
        try:
            info = json.loads(pid_file.read_text(encoding="utf-8-sig"))
            pid = int(info.get("pid", 0))
            if pid and pid != os.getpid() and is_pid_running(pid):
                if terminate_pid(pid):
                    print(f"[OK] 已停止刷号进程（PID {pid}）")
                    stopped_any = True
                else:
                    print(f"[WARN] 尝试终止 PID {pid} 失败，请检查权限或手动关闭窗口")
            else:
                print("[OK] 未检测到运行中的刷号进程（已清理残留 PID 文件）。")
        except Exception as e:
            print(f"[WARN] 读取 PID 文件失败: {e}")
        finally:
            pid_file.unlink(missing_ok=True)
    else:
        print("[OK] 当前没有记录运行中的刷号进程。")

    if stopped_any:
        time.sleep(1)

    state = _load_state(state_file)
    if state:
        print(
            f"当前批次: {state.get('batch_id')}（label={state.get('label')}，"
            f"已创建 {state.get('created', 0)} / {state.get('target', '?')}）"
        )
        print("如需继续该批次，请双击本程序选择「3. 批量刷号 - 续跑上个批次」，或命令行执行:")
        exe_name = Path(sys.executable).name if getattr(sys, "frozen", False) else "hidemyemail"
        print(f"  {exe_name} toolkit burst --resume")
    return 0


# ---------------------------------------------------------------------------
# 4. Sync & archive (replaces sync.bat / sync.ps1)
# ---------------------------------------------------------------------------


def run_sync(config_path: Path | None = None) -> int:
    from hidemyemail_generator.inbox import (
        connect_db,
        export_csv_files,
        list_addresses,
        load_config,
        mark_address,
        sync_inbox,
    )
    from hidemyemail_generator.main import _list, _print_messages, _sync_hme_to_db

    cfg_path = config_path or default_config_path()
    if not _ensure_config_exists(cfg_path):
        return 1

    raw_cfg = load_raw_config(cfg_path)
    cfg = resolve_paths(raw_cfg, cfg_path.parent)

    date_str = datetime.datetime.now().strftime("%Y%m%d")
    log_dir = Path(cfg["log_dir"]) / date_str
    log_dir.mkdir(parents=True, exist_ok=True)
    Path(cfg["export_dir"]).mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "sync.log"

    summary: dict[str, Any] = {
        "synced_cloud": 0,
        "new_messages": 0,
        "new_codes": 0,
        "marked_trash": 0,
        "exported": False,
        "cloud_list_ok": False,
    }

    cookie_file = cfg["cookie_file"]
    region = str(cfg.get("region") or "china").lower()
    db_file = cfg["db_file"]
    inbox_cfg_file = cfg["inbox_config"]

    # 1. sync-hme
    _write_log_line("=== sync-hme 开始 ===", log_file)
    try:
        count = asyncio.run(_sync_hme_to_db(cookie_file, region, db_file))
        summary["synced_cloud"] = count
        _write_log_line(f"sync-hme 完成：{count} 个云端地址已入库", log_file)
    except Exception as e:
        _write_log_line(f"sync-hme 失败（可能是 cookie 失效）：{e}", log_file)

    # 2. inbox sync
    _write_log_line("=== inbox sync 开始 ===", log_file)
    try:
        inbox_cfg = load_config(inbox_cfg_file)
        inserted = sync_inbox(inbox_cfg, db_file=db_file, limit=100)
        summary["new_messages"] = len(inserted)
        summary["new_codes"] = sum(1 for row in inserted if row.get("code"))
        _write_log_line(
            f"inbox sync 完成：新增 {len(inserted)} 封（含验证码 {summary['new_codes']} 条）",
            log_file,
        )
        _print_messages(db_file, only_codes=True, limit=20)
    except FileNotFoundError:
        _write_log_line("inbox sync 跳过：尚未配置 IMAP（inbox_config.json 不存在）", log_file)
    except Exception as e:
        _write_log_line(f"inbox sync 失败/跳过：{e}", log_file)

    # 3. Reconcile deleted cloud addresses
    if bool(cfg.get("reconcile_enabled", True)):
        _write_log_line("=== 删除对账开始 ===", log_file)
        try:
            active_res = asyncio.run(_list(None, True, cookie_file, region))
            inactive_res = asyncio.run(_list(None, False, cookie_file, region))
            if not active_res.get("ok") or not inactive_res.get("ok"):
                raise RuntimeError("云端列表获取不完整（active/inactive 任一失败），为安全跳过本次对账")

            cloud_emails: set[str] = set()
            for item in active_res.get("addresses") or []:
                if item.get("email"):
                    cloud_emails.add(str(item["email"]).lower())
            for item in inactive_res.get("addresses") or []:
                if item.get("email"):
                    cloud_emails.add(str(item["email"]).lower())
            summary["cloud_list_ok"] = True

            conn = connect_db(db_file)
            try:
                local_rows = list_addresses(conn, limit=100_000)
                deleted = [
                    row
                    for row in local_rows
                    if str(row["source"]) == "icloud"
                    and str(row["email"]).lower() not in cloud_emails
                    and str(row["state"]) != "trash"
                ]
                for row in deleted:
                    mark_address(conn, row["email"], "trash")
                    _write_log_line(
                        f"对账：{row['email']} 已从 iCloud 删除，本地标 trash",
                        log_file,
                    )
            finally:
                conn.close()

            summary["marked_trash"] = len(deleted)
            _write_log_line(
                f"对账完成：云端 {len(cloud_emails)} 个，本地 {len(local_rows)} 个，新标 trash {len(deleted)} 个",
                log_file,
            )
        except Exception as e:
            _write_log_line(f"对账跳过：{e}", log_file)

    # 4. Export CSV
    month_str = datetime.datetime.now().strftime("%Y%m")
    exp_dir = Path(cfg["export_dir"]) / month_str
    try:
        outputs = export_csv_files(db_file=db_file, export_dir=str(exp_dir))
        if (exp_dir / "addresses.csv").exists():
            summary["exported"] = True
            _write_log_line(f"已导出 CSV 到 {exp_dir} ({', '.join(outputs.keys())})", log_file)
        else:
            _write_log_line("导出失败或未找到 addresses.csv", log_file)
    except Exception as e:
        _write_log_line(f"导出 CSV 失败：{e}", log_file)

    # 5. Summary
    _write_log_line("=== 汇总 ===", log_file)
    for k, v in summary.items():
        _write_log_line(f"  {k} = {v}", log_file)
    _write_log_line(f"日志：{log_file}", log_file)
    return 0


# ---------------------------------------------------------------------------
# 5. Batch retag (replaces retag.bat / retag.ps1)
# ---------------------------------------------------------------------------


def _parse_retag_plan(csv_path: Path) -> list[dict[str, Any]]:
    text = read_csv_smart(csv_path)
    reader = csv.DictReader(io.StringIO(text))
    plan: list[dict[str, Any]] = []
    for row in reader:
        email = (row.get("邮箱") or "").strip()
        if not email:
            continue
        new_label_raw = row.get("新标签") or ""
        new_note_raw = row.get("新备注") or ""

        label_action = None
        label_value = None
        if new_label_raw.strip() == "":
            pass
        elif new_label_raw.strip() == "-":
            label_action = "clear"
            label_value = ""
        else:
            label_action = "set"
            label_value = new_label_raw

        note_action = None
        note_value = None
        if new_note_raw.strip() == "":
            pass
        elif new_note_raw.strip() == "-":
            note_action = "clear"
            note_value = ""
        else:
            note_action = "set"
            note_value = new_note_raw

        if label_action or note_action:
            plan.append(
                {
                    "email": email,
                    "label_action": label_action,
                    "label_value": label_value,
                    "note_action": note_action,
                    "note_value": note_value,
                }
            )
    return plan


def run_retag(
    config_path: Path | None = None,
    action: str = "",
    yes: bool = False,
    csv_file: Path | None = None,
) -> int:
    from hidemyemail_generator.inbox import connect_db, list_addresses
    from hidemyemail_generator.main import _update_metadata, _write_through

    cfg_path = config_path or default_config_path()
    if not _ensure_config_exists(cfg_path):
        return 1

    raw_cfg = load_raw_config(cfg_path)
    cfg = resolve_paths(raw_cfg, cfg_path.parent)
    csv_path = csv_file or (cfg_path.parent / "retag.csv")

    mode = (action or "").lower().strip()
    if mode not in ("template", "dry-run", "apply"):
        print()
        print("批量改标签/备注，选择操作：")
        print("  1. 生成/刷新模板 retag.csv（导出当前地址清单）")
        print("  2. 预览变更（按 retag.csv，不实际修改）")
        print("  3. 执行修改（按 retag.csv）")
        choice = input("输入 1/2/3: ").strip()
        mode = {"1": "template", "2": "dry-run", "3": "apply"}.get(choice, "")
        if not mode:
            print("无效选择")
            return 1

    db_file = cfg["db_file"]
    cookie_file = cfg["cookie_file"]
    region = str(cfg.get("region") or "china").lower()

    if mode == "template":
        print("读取本地库地址...")
        conn = connect_db(db_file)
        try:
            rows = list_addresses(conn, limit=100_000)
        finally:
            conn.close()
        if not rows:
            print("[ERR] 本地库没有地址（请先运行一次同步归档 sync）")
            return 1
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["邮箱", "当前标签", "当前备注", "新标签", "新备注"])
            for row in rows:
                writer.writerow(
                    [row["email"], row["label"] or "", row["note"] or "", "", ""]
                )
        print()
        print(f"[OK] 已生成模板：{csv_path}（共 {len(rows)} 条）")
        print("     用 Excel 填写 新标签/新备注 列：留空=保持，填文字=修改，单个减号=清空")
        print("     填好后再次进入批量改标签，选 2 预览、选 3 执行")
        return 0

    if not csv_path.exists():
        print(f"[ERR] 找不到 {csv_path}，请先运行一次生成模板（选 1）")
        return 1

    plan = _parse_retag_plan(csv_path)
    if not plan:
        print("[OK] 没有需要修改的行（新标签/新备注 均为空）")
        return 0

    print()
    print(f"将执行以下 {len(plan)} 条修改：")
    for p in plan:
        if p["label_action"] == "clear":
            ld = "清空"
        elif p["label_action"] == "set":
            ld = f"改为「{p['label_value']}」"
        else:
            ld = "保持不变"

        if p["note_action"] == "clear":
            nd = "清空"
        elif p["note_action"] == "set":
            nd = f"改为「{p['note_value']}」"
        else:
            nd = "保持不变"

        print(f"  {p['email']}\n      标签: {ld}\n      备注: {nd}")

    if mode == "dry-run":
        print()
        print("[预览模式] 未做任何修改。确认无误后选择执行（选项 3）。")
        return 0

    if not yes:
        print()
        confirm = input(f"确认执行以上 {len(plan)} 条修改？输入 y 继续: ").strip().lower()
        if confirm != "y":
            print("已取消，未做任何修改。")
            return 0

    ok_count = 0
    fail_count = 0
    for p in plan:
        print()
        print(f"== {p['email']} ==")
        res = asyncio.run(
            _update_metadata(
                p["email"],
                p["label_value"] if p["label_action"] else None,
                p["note_value"] if p["note_action"] else None,
                cookie_file,
                region,
            )
        )
        if res.get("ok"):
            _write_through(db_file, res)
            ok_count += 1
            print("[OK] 已更新（云端与本地库已同步）")
        else:
            fail_count += 1
            err_msg = (res.get("error") or {}).get("message") or "Unknown error"
            print(f"[FAIL] 更新失败：{err_msg}")
        time.sleep(1.5)

    print()
    print(f"完成：成功 {ok_count} 条，失败 {fail_count} 条")
    return 1 if fail_count > 0 else 0


# ---------------------------------------------------------------------------
# 6. IMAP Inbox setup wizard (replaces inbox.bat / inbox.ps1)
# ---------------------------------------------------------------------------


def run_inbox_setup(
    config_path: Path | None = None, icloud_email: str = ""
) -> int:
    from hidemyemail_generator.inbox import InboxConfig, connect_db, save_config, sync_inbox
    from hidemyemail_generator.main import _print_messages

    cfg_path = config_path or default_config_path()
    if not _ensure_config_exists(cfg_path):
        return 1

    raw_cfg = load_raw_config(cfg_path)
    cfg = resolve_paths(raw_cfg, cfg_path.parent)
    inbox_cfg_file = cfg["inbox_config"]
    db_file = cfg["db_file"]

    email = icloud_email.strip()
    while not email or "@" not in email:
        print("请输入完整的 iCloud 邮箱地址（形如 xxxx@icloud.com；不是 Apple ID / QQ 邮箱）")
        entered = input("iCloud 邮箱: ").strip()
        if entered and "@" in entered:
            email = entered
        else:
            print("[WARN] 必须包含 @，请重新输入。")
    print(f"使用邮箱: {email}")

    max_tries = 3
    ok = False
    for attempt in range(1, max_tries + 1):
        print()
        print("请【粘贴】应用专用密码（输入不显示，属正常）。")
        print("若还没有：appleid.apple.com → 登录与安全 → 应用专用密码 → 生成（格式 xxxx-xxxx-xxxx-xxxx）")
        password = getpass.getpass("应用专用密码: ").strip()
        if not password:
            print("[WARN] 密码为空，重试")
            continue

        inbox_cfg = InboxConfig(
            host="imap.mail.me.com",
            port=993,
            username=email,
            password=password,
            folder="INBOX",
            use_ssl=True,
        )
        save_config(inbox_cfg, inbox_cfg_file)
        connect_db(db_file).close()

        print("== 校验登录（试收一次） ==")
        try:
            inserted = sync_inbox(inbox_cfg, db_file=db_file, limit=20)
            print(f"[OK] IMAP 登录成功，拉取到 {len(inserted)} 封新邮件")
            _print_messages(db_file, only_codes=True, limit=10)
            ok = True
            break
        except Exception as e:
            print(f"[WARN] 登录失败（第 {attempt}/{max_tries} 次）：{e}")
            print("   可能原因：")
            print("   - 密码粘贴不完整 / 不是这个账号的应用专用密码")
            print("   - 邮箱地址不是 @icloud.com 结尾（Apple 要求用 iCloud 邮箱登录 IMAP）")
            print("   - 账号未开通 iCloud 邮件（iPhone 设置 → iCloud → 邮件 里可开通）")

    print()
    if ok:
        print(f"全部完成 ✅  收件配置已保存：{inbox_cfg_file}")
        print("注意：应用专用密码只保存在本机，请勿分享该文件。")
        return 0

    print("[ERR] 3 次都未通过。可稍后重新运行本向导；如确认邮箱无误且已开通 iCloud 邮件，请重新生成应用专用密码再试。")
    return 1


# ---------------------------------------------------------------------------
# Click CLI group: `toolkit`
# ---------------------------------------------------------------------------


@click.group(name="toolkit")
def toolkitgroup():
    "Windows all-in-one toolkit workflows (setup/burst/stop/sync/retag/inbox-setup) / 一体化工具箱命令"
    pass


@toolkitgroup.command(name="setup")
@click.option("--config", "config_file", type=click.Path(), help="config.json 路径")
def toolkit_setup_cmd(config_file: Optional[str]):
    "First-time setup wizard / 首次配置向导"
    code = run_setup(Path(config_file) if config_file else None)
    if code:
        sys.exit(code)


@toolkitgroup.command(name="burst")
@click.option("--target", default=0, type=int, help="本次刷号目标数量（默认 10）")
@click.option("--label", default="", help="标签（默认自动生成 burst-yyMMdd-HHmm）")
@click.option("--cooldown-minutes", default=0, type=int, help="组间或限速冷却分钟数")
@click.option("--max-consecutive-rate-limits", default=20, type=int, show_default=True)
@click.option("--resume", is_flag=True, default=False, help="续跑上个批次")
@click.option("--config", "config_file", type=click.Path(), help="config.json 路径")
def toolkit_burst_cmd(
    target: int,
    label: str,
    cooldown_minutes: int,
    max_consecutive_rate_limits: int,
    resume: bool,
    config_file: Optional[str],
):
    "Batch generate addresses in group mode (5/group, 30~60s gap, 60m cooldown) / 批量刷号"
    code = run_burst(
        config_path=Path(config_file) if config_file else None,
        target=target,
        label=label,
        cooldown_minutes=cooldown_minutes,
        max_consecutive_rate_limits=max_consecutive_rate_limits,
        resume=resume,
        interactive_prompt=True,
    )
    if code:
        sys.exit(code)


@toolkitgroup.command(name="stop")
@click.option("--config", "config_file", type=click.Path(), help="config.json 路径")
def toolkit_stop_cmd(config_file: Optional[str]):
    "Stop running burst process / 停止正在运行的刷号"
    code = run_stop(Path(config_file) if config_file else None)
    if code:
        sys.exit(code)


@toolkitgroup.command(name="sync")
@click.option("--config", "config_file", type=click.Path(), help="config.json 路径")
def toolkit_sync_cmd(config_file: Optional[str]):
    "Sync cloud addresses, IMAP inbox, reconcile trash, export CSV / 同步归档"
    code = run_sync(Path(config_file) if config_file else None)
    if code:
        sys.exit(code)


@toolkitgroup.command(name="retag")
@click.argument(
    "action",
    required=False,
    default="",
    type=click.Choice(["", "template", "dry-run", "apply"], case_sensitive=False),
)
@click.option("--yes", "-y", is_flag=True, default=False, help="跳过确认直接执行")
@click.option("--csv", "csv_file", type=click.Path(), help="自定义 retag.csv 路径")
@click.option("--config", "config_file", type=click.Path(), help="config.json 路径")
def toolkit_retag_cmd(
    action: str, yes: bool, csv_file: Optional[str], config_file: Optional[str]
):
    "Batch update labels/notes via Excel CSV template / 批量改标签备注"
    code = run_retag(
        config_path=Path(config_file) if config_file else None,
        action=action,
        yes=yes,
        csv_file=Path(csv_file) if csv_file else None,
    )
    if code:
        sys.exit(code)


@toolkitgroup.command(name="inbox-setup")
@click.option("--email", "icloud_email", default="", help="完整 @icloud.com 邮箱地址")
@click.option("--config", "config_file", type=click.Path(), help="config.json 路径")
def toolkit_inbox_setup_cmd(icloud_email: str, config_file: Optional[str]):
    "Configure iCloud IMAP inbox with login check / 配置 IMAP 收件"
    code = run_inbox_setup(
        config_path=Path(config_file) if config_file else None,
        icloud_email=icloud_email,
    )
    if code:
        sys.exit(code)


@toolkitgroup.command(name="convert-cookies")
@click.argument("source", type=click.Path(exists=True, dir_okay=False))
@click.option("--out", default="cookies.txt", show_default=True, type=click.Path())
@click.option("--base64", "as_base64", is_flag=True, default=False, help="输出 BASE64 格式")
def toolkit_convert_cookies_cmd(source: str, out: str, as_base64: bool):
    "Convert Netscape cookie txt to Header or BASE64 / 转换 Netscape 格式 Cookie"
    src_path = Path(source)
    out_path = resolve_cfg_path(out, app_root())
    try:
        count, missing = convert_netscape_cookies(src_path, out_path, as_base64=as_base64)
    except Exception as e:
        raise click.ClickException(str(e)) from e
    print(f"[OK] 已写入 {out_path}（{count} 个 cookie）")
    if missing:
        print(f"[WARN] 未检测到关键字段：{', '.join(missing)}")
    else:
        print("[OK] 已包含全部关键授权字段。")


@toolkitgroup.command(name="menu")
def toolkit_menu_cmd():
    "Open interactive menu / 打开交互式主菜单"
    toolkit_main_menu()


# ---------------------------------------------------------------------------
# Interactive double-click menu
# ---------------------------------------------------------------------------


def _pause() -> None:
    try:
        input("\n按 Enter 返回菜单...")
    except (EOFError, KeyboardInterrupt):
        pass


def _utilities_menu(cfg_path: Path) -> None:
    from hidemyemail_generator.inbox import connect_db, list_addresses, list_batches
    from hidemyemail_generator.main import (
        _list,
        _print_batches,
        _print_messages,
        _whoami,
        quotacommand,
    )

    while True:
        raw_cfg = load_raw_config(cfg_path)
        cfg = resolve_paths(raw_cfg, cfg_path.parent)
        print()
        print("──────────── 实用工具 ────────────")
        print("  1. 查看当前 Cookie 账号 (whoami)")
        print("  2. 查看最近验证码 (inbox codes)")
        print("  3. 查看最近收件 (inbox messages)")
        print("  4. 查看本地邮箱地址 (inbox addresses)")
        print("  5. 估算当前剩余配额 (quota)")
        print("  6. 查看历史刷号批次 (batch list)")
        print("  7. 查看云端活跃地址 (list --active)")
        print("  8. 查看云端停用地址 (list --inactive)")
        print("  9. Netscape 格式 Cookie 转换")
        print("  0. 返回主菜单")
        print("──────────────────────────────────")
        try:
            choice = input("请选择 [0-9]: ").strip()
        except (EOFError, KeyboardInterrupt):
            return

        if choice == "0":
            return

        try:
            if choice == "1":
                asyncio.run(_whoami(cfg["cookie_file"], str(cfg.get("region") or "china")))
            elif choice == "2":
                _print_messages(cfg["db_file"], only_codes=True, limit=30)
            elif choice == "3":
                _print_messages(cfg["db_file"], only_codes=False, limit=30)
            elif choice == "4":
                conn = connect_db(cfg["db_file"])
                try:
                    rows = list_addresses(conn, limit=100)
                finally:
                    conn.close()
                from rich.table import Table

                table = Table(title=f"本地地址（最近 {len(rows)} 条）")
                table.add_column("邮箱")
                table.add_column("标签")
                table.add_column("状态")
                table.add_column("来源")
                table.add_column("更新时间")
                for row in rows:
                    table.add_row(
                        row["email"],
                        row["label"] or "",
                        row["state"],
                        row["source"],
                        row["updated_at"],
                    )
                Console().print(table)
            elif choice == "5":
                quotacommand.callback(db_file=cfg["db_file"], result_json=None)
            elif choice == "6":
                conn = connect_db(cfg["db_file"])
                try:
                    _print_batches(list_batches(conn, limit=30))
                finally:
                    conn.close()
            elif choice == "7":
                asyncio.run(_list(None, True, cfg["cookie_file"], str(cfg.get("region") or "china")))
            elif choice == "8":
                asyncio.run(_list(None, False, cfg["cookie_file"], str(cfg.get("region") or "china")))
            elif choice == "9":
                src_input = input("Netscape 源文件完整路径: ").strip().strip('"')
                if not src_input:
                    continue
                out_input = input("输出文件 [默认 cookies.txt]: ").strip().strip('"') or "cookies.txt"
                out_path = resolve_cfg_path(out_input, cfg_path.parent)
                count, missing = convert_netscape_cookies(
                    Path(src_input),
                    out_path,
                    as_base64=False,
                )
                print(f"[OK] 已转换为 Header 格式并写入 {out_path}（共 {count} 条 cookie）。")
                if missing:
                    print(f"[WARN] 缺少关键字段: {', '.join(missing)}")
            else:
                print("无效选择，请重新输入。")
                continue
        except Exception as e:
            print(f"[ERR] 执行失败：{e}")
        _pause()


def toolkit_main_menu(config_path: Path | None = None) -> None:
    configure_utf8_console()
    cfg_path = config_path or default_config_path()

    while True:
        base_dir = cfg_path.parent
        cfg_exists = cfg_path.exists()
        raw_cfg = load_raw_config(cfg_path)
        cfg = resolve_paths(raw_cfg, base_dir)
        cookie_ok = Path(cfg["cookie_file"]).exists()
        pid_file = _pid_file_for_db(cfg["db_file"])
        running_pid = None
        if pid_file.exists():
            try:
                p = int(json.loads(pid_file.read_text(encoding="utf-8-sig")).get("pid", 0))
                if p and p != os.getpid() and is_pid_running(p):
                    running_pid = p
            except Exception:
                pass

        print()
        print("========================================================")
        print(f"  HideMyEmail Windows 一体化工具箱  ({TOOLKIT_VERSION})")
        print("========================================================")
        print(f"  工作目录 : {base_dir}")
        status_cfg = "已配置" if cfg_exists else "未配置（请先选 1）"
        status_ck = "已找到" if cookie_ok else "未找到"
        print(
            f"  当前状态 : 配置={status_cfg} | 区域={cfg['region']} | Cookie={status_ck}"
        )
        if running_pid:
            print(f"  提示     : 检测到另一刷号窗口运行中（PID {running_pid}）")
        print("--------------------------------------------------------")
        print("  1. 首次配置 / 修改配置")
        print("  2. 批量刷号 - 新建任务")
        print("  3. 批量刷号 - 续跑上个批次")
        print("  4. 同步归档（入库/收件/对账/导出）")
        print("  5. 批量改标签/备注（CSV 模板）")
        print("  6. 配置 IMAP 收件（用于拉取邮件和验证码）")
        print("  7. 实用工具（查看账号/配额/历史/Cookie转换）")
        print("  0. 退出")
        print("========================================================")

        try:
            choice = input("请选择操作 [0-7]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            return

        if choice == "0":
            return

        try:
            if choice == "1":
                run_setup(cfg_path)
            elif choice == "2":
                run_burst(config_path=cfg_path, resume=False, interactive_prompt=True)
            elif choice == "3":
                run_burst(config_path=cfg_path, resume=True, interactive_prompt=False)
            elif choice == "4":
                run_sync(cfg_path)
            elif choice == "5":
                run_retag(config_path=cfg_path)
            elif choice == "6":
                run_inbox_setup(cfg_path)
            elif choice == "7":
                _utilities_menu(cfg_path)
                continue
            else:
                print("无效选择，请输入 0~7。")
                continue
        except Exception as e:
            print(f"[ERR] 执行过程中发生异常：{e}")
        _pause()
