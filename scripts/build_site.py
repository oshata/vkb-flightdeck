#!/usr/bin/env python3
"""Build the GitHub Pages site for the VKB Linux protocol port.

Reads README.md + docs/*.md, renders them with python-markdown, adds a
generated CLI reference (harvested live from `python3 -m port ... --help`, so
the page cannot rot away from the code) and writes a static site to `site/`.

    python3 scripts/build_site.py            # -> ./site
    python3 -m http.server --directory site  # preview

Stdlib + python-markdown only. No network, no device, no GitHub API.
"""
from __future__ import annotations

import argparse
import datetime
import html
import pathlib
import re
import subprocess
import sys

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
VERBS = [
    "scan", "sections", "mask", "partial", "read", "write", "short",
    "monitor", "backup", "restore", "diff", "analyse",
]

CSS = """
:root{
  --bg:#0d1117; --panel:#161b22; --panel2:#11151b; --line:#242c37;
  --fg:#d7dee8; --dim:#8b98a9; --acc:#4cc2ff; --acc2:#7ee787;
  --warn:#e3a008; --mono:ui-monospace,"SFMono-Regular","JetBrains Mono",Menlo,monospace;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);
  font:16px/1.65 ui-sans-serif,system-ui,"Segoe UI",Roboto,sans-serif;
  -webkit-font-smoothing:antialiased}
a{color:var(--acc);text-decoration:none}
a:hover{text-decoration:underline}
header.top{border-bottom:1px solid var(--line);background:var(--panel2);
  position:sticky;top:0;z-index:20;backdrop-filter:blur(6px)}
.wrap{max-width:1180px;margin:0 auto;padding:0 22px;display:flex;
  align-items:center;gap:18px;flex-wrap:wrap;height:58px}
.brand{font-family:var(--mono);font-weight:700;color:var(--fg);font-size:15px}
.brand b{color:var(--acc)}
nav.links{display:flex;gap:16px;flex-wrap:wrap;margin-left:auto;font-size:14px}
nav.links a{color:var(--dim)}
nav.links a.on,nav.links a:hover{color:var(--fg)}
main{max-width:1180px;margin:0 auto;padding:34px 22px 90px}
.split{display:grid;grid-template-columns:minmax(0,1fr) 250px;gap:36px}
.split>article{min-width:0}
@media(max-width:960px){.split{grid-template-columns:1fr}}
aside.toc{position:sticky;top:78px;align-self:start;max-height:calc(100vh - 100px);
  overflow:auto;font-size:13px;border-left:1px solid var(--line);padding-left:14px}
aside.toc a{color:var(--dim);display:block;padding:2px 0}
aside.toc a:hover{color:var(--fg);text-decoration:none}
aside.toc .l3{padding-left:14px;font-size:12px}
h1{font-size:34px;line-height:1.2;margin:.2em 0 .4em;letter-spacing:-.5px}
h2{font-size:23px;margin:2.1em 0 .5em;padding-top:.6em;border-top:1px solid var(--line)}
h3{font-size:18px;margin:1.7em 0 .4em}
h4{font-size:15.5px;margin:1.4em 0 .3em;color:var(--dim)}
h1,h2,h3,h4{scroll-margin-top:80px}
.seal{display:inline-block;font-family:var(--mono);font-size:11px;letter-spacing:2px;
  color:var(--acc);border:1px solid var(--acc);border-radius:99px;padding:3px 11px;margin-bottom:14px}
.sub{color:var(--dim);font-size:17px;max-width:70ch;margin:0 0 26px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px;margin:22px 0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
.card h3{margin:0 0 6px;font-size:15px}
.card p{margin:0;color:var(--dim);font-size:14px}
.kicker{font-family:var(--mono);font-size:11px;letter-spacing:1.5px;color:var(--dim);
  text-transform:uppercase;margin:0 0 8px}
pre{background:#0a0e13;border:1px solid var(--line);border-radius:9px;padding:13px 15px;
  overflow:auto;font-family:var(--mono);font-size:13.5px;line-height:1.5}
code{font-family:var(--mono);font-size:.9em}
p code,li code,td code{background:#0a0e13;border:1px solid var(--line);
  border-radius:4px;padding:1px 5px}
blockquote{margin:1.2em 0;padding:10px 16px;border-left:3px solid var(--acc);
  background:var(--panel);border-radius:0 8px 8px 0;color:var(--fg)}
blockquote p{margin:.35em 0}
table{border-collapse:collapse;width:100%;margin:1.2em 0;font-size:14px;display:block;overflow:auto}
th,td{border:1px solid var(--line);padding:7px 11px;text-align:left;vertical-align:top}
th{background:var(--panel);font-weight:600}
tr:nth-child(even) td{background:#10151b}
hr{border:0;border-top:1px solid var(--line);margin:2em 0}
.callout{border:1px solid var(--warn);background:rgba(227,160,8,.07);
  border-radius:9px;padding:14px 16px;margin:20px 0}
.callout .kicker{color:var(--warn)}
.callout.ok{border-color:var(--acc2);background:rgba(126,231,135,.06)}
.callout.ok .kicker{color:var(--acc2)}
.badge{font-family:var(--mono);font-size:12px;padding:2px 8px;border-radius:5px;
  background:var(--panel);border:1px solid var(--line);color:var(--dim)}
.badge.y{color:var(--acc2);border-color:#2b5f37}
.badge.n{color:#ff7b72;border-color:#6b3030}
.badge.p{color:var(--warn);border-color:#6a5320}
footer{border-top:1px solid var(--line);color:var(--dim);font-size:13px;
  max-width:1180px;margin:0 auto;padding:20px 22px 44px}
.hero{background:linear-gradient(180deg,rgba(76,194,255,.09),transparent);
  border:1px solid var(--line);border-radius:12px;padding:22px 24px;margin:8px 0 28px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}
ul{padding-left:1.25em}
li{margin:.25em 0}
.hdrline{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}
.mut{color:var(--dim)}
a.hlink{opacity:0;margin-left:6px;font-weight:400}
h2:hover a.hlink,h3:hover a.hlink{opacity:.5}
"""

