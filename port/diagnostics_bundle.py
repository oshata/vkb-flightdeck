"""One-click redacted diagnostic and bug-report ZIP bundle builder."""
from __future__ import annotations

import io
import json
import os
import pathlib
import platform
import re
import time
import zipfile

_RE_GH_TOKEN = re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{12,}\b")
_RE_AUTH_HDR = re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer|basic)\s+)[^\s\"']+")
_RE_ENV_SECRET = re.compile(r"(?i)\b(FIREBASE_TOKEN|API_KEY|SECRET_KEY|ACCESS_TOKEN)\s*=\s*[^\s\"']+")
_RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def redact_sensitive_text(
    text: str,
    *,
    home_dir: str | None = None,
    username: str | None = None,
) -> str:
    """Scrub local user paths, emails, and common auth tokens from text."""
    if not text:
        return text
    out = str(text)
    home = (home_dir or os.path.expanduser("~") or "").rstrip("/\\")
    user = username or (os.path.basename(home) if home else "")

    if home and len(home) > 1:
        out = out.replace(home, "~")
        out = out.replace(home.replace("/", "\\"), "~")
    if user and user not in ("root", "user", "home"):
        out = re.sub(rf"/home/{re.escape(user)}(?=/|$|\b)", "~", out, flags=re.IGNORECASE)
        out = re.sub(rf"/Users/{re.escape(user)}(?=/|$|\b)", "~", out, flags=re.IGNORECASE)
        out = re.sub(
            rf"C:\\Users\\{re.escape(user)}(?=\\|/|$|\b)",
            r"C:\\Users\\<user>",
            out,
            flags=re.IGNORECASE,
        )

    out = _RE_GH_TOKEN.sub("<redacted-token>", out)
    out = _RE_AUTH_HDR.sub(r"\1<redacted>", out)
    out = _RE_ENV_SECRET.sub(r"\1=<redacted>", out)
    out = _RE_EMAIL.sub("<redacted-email>", out)
    return out


