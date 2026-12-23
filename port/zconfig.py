"""Helpers for VKBDevCfg zconfig*.ini §6 inspection and Linux udev rules."""
from __future__ import annotations

import configparser
import re

from .config import parse_block_mask


# Verified from decompiled/sub_415600.c:2115-2122 for [Device] Type=6 (VKB NJoy32)
NJOY32_TYPE6_COMMANDS: dict[str, int] = {
    "cmd_READ_PARAM": 0x02,       # DAT_00f0f74d (ReadParam 0xC00/0x400)
    "cmd_READ_PARAM_ALT": 0x03,   # DAT_00f0f74e
    "cmd_WRITE_PARAM": 0x04,      # DAT_00f0f74f
    "cmd_WRITE_PARAM_ALT": 0x05,  # DAT_00f0f750
    "cmd_READ_400": 0x06,         # DAT_00f0f754
    "cmd_WRITE_400": 0x07,        # DAT_00f0f755
    "cmd_READ_CPUID": 0x0B,       # DAT_00f0f752 (0x78 B @ addr 0)
}


def _parse_int_maybe(val: str) -> int | None:
    s = (val or "").strip()
    if not s:
        return None
    if re.fullmatch(r"0[xX][0-9a-fA-F]+", s):
        return int(s, 16)
    if re.fullmatch(r"\$[0-9a-fA-F]+", s):
        return int(s[1:], 16)
    if re.fullmatch(r"-?\d+", s):
        return int(s, 10)
    return None


def parse_zconfig_ini(text: str) -> dict:
    """Parse VKBDevCfg INI text (zconfig.ini / zconfig_GNX_profiles.ini) for §6 fields."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty zconfig INI text")

    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str  # preserve original casing
    cp.read_string(text)

    sections: list[str] = list(cp.sections())
    report_ids: dict[str, int] = {}
    feature_lens: dict[str, int] = {}
    partial_write: dict[str, str] = {}
    partial_masks: dict[str, str] = {}
    commands: dict[str, int] = {}
    device: dict = {}
    misc_delays: dict[str, int] = {}
    findings: list[str] = []

    for sec in sections:
        sec_l = sec.lower()
        for key, raw_val in cp.items(sec):
            lk = key.lower()
            val = (raw_val or "").strip()
            iv = _parse_int_maybe(val)
            if sec_l == "device":
                if lk == "type" and iv is not None:
                    device["type"] = iv
                elif lk == "currentprofilen" and iv is not None:
                    device["current_profile"] = iv
                elif lk in ("vid", "pid") and re.fullmatch(r"(?:0[xX])?[0-9a-fA-F]{1,4}", val):
                    device[lk] = int(val, 16)
                elif lk == "version" and val:
                    device["version"] = val
            elif sec_l == "misc":
                if lk == "read_delay1" and iv is not None:
                    misc_delays["read_delay1_ms"] = iv
                elif lk == "read_delay2" and iv is not None:
                    misc_delays["inter_chunk_delay_ms"] = iv
            if ("reportid" in lk or lk in ("rid", "report_id")) and iv is not None:
                report_ids[f"{sec}.{key}"] = iv
            elif ("featurelen" in lk or "reportlen" in lk or lk in ("flen", "feature_len")) and iv is not None:
                feature_lens[f"{sec}.{key}"] = iv
            elif "mask" in lk and re.fullmatch(r"[0-9a-fA-F]{2,8}", val):
                partial_masks[f"{sec}.{key}"] = val.upper()
            elif lk.startswith("partialwrite") or lk == "partial_write":
                partial_write[f"{sec}.{key}"] = val
            elif lk.startswith("cmd_") and iv is not None:
                commands[key] = iv

    suggested_cfg: dict = {}
    if report_ids:
        suggested_cfg["report_id"] = next(iter(report_ids.values()))
        findings.append(f"Found ReportID candidates: {report_ids}")
    if feature_lens:
        suggested_cfg["feature_len"] = next(iter(feature_lens.values()))
        findings.append(f"Found FeatureLen candidates: {feature_lens}")
    if misc_delays:
        suggested_cfg.update(misc_delays)
        findings.append(f"Found [Misc] timing settings: {misc_delays}")
    if device.get("type") == 6:
        for k, v in NJOY32_TYPE6_COMMANDS.items():
            commands.setdefault(k, v)
        findings.append(
            "Device Type=6 (VKB NJoy32): resolved sub_415600.c command table "
            "(cmd_READ_CPUID=0x0b, cmd_READ_PARAM=0x02, cmd_READ_PARAM_ALT=0x03, "
            "cmd_WRITE_PARAM=0x04, cmd_WRITE_PARAM_ALT=0x05, cmd_READ_400=0x06, cmd_WRITE_400=0x07)."
        )
    if partial_masks:
        first_mask = next(iter(partial_masks.values()))
        try:
            suggested_cfg["partial_mask"] = f"0x{parse_block_mask(first_mask):x}"
        except Exception:
            pass
        findings.append(f"Found hex mask literals: {partial_masks}")
    if partial_write:
        findings.append(f"Found PartialWrite flags: {partial_write}")
    if commands:
        findings.append(f"Found {len(commands)} cmd_* command entries")
    if not findings:
        findings.append(
            f"Parsed {len(sections)} INI section(s); no explicit ReportID, FeatureLen, PartialWrite, or cmd_* keys detected."
        )

    return {
        "sections": sections,
        "report_ids": report_ids,
        "feature_lens": feature_lens,
        "partial_write": partial_write,
        "partial_masks": partial_masks,
        "commands": commands,
        "device": device,
        "suggested_cfg": suggested_cfg,
        "findings": findings,
    }


def udev_rules_text() -> str:
    """Return Linux udev rules allowing non-root /dev/hidraw access to VKB devices."""
    return (
        "# VKB FlightDeck — non-root hidraw access for VKB-Sim controllers (protocol spec §B)\n"
        'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="231d", MODE="0660", TAG+="uaccess"\n'
        'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="007e", MODE="0660", TAG+="uaccess"\n'
    )