NAV = [
    ("index.html", "Overview"),
    ("protocol.html", "Protocol"),
    ("cli.html", "CLI reference"),
    ("capture.html", "Capture kit"),
    ("develop.html", "Repo & tools"),
]


def md_toc(md_text: str) -> tuple[str, list[tuple[int, str, str]]]:
    """Return (html, toc_entries). Headings get ids; h2/h3 become TOC rows."""
    entries: list[tuple[int, str, str]] = []

    def slugify(text: str, seen: dict[str, int]) -> str:
        s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "sec"
        n = seen.get(s, 0)
        seen[s] = n + 1
        return s if n == 0 else f"{s}-{n}"

    seen: dict[str, int] = {}
    out: list[str] = []
    in_code = False
    for line in md_text.split("\n"):
        if line.startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        m = None if in_code else re.match(r"^(#{2,3})\s+(.*)$", line)
        if m:
            level = len(m.group(1))
            text = m.group(2).strip()
            plain = re.sub(r"`", "", text)
            hid = "sec-" + slugify(plain, seen)
            entries.append((level, hid, plain))
            out.append(f'### {text} {{#{hid}}}')
        else:
            out.append(line)
    return "\n".join(out), entries


def render_toc(entries: list[tuple[int, str, str]]) -> str:
    if not entries:
        return ""
    rows = []
    for level, hid, text in entries:
        if level == 3 and len(entries) > 30:
            continue  # long docs: keep the h2 spine, avoid a wall of links
        cls = "" if level == 2 else ' class="l3"'
        rows.append(f"<a{cls} href=\"#{hid}\">{html.escape(text)}</a>")
    return "<aside class='toc'>" + "".join(rows) + "</aside>"


def page(title: str, active: str, body: str, toc: str = "", desc: str = "") -> str:
    nav = "".join(
        f"<a class=\"{'on' if href == active else ''}\" href=\"{href}\">{label}</a>"
        for href, label in NAV
    )
    main = f'<div class="split"><article>{body}</article>{toc}</div>' if toc else body
    stamped = datetime.date.today().isoformat()
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc or title)}">
<style>{CSS}</style>
</head><body>
<header class="top"><div class="wrap">
  <span class="brand"><b>VKB</b>/linux</span>
  <nav class="links">{nav}</nav>
