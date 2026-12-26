# Contributing to VKB FlightDeck

Thanks for helping improve **VKB FlightDeck**!

## Development Setup

- Linux (Bazzite / SteamOS / Fedora / Ubuntu) with Python 3.10+, Node.js 20+ (for `node --check`), and `python3-evdev` (plus `pillow` for diagram/image checks).
- Run directly from source:
  ```bash
  python3 vkb-ac8-configurator.py
  ```

## Project Architecture

| Path | Responsibility |
| --- | --- |
| `vkb-ac8-configurator.py` | Local HTTP server, API endpoints, profile storage, setup/diagnostics |
| `ui/configurator.html`, `ui/configurator.css` | HTML shell & dark-mode theme styles |
| `ui/js/01-catalog.js` .. `06-telemetry-init.js` | Ordered frontend modules (catalog, diagrams, tuning, STECS/Gladiator dialogs, tools/modals, telemetry & init) |
| `vkb-ac8-hotas.py` | `evdev` → `uinput` (Xbox / KB / Mouse) & `/dev/uhid` (T.Flight Hotas 4) daemon |
| `vkb-tray.py` | KDE Plasma / AppIndicator3 system tray companion |
| `port/` | Stdlib-only NJoy32 HID protocol port, sim exporters, sim telemetry, LED packets, share codes, and `/hud` |

## Testing & Verification

Before opening a pull request, run:

```bash
# Python syntax check
python3 -m py_compile vkb-tray.py port/*.py vkb-ac8-hotas.py vkb-ac8-configurator.py

# JavaScript syntax check across modular frontend
for f in ui/js/*.js; do node --check "$f"; done

# Full offline unit & integration suite (includes --smoke-ui)
python3 -m unittest discover -s tests -q
```

## Hardware Template & Safety Guidelines

1. **Label untested hardware `[Unconfirmed]`:** Only hardware verified physically on real devices should omit `[Unconfirmed]` (currently Gladiator EVO SCG Right and STECS Mini / Mini Plus).
2. **Protect hardware writes behind `[Experimental]`:** Any HID command that mutates device RAM/NVRAM/flash must stay labeled `[Experimental]` and require explicit confirmation (`--yes` on CLI or `confirm_write=True` in the web UI) until validated against a real Windows `USBPcap` write trace in `docs/capture_checklist.md`.
3. **Zero surprises in `dist/`:** Keep `dist/`, `*.AppImage`, `captures/`, and `backups/` out of git commits.
