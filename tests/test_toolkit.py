import json
import os
from pathlib import Path

from click.testing import CliRunner

from hidemyemail_generator.hidemyemail import (
    HideMyEmail,
    _is_transient_icloud_json_error,
)
from hidemyemail_generator.inbox import connect_db, upsert_address
from hidemyemail_generator.main import cli
from hidemyemail_generator.toolkit import (
    _append_emails,
    _network_retry_delay,
    _parse_retag_plan,
    convert_netscape_cookies,
    is_auth_error,
    is_netscape_cookie_text,
    is_network_error,
    is_pid_running,
    load_raw_config,
    read_csv_smart,
    resolve_paths,
    run_retag,
    run_stop,
    save_raw_config,
)


def test_config_roundtrip_and_path_resolution(tmp_path: Path):
    cfg_path = tmp_path / "config.json"
    cfg = load_raw_config(cfg_path)
    assert cfg["burst_mode"] == "group"
    assert cfg["burst_group_size"] == 5
    assert cfg["burst_group_gap_seconds"] == 45
    assert cfg["burst_group_jitter_seconds"] == 15
    assert cfg["daily_target"] == 10
    cfg["region"] = "china"
    cfg["daily_target"] = 25
    save_raw_config(cfg, cfg_path)

    loaded = load_raw_config(cfg_path)
    assert loaded["region"] == "china"
    assert loaded["daily_target"] == 25

    resolved = resolve_paths(loaded, tmp_path)
    assert Path(resolved["db_file"]) == (tmp_path / "hidemyemail.db").resolve()
    assert Path(resolved["emails_output"]) == (tmp_path / "emails.txt").resolve()


def test_netscape_cookie_detection_and_conversion(tmp_path: Path):
    sample = (
        "# Netscape HTTP Cookie File\n"
        ".icloud.com.cn\tTRUE\t/\tTRUE\t0\tX-APPLE-WEBAUTH-TOKEN\ttok123\n"
        ".icloud.com.cn\tTRUE\t/\tTRUE\t0\tX-APPLE-WEBAUTH-USER\tusr456\n"
        ".icloud.com.cn\tTRUE\t/\tTRUE\t0\tX-APPLE-DS-WEB-SESSION-TOKEN\tsess789\n"
    )
    assert is_netscape_cookie_text(sample)

    src = tmp_path / "exported.txt"
    src.write_text(sample, encoding="utf-8")

    out_hdr = tmp_path / "cookies.txt"
    count, missing = convert_netscape_cookies(src, out_hdr, as_base64=False)
    assert count == 3
    assert missing == []
    assert "X-APPLE-WEBAUTH-TOKEN=tok123" in out_hdr.read_text(encoding="utf-8")

    out_b64 = tmp_path / "cookies_b64.txt"
    count2, missing2 = convert_netscape_cookies(src, out_b64, as_base64=True)
    assert count2 == 3
    assert missing2 == []
    assert out_b64.read_text(encoding="utf-8").startswith("HIDEMYEMAIL_COOKIE_BASE64=")


def test_retag_template_and_gbk_utf8_parsing(tmp_path: Path):
    cfg_path = tmp_path / "config.json"
    save_raw_config(load_raw_config(cfg_path), cfg_path)

    db_file = tmp_path / "hidemyemail.db"
    conn = connect_db(str(db_file))
    try:
        upsert_address(conn, "a@icloud.com", label="旧标签", note="旧备注", source="icloud")
        upsert_address(conn, "b@icloud.com", label="⭐Emoji标签", note="备注", source="icloud")
        conn.commit()
    finally:
        conn.close()

    csv_path = tmp_path / "retag.csv"
    assert run_retag(config_path=cfg_path, action="template", csv_file=csv_path) == 0
    raw = csv_path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")

    # Simulate Excel editing and saving in GBK
    gbk_csv = tmp_path / "retag_gbk.csv"
    gbk_csv.write_bytes(
        "邮箱,当前标签,当前备注,新标签,新备注\r\n"
        "a@icloud.com,旧标签,旧备注,新中文标签,-\r\n"
        "b@icloud.com,标签,备注,,\r\n".encode("gbk")
    )
    assert "新中文标签" in read_csv_smart(gbk_csv)
    plan = _parse_retag_plan(gbk_csv)
    assert len(plan) == 1
    assert plan[0]["email"] == "a@icloud.com"
    assert plan[0]["label_action"] == "set"
    assert plan[0]["label_value"] == "新中文标签"
    assert plan[0]["note_action"] == "clear"
    assert plan[0]["note_value"] == ""

    assert run_retag(config_path=cfg_path, action="dry-run", csv_file=gbk_csv) == 0