</div></header>
<main>{main}</main>
<footer>VKBDevCfg HID protocol port · offline test suite and build stamp · generated
{stamped} from the working tree by <code>scripts/build_site.py</code>.</footer>
</body></html>
"""


def md_body(path: pathlib.Path) -> tuple[str, str]:
    src = path.read_text(encoding="utf-8")
    annotated, entries = md_toc(src)
    body = markdown.markdown(
        annotated,
        extensions=["tables", "fenced_code", "attr_list", "sane_lists", "toc"],
        extension_configs={"toc": {"permalink": " ", "permalink_class": "hlink"}},
    )
    return body, render_toc(entries)


def verb_help(verb: str) -> str:
    r = subprocess.run(
        [sys.executable, "-m", "port", verb, "--help"],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    return (r.stdout or r.stderr).strip()


def global_help() -> str:
    r = subprocess.run(
        [sys.executable, "-m", "port", "--help"],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    return (r.stdout or r.stderr).strip()


def demo_cmds() -> list[tuple[str, str]]:
    """Real, offline commands with their real output (mock device)."""
    runs = [
        ("python3 -m port --mock --ng --force-keys mask --on Curves --on Buttons", []),
        ("python3 -m port sections 3F", []),
        ("python3 -m port --mock read 0x0f 0x0f 64", []),
    ]
    out = []
    for cmd, _ in runs:
        r = subprocess.run(
            cmd.split(), cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        text = (r.stdout or r.stderr).strip()
        out.append((cmd, text[:1600]))
    return out


def index_page() -> str:
    readme_body, _ = md_body(ROOT / "README.md")
    body = f"""
<div class="hero">
<div class="hdrline"><span class="seal">REVERSE-ENGINEERED PROTOCOL</span>
<span class="badge">90 offline tests</span><span class="badge">Python 3 · stdlib only</span>
<span class="badge y">honest status §6</span></div>
<h1>VKB device configuration on Linux</h1>
<p class="sub">A native-Linux port of the USB&nbsp;HID protocol spoken by
<code>VKBDevCfg-C</code> v0.93.89 — recovered instruction by instruction from the
Windows EnTech/VKB configurator, then reimplemented from scratch with no
dependencies beyond the standard library. Started because Ace Combat&nbsp;8 on
Linux wants a VKB stick that has already been configured, and the thing that
configures it is Windows-only.</p>
<p class="sub"><strong>What this is not (yet):</strong> it is not an input
translator and it does not remap axes for any game. It talks to the device's
configuration interface: block reads, block writes, backup/restore and section
masks. Curve / button / LED content is still encoded — see
<a href="protocol.html#sec-6-porting-plan-linux-and-open-questions">open questions §6</a>.</p>
</div>

<div class="cards">
  <div class="card"><p class="kicker">Motivation</p><h3>Ace Combat 8 on Linux</h3>
  <p>VKB hardware works as a plain HID joystick, but its profiles, curves and
  deadzones are authored by the Windows configurator. This port is the first
  step toward doing that authoring (and backing it up) from Linux.</p></div>
  <div class="card"><p class="kicker">Method</p><h3>Address-cited evidence</h3>
  <p>Every claim in the protocol doc carries the address it came from
  (<code>sub_4e4e30 @ 0x4e4e30</code>) and an A/B/C confidence grade. Open
  questions are listed, not hidden.</p></div>
  <div class="card"><p class="kicker">Safety</p><h3>Writes need <code>--yes</code></h3>
  <p>Every state-changing verb against a real device refuses to run without
  <code>--yes</code>, and <code>backup</code> writes a sha256/crc32 manifest
  that <code>restore</code> honours.</p></div>
  <div class="card"><p class="kicker">Offline</p><h3>No device required</h3>
  <p><code>--mock</code> runs every verb against a scripted device model;
  <code>--from-capture</code> replays a recorded session as a device double.</p></div>
</div>