def redact_obj(
    obj,
    *,
    home_dir: str | None = None,
    username: str | None = None,
):
    """Recursively redact strings inside dicts, lists, and tuples."""
    if isinstance(obj, str):
        return redact_sensitive_text(obj, home_dir=home_dir, username=username)
    if isinstance(obj, dict):
        return {
            redact_sensitive_text(k, home_dir=home_dir, username=username)
            if isinstance(k, str)
            else k: redact_obj(v, home_dir=home_dir, username=username)
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [redact_obj(v, home_dir=home_dir, username=username) for v in obj]
    if isinstance(obj, tuple):
        return [redact_obj(v, home_dir=home_dir, username=username) for v in obj]
    return obj


def _read_os_pretty_name() -> str:
    os_release = pathlib.Path("/etc/os-release")
    if os_release.is_file():
        try:
            for line in os_release.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
        except OSError:
            pass
    return platform.platform()


def _read_log_tail(log_path: str, max_lines: int = 300) -> str:
    p = pathlib.Path(log_path)
    if not log_path or not p.is_file():
        return "(No bridge log found)\n"
    try:
        lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError as exc:
        return f"(Could not read bridge log: {exc})\n"
    tail = lines[-max_lines:]
    return ("\n".join(tail) + "\n") if tail else "(Bridge log is empty)\n"


def _build_issue_template(
    summary: dict,
    diagnostics: dict,
    last_input: dict,
    hw_health: dict | None = None,
) -> str:
    dsum = summary.get("diagnostics_summary") or {}
    checks = diagnostics.get("checks") if isinstance(diagnostics, dict) else []
    non_pass = [c for c in (checks or []) if isinstance(c, dict) and c.get("status") != "pass"]
    devices = (last_input.get("devices") if isinstance(last_input, dict) else None) or {}
    hw_lines = [f"- **{slot.title()}**: `{name}`" for slot, name in devices.items() if name]
    if not hw_lines:
        hw_lines = ["- No VKB devices currently detected"]

    fw_lines: list[str] = []
    for c in ((hw_health or {}).get("controllers") or []):
        if not isinstance(c, dict):
            continue
        fc = c.get("firmware_comparison") or {}
        cmp_txt = f" ({fc.get('status')}: {fc.get('bundle_filename')})" if fc.get("bundle_filename") else ""
        fw_lines.append(
            f"- **{c.get('product', c.get('pid_hex', '?'))}**: `{c.get('fw_version') or 'unknown'}`"
            f" · CRC-16=`{c.get('crc_ok')}` · HW Axes=`{c.get('hw_axes_count', 0)}` · HW Btns=`{c.get('hw_buttons_count', 0)}` · LEDs=`{c.get('led_events_count', 0)}`{cmp_txt}"
        )

    lines = [
        "### Environment",
        f"- **VKB FlightDeck**: `v{summary.get('app_version', '?')}` (`{summary.get('build_id', '?')}`)",
        f"- **OS**: {summary.get('os_pretty_name', 'unknown')}",
        f"- **Python**: `{summary.get('python_version', '?')}`",
        f"- **Output Mode**: `{summary.get('output_mode', 'xbox')}`",
        f"- **Bridge Running**: `{summary.get('bridge_running', False)}`",
        "",
        "### Detected Hardware",
        *hw_lines,
    ]
    if fw_lines:
        lines.extend(["", "### Controller Firmware & NVRAM Health (Read-Only)", *fw_lines])
    lines.extend([
        "",
        "### Diagnostics Summary",
        f"- PASS: **{dsum.get('pass', 0)}** | WARN: **{dsum.get('warn', 0)}** | FAIL: **{dsum.get('fail', 0)}**",
    ])
    if non_pass:
        lines.extend([
            "",
            "| Status | Check | Detail |",
            "| --- | --- | --- |",
        ])
        for c in non_pass:
            st = str(c.get("status", "?")).upper()
            lbl = str(c.get("label", "")).replace("|", "\\|")
            det = str(c.get("detail", "")).replace("|", "\\|")
            lines.append(f"| {st} | {lbl} | {det} |")
    lines.extend([
        "",
        "### Steps to Reproduce",
        "1. ",
        "2. ",
        "",
        "### Expected vs Actual Behavior",
        "- **Expected**: ",
        "- **Actual**: ",
        "",
    ])
    return "\n".join(lines)


def build_diagnostic_bundle_zip(
    *,
    app_version: str,
    build_id: str,
    diagnostics: dict,
    setup_status: dict,
    active_config: dict,
    profile_names: list[str],
    last_input: dict,
    hw_health: dict | None = None,
    bridge_log_path: str = "/tmp/vkb-ac8-hotas.log",
    home_dir: str | None = None,
    username: str | None = None,
) -> tuple[str, bytes]:
    """Build a redacted diagnostic ZIP bundle in memory and return (filename, bytes)."""
    gm = time.gmtime()
    ts_file = time.strftime("%Y%m%d-%H%M%S", gm)
    ts_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", gm)
    filename = f"vkb-flightdeck-diag-{app_version}-{ts_file}.zip"

    kw = {"home_dir": home_dir, "username": username}
    r_diag = redact_obj(diagnostics or {}, **kw)
    r_setup = redact_obj(setup_status or {}, **kw)
    r_cfg = redact_obj(active_config or {}, **kw)
    r_input = redact_obj(last_input or {}, **kw)
    r_profiles = redact_obj(list(profile_names or []), **kw)
    r_hw = redact_obj(hw_health, **kw) if isinstance(hw_health, dict) else None
    r_log = redact_sensitive_text(_read_log_tail(bridge_log_path), **kw)

    settings = (r_cfg.get("settings") if isinstance(r_cfg, dict) else None) or {}
    dsum = (r_diag.get("summary") if isinstance(r_diag, dict) else None) or {}
    summary = redact_obj(
        {
            "app_version": app_version,
            "build_id": build_id,
            "generated_at": ts_iso,
            "os_pretty_name": _read_os_pretty_name(),
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "output_mode": settings.get("output_mode", r_diag.get("output_mode", "xbox")),
            "profile_count": len(r_profiles),
            "profile_names": r_profiles,
            "diagnostics_summary": dsum,
            "bridge_running": bool(r_diag.get("bridge_running", r_input.get("bridge_running", False))),
            "steam_running": bool(r_diag.get("steam_running", False)),
        },
        **kw,
    )

    readme = (
        "VKB FlightDeck Diagnostic / Bug-Report Bundle\n"
        "=============================================\n\n"
        f"Generated: {ts_iso}\n"
        f"Version  : v{app_version} (build {build_id})\n\n"
        "Automatic redaction applied:\n"
        "- Local home directory paths and username segments replaced with ~\n"
        "- Email addresses replaced with <redacted-email>\n"
        "- GitHub tokens, Bearer/Basic auth headers, and common secret env vars scrubbed\n\n"
        "Please review the files quickly before attaching this ZIP to a GitHub Issue:\n"
        "https://github.com/oshata/vkb-flightdeck/issues\n\n"
        "Tip: paste issue_template.md directly into your issue body.\n"
    )
    issue_md = redact_sensitive_text(_build_issue_template(summary, r_diag, r_input, hw_health=r_hw), **kw)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.txt", readme)
        zf.writestr("summary.json", json.dumps(summary, indent=2) + "\n")
        zf.writestr("diagnostics.json", json.dumps(r_diag, indent=2) + "\n")
        zf.writestr("setup_status.json", json.dumps(r_setup, indent=2) + "\n")
        zf.writestr("active_config.json", json.dumps(r_cfg, indent=2) + "\n")
        zf.writestr("last_input.json", json.dumps(r_input, indent=2) + "\n")
        if r_hw is not None:
            zf.writestr("hardware_health.json", json.dumps(r_hw, indent=2) + "\n")
        zf.writestr("bridge_log_tail.txt", r_log)
        zf.writestr("issue_template.md", issue_md)
    return filename, buf.getvalue()