def test_append_emails_and_error_classifiers(tmp_path: Path):
    out = tmp_path / "emails.txt"
    _append_emails(str(out), ["first@icloud.com"])
    _append_emails(str(out), ["second@icloud.com"])
    raw = out.read_bytes()
    assert b"\r\r\n" not in raw
    assert out.read_text(encoding="utf-8").splitlines() == [
        "first@icloud.com",
        "second@icloud.com",
    ]

    assert is_network_error("Cannot connect to iCloud")
    assert is_auth_error("Invalid global session")
    assert not is_network_error("Rate limit reached")


def test_pid_check_and_stale_stop(tmp_path: Path):
    assert is_pid_running(os.getpid())
    cfg_path = tmp_path / "config.json"
    save_raw_config(load_raw_config(cfg_path), cfg_path)
    pid_file = tmp_path / "burst.pid"
    pid_file.write_text(json.dumps({"pid": 9999999}), encoding="utf-8")
    assert run_stop(cfg_path) == 0
    assert not pid_file.exists()


def test_cli_toolkit_help():
    runner = CliRunner()
    res = runner.invoke(cli, ["toolkit", "--help"])
    assert res.exit_code == 0
    for sub in ("setup", "burst", "stop", "sync", "retag", "inbox-setup", "convert-cookies", "menu"):
        assert sub in res.output
    assert ".bat" not in res.output


def test_transient_icloud_error_detection_and_backoff():
    assert _is_transient_icloud_json_error(
        {"success": False, "error": {"errorCode": "-1", "errorMessage": "Cannot connect to iCloud"}}
    )
    assert not _is_transient_icloud_json_error(
        {"success": False, "error": {"errorCode": "-41015", "errorMessage": "Cannot connect to iCloud"}}
    )
    assert not _is_transient_icloud_json_error(
        {"success": False, "error": {"errorCode": "-1", "errorMessage": "Invalid global session"}}
    )
    assert not _is_transient_icloud_json_error({"success": True, "result": {}})

    assert _network_retry_delay(1, 60) == 10
    assert _network_retry_delay(2, 60) == 30
    assert _network_retry_delay(3, 60) == 60
    assert _network_retry_delay(5, 60) == 60
    assert _network_retry_delay(2, 20) == 20


def test_request_json_fast_retries_transient_cannot_connect(monkeypatch):
    import hidemyemail_generator.hidemyemail as hme_mod

    sleep_calls = []

    async def fake_sleep(delay):
        sleep_calls.append(delay)

    monkeypatch.setattr(hme_mod.asyncio, "sleep", fake_sleep)

    class FakeResp:
        def __init__(self, payload):
            self._payload = payload

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def json(self):
            return self._payload

    class FakeSession:
        def __init__(self, responses):
            self._responses = list(responses)
            self.calls = 0

        def request(self, method, url, **kwargs):
            self.calls += 1
            return FakeResp(self._responses.pop(0))

    def drive(coro):
        try:
            while True:
                coro.send(None)
        except StopIteration as stop:
            return stop.value

    # Transient error on 1st call -> recovers on 2nd call after 2s delay
    client = HideMyEmail(region="china")
    client.s = FakeSession(
        [
            {"success": False, "error": {"errorCode": "-1", "errorMessage": "Cannot connect to iCloud"}},
            {"success": True, "result": {"hme": "ok@icloud.com"}},
        ]
    )
    res = drive(client._request_json("POST", "https://example.com/generate"))
    assert res["success"] is True
    assert client.s.calls == 2
    assert sleep_calls == [2]

    # Rate limit (-41015) must NOT retry
    sleep_calls.clear()
    client2 = HideMyEmail(region="china")
    client2.s = FakeSession(
        [{"success": False, "error": {"errorCode": "-41015", "errorMessage": "Rate limit"}}]
    )
    res2 = drive(client2._request_json("POST", "https://example.com/generate"))
    assert res2["success"] is False
    assert client2.s.calls == 1
    assert sleep_calls == []