<h2 id="try">Try it with no device and no dependencies</h2>
<pre><code>git clone https://github.com/oshata/vkb-linux.git &amp;&amp; cd vkb-linux
python3 -m pytest -q tests                      # 90 cases, all offline
python3 -m port --help
python3 -m port --mock --ng --force-keys mask --on Curves --on Buttons</code></pre>
<p class="mut">Only <code>scan</code> touches real hardware and therefore needs
<a href="https://pypi.org/project/hidapi/">hidapi</a>
(<code>python3 -m pip install hidapi</code>). Everything else is stdlib.</p>

<h2 id="proof">What it actually prints</h2>
<p class="mut">Captured from this tree, no device attached:</p>
"""
    for cmd, out in demo_cmds():
        body += f"<pre><code>$ {html.escape(cmd)}\n{html.escape(out)}</code></pre>"

    body += f"""
<h2 id="status">Status, honestly</h2>
<table>
<tr><th>Area</th><th>State</th><th>Grade</th></tr>
<tr><td>Transport: feature reports, both directions</td><td><span class="badge y">implemented</span></td><td>A — read from the disassembly</td></tr>
<tr><td>8-byte header, CRC-16/MODBUS + CRC-32</td><td><span class="badge y">implemented, tested</span></td><td>A</td></tr>
<tr><td>Block-read engine (<code>sub_4e4e30</code>)</td><td><span class="badge y">implemented</span></td><td>A / B on chunk ceiling</td></tr>
<tr><td>Block-write engine (<code>sub_4e5514</code>)</td><td><span class="badge y">implemented</span></td><td>A / B on ACK timing</td></tr>
<tr><td>Short register frames (§4)</td><td><span class="badge y">implemented</span></td><td>A frame, C on command bytes</td></tr>
<tr><td>Section-list mask (8-bit classic / 16-bit next-gen)</td><td><span class="badge y">implemented</span></td><td>A widths, B on bit labels</td></tr>
<tr><td>Report IDs on a real stick</td><td><span class="badge p">needs one capture</span></td><td>C — §6 item 1</td></tr>
<tr><td>Curve / button / LED / profile content</td><td><span class="badge n">not decoded</span></td><td>C — no UI offered for it</td></tr>
<tr><td>Anything Ace Combat 8-specific</td><td><span class="badge n">not started</span></td><td>out of scope for this repo</td></tr>
</table>

<div class="callout"><p class="kicker">Before you wire it to hardware</p>
<p>The protocol was recovered from a Windows binary and has never been confirmed
against a live device. Six questions remain open (spec §6) and they are gated on
two artifacts: the <code>zconfig*.ini</code> files from a Windows install, and one
logged session with a real device. Read
<a href="capture.html">the capture checklist</a> first; it is designed so that one
afternoon with <code>hidrd</code>/<code>usbmon</code> settles most of it.</p></div>

<h2 id="layout">Repository layout</h2>
{readme_body}
"""
    return page(
        "VKB device protocol on Linux — overview", "index.html", body,
        desc="Linux port of the VKBDevCfg USB HID configuration protocol: "
             "RE evidence, CLI reference, capture kit, honest status.",
    )


def cli_page() -> str:
    gh = html.escape(global_help())
    rows = []
    for v in VERBS:
        h = verb_help(v)
        first = next((l for l in h.splitlines() if l.strip() and not l.startswith("usage")), "")
        rows.append((v, first.strip()))
    body = f"""
<span class="seal">CLI REFERENCE</span>
<h1><code>python3 -m port</code></h1>
<p class="sub">The front end is a stdlib CLI whose surface is deliberately the
transfer path — the link, the two block engines, the short-frame path and the
section masks. Settings that mirror a Windows INI key take the key's own name, so
a captured <code>zconfig*.ini</code> maps onto a flag one-for-one. Generated from
the live <code>--help</code> output of this tree.</p>
<div class="callout ok"><p class="kicker">Order matters</p>
<p>Device settings are <em>global</em> and go <strong>before</strong> the verb:
<code>python3 -m port --ng --vid 0x007e read 0x0f 0x0f 64</code>.</p></div>

<h2 id="verbs">The twelve verbs</h2>
<table><tr><th>verb</th><th>what it does</th></tr>
{''.join(f'<tr><td><code>{v}</code></td><td>{html.escape(d)}</td></tr>' for v, d in rows)}
</table>

<h2 id="global">Global options</h2>
<pre><code>{gh}</code></pre>

<h2 id="per-verb">Per-verb usage</h2>
"""
    for v in VERBS:
        body += f"<h3 id='verb-{v}'><code>{v}</code></h3><pre><code>{html.escape(verb_help(v))}</code></pre>"
    body += """
<h2 id="hw">Against real hardware</h2>
<p><code>write</code>, <code>restore</code>, <code>partial</code>,
<code>mask --send</code>, <code>short</code> and <code>monitor --cmd</code> refuse
to run without <code>--yes</code> (exit 2, before <code>hidapi</code> is touched).
<code>backup</code> snapshots a region with a sha256/crc32 manifest and
<code>restore</code> reads the address back out of it. There is deliberately no
automatic read-back verify after a write: the read engine repeats the caller's
address while the device advances its own pointer, so a second read is not
guaranteed to re-read the same bytes until §6 item 4 is settled — <code>diff</code>
does that comparison on purpose, once it is meaningful.</p>
<p>On Linux you will normally need read/write permission on the HID node: either a
udev rule or a run as the plugdev group. Example rule (write only after you have
tested with <code>--mock</code>):</p>
<pre><code># /etc/udev/rules.d/99-vkb.rules
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="007e", MODE="0666"</code></pre>
<p class="mut">The vendor/product pair above is the one observed in the
configurator's own INI defaults (§10) — confirm it for your device with
<code>python3 -m port scan</code> before relying on it.</p>
"""
    toc = render_toc([
        (2, "verbs", "The twelve verbs"), (2, "global", "Global options"),
        (2, "per-verb", "Per-verb usage"), (2, "hw", "Against real hardware"),
    ])
    return page("VKB port — CLI reference", "cli.html", body, toc)


def develop_page() -> str:
    tools = sorted(p.name for p in (ROOT / "tools").glob("*.py"))
    tests = sorted(p.name for p in (ROOT / "tests").glob("*.py"))
    port = sorted(p.name for p in (ROOT / "port").glob("*.py"))
    counts = []
    for t in tests:
        n = 0
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "--collect-only",
                 str(ROOT / "tests" / t)],
                cwd=ROOT, capture_output=True, text=True, timeout=120,
            )
            m = re.search(r"(\d+) tests? collected", r.stdout + r.stderr)
            if m:
                n = int(m.group(1))
        except Exception:
            pass
        if not n:  # pytest unavailable: count the test functions directly
            n = len(re.findall(r"^\s*def test_\w+\(",
                               (ROOT / "tests" / t).read_text(encoding="utf-8"),
                               re.M))
        counts.append((t, n))
    covers = {
        "test_port.py": "header/frame pack+parse, CRC-16/MODBUS + CRC-32, both "
                        "block engines, short frames, config plumbing",
        "test_cli.py": "every verb end-to-end against <code>--mock</code>, the "
                       "<code>--yes</code> gate, exit codes, capture tap",
        "test_capture.py": "capture file format, frame classifier, the §6-by-item "
                           "analyser, replay as a device double",
    }
    body = f"""
<span class="seal">REPO &amp; TOOLING</span>
<h1>How the evidence was produced</h1>
<p class="sub">The repo is two things at once: the evidence recovered from
<code>VKBDevCfg-C.exe</code> v0.93.89, and the port that evidence justifies. This
page is the map of the workspace, the RE scripts, and how to run the suite.</p>

<h2 id="suite">Test suite</h2>
<pre><code>python3 -m pytest -q tests</code></pre>
<table><tr><th>file</th><th>cases</th><th>covers</th></tr>
{''.join(f"<tr><td><code>{t}</code></td><td>{n}</td><td>{covers.get(t, '')}</td></tr>" for t, n in counts)}
</table>
<p class="mut">All offline: no device, no network, no Windows. Total: {sum(n for _, n in counts)} cases.</p>

<h2 id="port">The port (<code>port/</code>)</h2>
<table><tr><th>module</th><th>role</th></tr>
{''.join(f"<tr><td><code>port/{p}</code></td><td>{r}</td></tr>" for p, r in [
    ("config.py", "every device-dependent number; nothing hardcoded, each field mapped to its INI key (§10.1)"),
    ("frame.py", "8-byte HDR pack/parse + the 0x5A reply marker"),
    ("crc.py", "CRC-16/MODBUS and CRC-32, the validated reference implementation"),
    ("hid_link.py", "hidapi transport — feature reports only, per §9"),
    ("block_io.py", "engine A read, engine B write, the section-mask pre-pass"),
    ("short_cmd.py", "the headerless 5-byte short frame (§4)"),
    ("mock.py", "scripted device model reproducing only what the spec proves"),
    ("capture.py", "capture format, tap, frame classifier, §6-by-item analyser"),
    ("replay.py", "a recorded session used as a device double"),
    ("cli.py", "the twelve-verb front end"),
])}
</table>

<h2 id="tools">RE tooling (<code>tools/</code>)</h2>
<p>Small single-purpose scripts; they are how every address in the protocol doc
was pulled out of the binary.</p>
<pre><code>{html.escape(' '.join(tools))}</code></pre>
<p class="mut">Typical chain: <code>pe_sections.py</code> →
<code>pe_symbols.py</code> / <code>method_table.py</code> (RTTI + VMT slots) →
<code>call_sites.py</code> / <code>xref.py</code> (who calls the HID API slots) →
<code>annotate_asm.py</code> + Ghidra decompilation → <code>crc16.py</code> to
validate the checksum hypothesis. The full narrative is §7 of the
<a href="protocol.html">protocol document</a>.</p>

<h2 id="big">Large artifacts</h2>
<p>The full <code>objdump</code> of <code>.text</code> (<code>disasm/text.asm</code>,
~166&nbsp;MB) is deliberately <strong>not</strong> in the repository — it is over
GitHub's 100&nbsp;MB per-file limit and is reproducible:</p>
<pre><code>objdump -d --start-address=0x401000 --stop-address=0xdb1000 \\
        VKBDevCfg-C_v0.93.89/VKBDevCfg-C.exe &gt; disasm/text.asm</code></pre>
<p>The sample binary itself, the Ghidra decompilation and the extracted VCL form
resources are in the tree under <code>VKBDevCfg-C_v0.93.89/</code>,
<code>decompiled/</code> and <code>resources/</code>. They are VKB/EnTech's
copyrighted work, analysed here for interoperability; the sample is pinned by
CRC32 <code>CE2CE2E8</code> and SHA-256
<code>4575BE3DD2946447A6A0190320265FE77A4CF513A20B78B83848D255ECF8F5E6</code> so
every address in the docs refers to the same bytes.</p>

<h2 id="legal">Licence and takedown</h2>
<p>The port (<code>port/</code>, <code>tests/</code>, <code>scripts/</code>) is
original code written from the protocol description. The disassembly,
decompilation and extracted resources are derived from VKB/EnTech software and are
published here strictly as interop research evidence. If VKB would like the binary
or its derivatives removed, say so and they go — the protocol write-up and the port
stand on their own.</p>
"""
    toc = render_toc([(2, s, t) for s, t in [
        ("suite", "Test suite"), ("port", "The port"), ("tools", "RE tooling"),
        ("big", "Large artifacts"), ("legal", "Licence and takedown")]])
    return page("VKB port — repo and tooling", "develop.html", body, toc)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--out", default=str(OUT))
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    pages: dict[str, str] = {"index.html": index_page(), "cli.html": cli_page(),
                             "develop.html": develop_page()}
    for name, src, title in [
        ("protocol.html", ROOT / "docs" / "protocol_spec.md", "VKB device protocol specification"),
        ("capture.html", ROOT / "docs" / "capture_checklist.md", "Capture checklist"),
    ]:
        body, toc = md_body(src)
        pages[name] = page(title, name, body, toc)

    for name, html_text in pages.items():
        (out / name).write_text(html_text, encoding="utf-8")
        print(f"wrote {out / name} ({len(html_text):,} bytes)")
    (out / ".nojekyll").write_text("")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
