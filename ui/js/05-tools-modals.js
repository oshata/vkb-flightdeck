// ---------------------------------------------------------------------------
// Live Virtual Controller Tester & System Diagnostics
// ---------------------------------------------------------------------------
function initTesterDOM() {
  const hat = document.getElementById("tester-hat");
  if (!hat.childElementCount) {
    const cells = [
      ["", ""], ["N", "0,-1"], ["", ""],
      ["W", "-1,0"], ["•", "0,0"], ["E", "1,0"],
      ["", ""], ["S", "0,1"], ["", ""],
    ];
    for (const [lbl, key] of cells) {
      const d = document.createElement("div");
      d.textContent = lbl;
      d.style.cssText = "height:32px;display:grid;place-items:center;border-radius:6px;font:700 11px var(--mono);border:1px solid " +
        (key ? "var(--border);background:var(--card);color:var(--muted);" : "transparent;");
      if (key) d.dataset.hat = key;
      hat.appendChild(d);
    }
  }
  const btns = document.getElementById("tester-buttons");
  if (!btns.childElementCount) {
    for (let i = 1; i <= 32; i++) {
      const b = document.createElement("div");
      b.dataset.btn = String(i);
      b.textContent = `B${i}`;
      b.style.cssText = "padding:6px 0;text-align:center;border-radius:6px;font:600 11px var(--mono);border:1px solid var(--border);background:var(--card);color:var(--muted);";
      btns.appendChild(b);
    }
  }
}

const testerShakeoutState = {
  stick: false,
  throttle: false,
  dial: false,
  detent: false,
  a1: false,
  _lastA1: null,
  _lastDial: null,
  _prevDone: 0,
};

function playShakeoutChime(doneCount) {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    const ctx = new Ctx();
    const playTone = (freq, startOffset, dur) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = doneCount >= 5 ? "triangle" : "sine";
      osc.frequency.setValueAtTime(freq, ctx.currentTime + startOffset);
      gain.gain.setValueAtTime(0.08, ctx.currentTime + startOffset);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + startOffset + dur);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + startOffset);
      osc.stop(ctx.currentTime + startOffset + dur);
    };
    if (doneCount >= 5) {
      playTone(660, 0, 0.11);
      playTone(880, 0.10, 0.18);
    } else {
      playTone(520 + doneCount * 85, 0, 0.08);
    }
    setTimeout(() => { try { ctx.close(); } catch {} }, 450);
  } catch {}
}

function renderTesterShakeout() {
  const items = [
    ["shk-stick", "Stick X/Y", testerShakeoutState.stick],
    ["shk-throttle", "Throttle", testerShakeoutState.throttle],
    ["shk-dial", "Mode Dial", testerShakeoutState.dial],
    ["shk-detent", "Detent", testerShakeoutState.detent],
    ["shk-a1", "A1 Toggle", testerShakeoutState.a1],
  ];
  let done = 0;
  for (const [id, label, ok] of items) {
    const el = document.getElementById(id);
    if (!el) continue;
    if (ok) done += 1;
    el.textContent = label;
    el.style.borderColor = ok ? "#3fb97a" : "var(--border)";
    el.style.background = ok ? "rgba(63,185,122,0.16)" : "var(--card)";
    el.style.color = ok ? "#3fb97a" : "var(--muted)";
  }
  const prog = document.getElementById("tester-shakeout-progress");
  if (prog) {
    prog.textContent = `${done}/5 verified`;
    prog.style.color = done === 5 ? "#3fb97a" : "var(--muted)";
  }
  const card = document.getElementById("tester-shakeout-card");
  if (card) {
    card.style.borderColor = done === 5 ? "#3fb97a" : "var(--border)";
  }
  if (done > testerShakeoutState._prevDone && document.getElementById("tester-shakeout-feedback")?.checked !== false) {
    playShakeoutChime(done);
    if (done === 5 && !document.getElementById("sim-enable")?.checked) {
      fetch("/api/leds/live", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "set", rgb: [0, 7, 0], mode: "fast_blink" }),
      }).then(() => {
        setTimeout(() => {
          fetch("/api/leds/live", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action: "restore" }),
          }).catch(() => {});
        }, 1200);
      }).catch(() => {});
    }
  }
  testerShakeoutState._prevDone = done;
}

function updateTesterShakeout(data) {
  if (!data) return;
  const x = data.xbox || {};
  if (Math.abs(Number(x.lx || 0)) > 6500 || Math.abs(Number(x.ly || 0)) > 6500) {
    testerShakeoutState.stick = true;
  }
  if (Number(data.throttle_norm || 0) > 0.15) {
    testerShakeoutState.throttle = true;
  }
  const dialPos = data.active_mode_dial ?? data.mode_dial_pos ?? data.mode_dial ?? null;
  if (dialPos !== null && dialPos !== undefined && dialPos !== "") {
    if (testerShakeoutState._lastDial !== null && testerShakeoutState._lastDial !== dialPos) {
      testerShakeoutState.dial = true;
    }
    testerShakeoutState._lastDial = dialPos;
  }
  if ((Array.isArray(data.active_detents) && data.active_detents.length > 0) || data.reactive_state === "afterburner") {
    testerShakeoutState.detent = true;
  }
  const a1Mode = data.a1_mode || (data.a1_hat_mode ? "hat" : "analog");
  if (testerShakeoutState._lastA1 !== null && testerShakeoutState._lastA1 !== a1Mode) {
    testerShakeoutState.a1 = true;
  }
  testerShakeoutState._lastA1 = a1Mode;
  renderTesterShakeout();
}

function updateTesterUI(data) {
  initTesterDOM();
  updateTesterShakeout(data);
  const mode = data.output_mode || currentOutputMode();
  const x = data.xbox || {};
  document.getElementById("tester-mode-summary").textContent =
    `Output mode: ${mode.toUpperCase()} | Bridge: ${data.bridge_running ? "Running" : "Stopped"}${data.paused ? " (PAUSED)" : ""}${data.grabbed ? " | Grab ON" : ""}`;
  document.getElementById("tester-a1-mode").textContent =
    data.a1_mode || (data.a1_hat_mode ? "hat" : "analog");
  const tr = data.trim || {};
  const tfmt = v => `${Math.round(Number(v || 0) * 100) >= 0 ? "+" : ""}${Math.round(Number(v || 0) * 100)}%`;
  document.getElementById("tester-trim-readout").textContent = `P:${tfmt(tr.pitch)} R:${tfmt(tr.roll)} Y:${tfmt(tr.yaw)}`;

  const axesHost = document.getElementById("tester-axes");
  axesHost.textContent = "";
  const pctSigned = v => Math.max(0, Math.min(100, ((Number(v || 0) + 32767) / 65534) * 100));
  const pctTrig = v => Math.max(0, Math.min(100, (Number(v || 0) / 255) * 100));
  const axisDefs = [
    ["LX / Roll", pctSigned(x.lx), `${Math.round((Number(x.lx || 0) / 32767) * 100)}%`],
    ["LY / Pitch", pctSigned(x.ly), `${Math.round((Number(x.ly || 0) / 32767) * 100)}%`],
    ["RX / Yaw·CamX", pctSigned(x.rx), `${Math.round((Number(x.rx || 0) / 32767) * 100)}%`],
    ["RY / CamY", pctSigned(x.ry), `${Math.round((Number(x.ry || 0) / 32767) * 100)}%`],
    ["LT / Thr·R", pctTrig(x.lt), `${Math.round((Number(x.lt || 0) / 255) * 100)}%`],
    ["RT / Thr·Z", pctTrig(x.rt), `${Math.round((Number(x.rt || 0) / 255) * 100)}%`],
    ["Throttle Norm", Math.max(0, Math.min(100, Number(data.throttle_norm || 0) * 100)), `${Math.round(Number(data.throttle_norm || 0) * 100)}%`],
    ["Aux / Rudder", pctSigned(x.aux || 0), `${Math.round((Number(x.aux || 0) / 32767) * 100)}%`],
  ];
  for (const [label, pct, txt] of axisDefs) {
    const row = document.createElement("div");
    row.style.cssText = "display:grid;grid-template-columns:108px 1fr 44px;align-items:center;gap:8px;font:11.5px var(--mono);";
    const l = document.createElement("span");
    l.style.color = "var(--muted)";
    l.textContent = label;
    const track = document.createElement("div");
    track.style.cssText = "height:8px;background:#0d1117;border:1px solid var(--border);border-radius:999px;overflow:hidden;";
    const fill = document.createElement("div");
    fill.style.cssText = `height:100%;width:${pct.toFixed(1)}%;background:var(--accent);`;
    track.appendChild(fill);
    const v = document.createElement("span");
    v.style.cssText = "text-align:right;color:var(--text);";
    v.textContent = txt;
    row.append(l, track, v);
    axesHost.appendChild(row);
  }

  const dp = Array.isArray(x.dpad) ? x.dpad : [0, 0];
  const dpKey = `${Math.sign(dp[0] || 0)},${Math.sign(dp[1] || 0)}`;
  document.querySelectorAll("#tester-hat [data-hat]").forEach(el => {
    const active = el.dataset.hat === dpKey && dpKey !== "0,0";
    el.style.background = active ? "var(--accent)" : "var(--card)";
    el.style.color = active ? "#08121c" : "var(--muted)";
    el.style.borderColor = active ? "var(--accent)" : "var(--border)";
  });

  const activeSet = new Set((x.buttons || []).map(String));
  const xboxMap = { A: "1", B: "2", X: "3", Y: "4", LB: "5", RB: "6", BACK: "7", START: "8", L3: "9", R3: "10", FLARES: "11", HIGH_G: "12" };
  const activeNums = new Set();
  for (const b of activeSet) {
    if (xboxMap[b]) activeNums.add(xboxMap[b]);
    const m = b.match(/(\d+)$/);
    if (m) activeNums.add(m[1]);
  }
  document.querySelectorAll("#tester-buttons [data-btn]").forEach(el => {
    const on = activeNums.has(el.dataset.btn);
    el.style.background = on ? "var(--accent)" : "var(--card)";
    el.style.color = on ? "#08121c" : "var(--muted)";
    el.style.borderColor = on ? "var(--accent)" : "var(--border)";
  });
}

async function refreshDiagnostics() {
  const host = document.getElementById("tester-diag-list");
  host.textContent = "Checking system readiness…";
  try {
    const res = await fetch("/api/diagnostics");
    const data = await res.json();
    host.textContent = "";
    for (const chk of data.checks || []) {
      const row = document.createElement("div");
      const col = chk.status === "pass" ? "#3fb97a" : (chk.status === "warn" ? "#e3b341" : "#f85149");
      row.style.cssText = "display:grid;grid-template-columns:54px 1fr;gap:8px;align-items:start;padding:6px 8px;border:1px solid var(--border);border-radius:6px;background:var(--card);";
      const badge = document.createElement("span");
      badge.textContent = chk.status.toUpperCase();
      badge.style.cssText = `font:700 10.5px var(--mono);color:${col};padding-top:1px;`;
      const body = document.createElement("div");
      const title = document.createElement("div");
      title.style.cssText = "font-weight:600;color:var(--text);";
      title.textContent = chk.label;
      const det = document.createElement("div");
      det.style.cssText = "font-size:11.5px;color:var(--muted);";
      det.textContent = chk.detail;
      body.append(title, det);
      row.append(badge, body);
      host.appendChild(row);
    }
  } catch (e) {
    host.textContent = "Diagnostics failed: " + e.message;
  }
}

function openTesterModal() {
  closeToolsPopover();
  initTesterDOM();
  document.getElementById("tester-dialog").showModal();
  refreshDiagnostics();
}

document.getElementById("btn-tester").addEventListener("click", openTesterModal);
document.getElementById("btn-bar-tester").addEventListener("click", openTesterModal);
document.getElementById("btn-tester-refresh-diag").addEventListener("click", refreshDiagnostics);
document.getElementById("btn-tester-shakeout-reset")?.addEventListener("click", () => {
  testerShakeoutState.stick = false;
  testerShakeoutState.throttle = false;
  testerShakeoutState.dial = false;
  testerShakeoutState.detent = false;
  testerShakeoutState.a1 = false;
  testerShakeoutState._lastA1 = null;
  testerShakeoutState._lastDial = null;
  testerShakeoutState._prevDone = 0;
  renderTesterShakeout();
});
async function downloadDiagnosticBundle() {
  try {
    const res = await fetch("/api/diagnostics/bundle");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const cd = res.headers.get("Content-Disposition") || "";
    const m = cd.match(/filename="([^"]+)"/);
    const fname = m ? m[1] : "vkb-flightdeck-diagnostics.zip";
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = fname;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    showToast("Downloaded redacted diagnostic ZIP bundle!");
  } catch (e) {
    showToast("Diagnostic bundle failed: " + e.message, true);
  }
}

document.getElementById("btn-tester-diag-bundle").addEventListener("click", downloadDiagnosticBundle);
document.getElementById("btn-setup-diag-bundle").addEventListener("click", downloadDiagnosticBundle);
document.getElementById("btn-tester-open-hud").addEventListener("click", () => {
  window.open("/hud", "_blank");
});

// ---------------------------------------------------------------------------
// 1-Click Apply Suggested Deadzone
// ---------------------------------------------------------------------------
function applySuggestedDeadzone() {
  const rec = Number(window.lastRecommendedDz || 0.02);
  const dz = Math.max(0, Math.min(0.20, Math.round(rec * 100) / 100));
  cfg.settings ||= {};
  cfg.settings.deadzone = dz;
  setDirty(true);
  renderSettings();
  showToast(`Applied suggested deadzone: ${Math.round(dz * 100)}%`);
}
const _applyDzBtn = document.getElementById("btn-apply-rec-dz");
if (_applyDzBtn) _applyDzBtn.addEventListener("click", applySuggestedDeadzone);
const _testerApplyDzBtn = document.getElementById("btn-tester-apply-dz");
if (_testerApplyDzBtn) _testerApplyDzBtn.addEventListener("click", applySuggestedDeadzone);

// ---------------------------------------------------------------------------
// Shared Inline Diff Renderer
// ---------------------------------------------------------------------------
function renderInlineDiff(host, diffObj, emptyMsg = "No differences from current saved config.") {
  if (!host) return;
  host.textContent = "";
  const changes = (diffObj && Array.isArray(diffObj.changes)) ? diffObj.changes : [];
  if (!changes.length) {
    const ok = document.createElement("div");
    ok.style.cssText = "font:11.5px var(--mono);color:#3fb97a;padding:4px 0;";
    ok.textContent = emptyMsg;
    host.appendChild(ok);
    return;
  }
  const hdr = document.createElement("div");
  hdr.style.cssText = "font:700 11px var(--mono);color:var(--accent);margin-bottom:2px;";
  hdr.textContent = `${changes.length} change(s) vs saved config:`;
  host.appendChild(hdr);
  const maxShow = 24;
  for (const ch of changes.slice(0, maxShow)) {
    const r = document.createElement("div");
    r.style.cssText = "display:grid;grid-template-columns:155px 1fr 1fr;gap:6px;padding:4px 7px;border:1px solid var(--border);border-radius:5px;background:#0d1117;font:10.5px/1.3 var(--mono);";
    const k = document.createElement("span");
    k.style.cssText = "color:var(--accent);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
    k.textContent = `${ch.section}.${ch.key}`;
    const fmt = v => (v === undefined || v === null) ? "—" : (typeof v === "object" ? JSON.stringify(v) : String(v));
    const b = document.createElement("span");
    b.style.cssText = "color:#f85149;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
    b.textContent = fmt(ch.before);
    const a = document.createElement("span");
    a.style.cssText = "color:#3fb97a;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
    a.textContent = fmt(ch.after);
    r.append(k, b, a);
    host.appendChild(r);
  }
  if (changes.length > maxShow) {
    const more = document.createElement("div");
    more.style.cssText = "font:11px var(--mono);color:var(--muted);padding:2px 0;";
    more.textContent = `…and ${changes.length - maxShow} more difference(s).`;
    host.appendChild(more);
  }
}

// ---------------------------------------------------------------------------
// Interactive Offline Input Simulator (in Tester)
// ---------------------------------------------------------------------------
const simPressed = new Map();
const simAnnunciators = new Set();
let simShiftSticky = false;
let simHatX = 0;
let simHatY = 0;
let simRampValues = { "1": 0.5, "2": 0.5 };
let simOverrideCfg = null;
let simOverrideLabel = "";

function _simStateObj(rampDt = 0.0) {
  const aircraft = (document.getElementById("sim-aircraft")?.value || "").trim();
  const simTel = { sim: "sim", aircraft };
  for (const k of simAnnunciators) simTel[k] = true;
  return {
    stick_x: Number(document.getElementById("sim-stick-x").value || 0),
    stick_y: Number(document.getElementById("sim-stick-y").value || 0),
    twist: Number(document.getElementById("sim-twist").value || 0),
    aux_rudder: Number(document.getElementById("sim-aux").value || 0),
    throttle: Number(document.getElementById("sim-throttle").value || 0),
    hat_x: simHatX,
    hat_y: simHatY,
    shift_held: simShiftSticky,
    pressed: [...simPressed.values()],
    ramp_values: simRampValues,
    ramp_step_dt: rampDt,
    sim_telemetry: simTel,
  };
}

function _updateSimLabels() {
  document.getElementById("sim-lbl-x").textContent = Math.round(Number(document.getElementById("sim-stick-x").value) * 100) + "%";
  document.getElementById("sim-lbl-y").textContent = Math.round(Number(document.getElementById("sim-stick-y").value) * 100) + "%";
  document.getElementById("sim-lbl-tw").textContent = Math.round(Number(document.getElementById("sim-twist").value) * 100) + "%";
  document.getElementById("sim-lbl-thr").textContent = Math.round(Number(document.getElementById("sim-throttle").value) * 100) + "%";
  const auxLbl = document.getElementById("sim-lbl-aux");
  if (auxLbl) auxLbl.textContent = Math.round(Number(document.getElementById("sim-aux").value) * 100) + "%";
}

async function sendSimInput(rampDt = 0.0) {
  _updateSimLabels();
  const enabled = document.getElementById("sim-enable").checked;
  const line = document.getElementById("sim-state-line");
  if (!enabled) {
    line.textContent = "Enable above to live-drive Tester, Curve Dot, and /hud while unplugged.";
    return;
  }
  try {
    const res = await fetch("/api/sim-input", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ state: _simStateObj(rampDt), config: simOverrideCfg || cfg, active: true }),
    });
    const d = await res.json();
    if (!res.ok) return;
    if (d.ramp_values) simRampValues = d.ramp_values;
    updateTesterUI(d);
    updateCurveLiveDot(d);
    const dets = (d.active_detents || []).length ? d.active_detents.join(", ") : "none";
    const bands = (d.active_bands || []).length ? d.active_bands.join(", ") : "none";
    const r1 = Math.round(Number(simRampValues["1"] ?? 0.5) * 100);
    const r2 = Math.round(Number(simRampValues["2"] ?? 0.5) * 100);
    const srcTag = simOverrideLabel ? ` [${simOverrideLabel}]` : "";
    line.textContent = `POV: ${d.pov_label || "CENTER"} | Detents: ${dets} | Bands: ${bands} | Ramps: ${r1}%/${r2}% | LED: ${d.reactive_state || "idle"} | Shift: ${d.shift_held ? "ON" : "OFF"}${srcTag}`;
  } catch {}
}

document.getElementById("sim-enable").addEventListener("change", (e) => {
  if (e.target.checked) sendSimInput();
  else fetch("/api/sim-input/reset", { method: "POST" }).catch(() => {});
});
for (const sid of ["sim-stick-x", "sim-stick-y", "sim-twist", "sim-throttle", "sim-aux"]) {
  const el = document.getElementById(sid);
  if (!el) continue;
  el.addEventListener("input", () => {
    _updateSimLabels();
    if (document.getElementById("sim-enable").checked) sendSimInput();
  });
}
document.querySelectorAll(".sim-hat-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    simHatX = Number(btn.dataset.hx || 0);
    simHatY = Number(btn.dataset.hy || 0);
    document.querySelectorAll(".sim-hat-btn").forEach(b => b.classList.toggle("primary", b === btn));
    if (document.getElementById("sim-enable").checked) sendSimInput();
  });
});
document.querySelectorAll(".sim-btn-chip").forEach(btn => {
  btn.addEventListener("click", () => {
    const key = `${btn.dataset.side}:${btn.dataset.btn}`;
    if (simPressed.has(key)) {
      simPressed.delete(key);
      btn.classList.remove("primary");
    } else {
      simPressed.set(key, { side: btn.dataset.side, btn: btn.dataset.btn });
      btn.classList.add("primary");
    }
    if (document.getElementById("sim-enable").checked) sendSimInput();
  });
});
document.getElementById("sim-shift-sticky").addEventListener("click", (e) => {
  simShiftSticky = !simShiftSticky;
  e.target.classList.toggle("primary", simShiftSticky);
  if (document.getElementById("sim-enable").checked) sendSimInput();
});
document.getElementById("btn-sim-step-ramp").addEventListener("click", () => {
  document.getElementById("sim-enable").checked = true;
  sendSimInput(0.15);
});
document.querySelectorAll(".sim-ann-chip").forEach(btn => {
  btn.addEventListener("click", () => {
    const key = btn.dataset.ann;
    if (!key) return;
    if (simAnnunciators.has(key)) {
      simAnnunciators.delete(key);
      btn.classList.remove("primary");
    } else {
      simAnnunciators.add(key);
      btn.classList.add("primary");
    }
    document.getElementById("sim-enable").checked = true;
    sendSimInput();
  });
});
document.getElementById("sim-aircraft")?.addEventListener("input", () => {
  if (document.getElementById("sim-enable").checked) sendSimInput();
});
document.getElementById("btn-sim-load-preset").addEventListener("click", async () => {
  const pid = document.getElementById("sim-preset-sel").value;
  if (!pid) {
    simOverrideCfg = null;
    simOverrideLabel = "";
    document.getElementById("sim-enable").checked = true;
    sendSimInput();
    showToast("Simulating your active configuration");
    return;
  }
  try {
    const res = await fetch("/api/library/item?id=" + encodeURIComponent(pid));
    const d = await res.json();
    if (!res.ok || !d.config) throw new Error(d.error || "Preset load failed");
    simOverrideCfg = d.config;
    simOverrideLabel = (d.profile && d.profile.id) || pid;
    document.getElementById("sim-enable").checked = true;
    sendSimInput();
    showToast(`Simulating preset "${(d.profile && d.profile.name) || pid}" (config untouched)`);
  } catch (e) {
    showToast("Could not load preset: " + e.message, true);
  }
});
document.getElementById("sim-reset").addEventListener("click", async () => {
  document.getElementById("sim-stick-x").value = "0";
  document.getElementById("sim-stick-y").value = "0";
  document.getElementById("sim-twist").value = "0";
  document.getElementById("sim-aux").value = "0";
  document.getElementById("sim-throttle").value = "0";
  simHatX = 0;
  simHatY = 0;
  simRampValues = { "1": 0.5, "2": 0.5 };
  simPressed.clear();
  simAnnunciators.clear();
  simShiftSticky = false;
  document.querySelectorAll(".sim-btn-chip").forEach(b => b.classList.remove("primary"));
  document.querySelectorAll(".sim-ann-chip").forEach(b => b.classList.remove("primary"));
  const acEl = document.getElementById("sim-aircraft");
  if (acEl) acEl.value = "";
  document.querySelectorAll(".sim-hat-btn").forEach(b => b.classList.toggle("primary", b.dataset.hx === "0" && b.dataset.hy === "0"));
  document.getElementById("sim-shift-sticky").classList.remove("primary");
  _updateSimLabels();
  await fetch("/api/sim-input/reset", { method: "POST" }).catch(() => {});
  if (document.getElementById("sim-enable").checked) sendSimInput();
});

// ---------------------------------------------------------------------------
// Global Binding Search & Complete Matrix (Ctrl+K)
// ---------------------------------------------------------------------------
function _findSlotForInput(side, type, key) {
  const slots = (cfg.pdf_slots && cfg.pdf_slots[side]) || {};
  for (const [sid, meta] of Object.entries(slots)) {
    if (!meta) continue;
    if (type === "btn" && meta.type === "btn" && String(meta.btn) === String(key)) return sid;
    if (type === "axis" && meta.type === "axis" && String(meta.axis) === String(key)) return sid;
  }
  return "";
}

function collectMatrixEntries() {
  const rows = [];
  for (const side of ["stick", "throttle", "aux"]) {
    const dev = cfg[side] || {};
    for (const [b, act] of Object.entries(dev.buttons || {})) {
      if (!act || act === "NONE") continue;
      rows.push({ source: side, layer: "normal", input: `B${b}`, action: act, slot: _findSlotForInput(side, "btn", b), side });
    }
    for (const [b, act] of Object.entries(dev.shift_buttons || {})) {
      if (!act || act === "NONE") continue;
      rows.push({ source: side, layer: "shift", input: `Shift+B${b}`, action: act, slot: _findSlotForInput(side, "btn", b), side });
    }
    for (const [ax, role] of Object.entries(dev.axes || {})) {
      if (!role || role === "NONE") continue;
      rows.push({ source: side, layer: "axis", input: ax, action: role, slot: _findSlotForInput(side, "axis", ax), side });
    }
    for (const [b, rule] of Object.entries((cfg.tempo && cfg.tempo[side]) || {})) {
      if (!rule || (!rule.short && !rule.long)) continue;
      rows.push({
        source: side,
        layer: "tempo",
        input: `B${b}`,
        action: `Tap: ${rule.short || "—"} | Hold: ${rule.long || "—"}`,
        slot: _findSlotForInput(side, "btn", b),
        side,
      });
    }
  }
  const zones = ((cfg.throttle_detents || {}).zones) || [];
  zones.forEach((z, i) => {
    rows.push({
      source: "detent",
      layer: "normal",
      input: `${Math.round(Number(z.pos || 0) * 100)}% (${z.mode || "in"})`,
      action: `${z.name || "Detent " + (i + 1)} → ${z.action || "NONE"}`,
      slot: "",
      side: "throttle",
    });
  });
  for (const [mname, spec] of Object.entries(cfg.macros || {})) {
    const steps = (spec && spec.steps) ? spec.steps.map(x => typeof x === "string" ? x : (x.action || x.kind)) : (Array.isArray(spec) ? spec : []);
    rows.push({ source: "macro", layer: "normal", input: `MACRO:${mname}`, action: steps.join(" → ") || "(empty)", slot: "", side: "" });
  }
  return rows;
}

function jumpToBinding(side, layer, slotId) {
  document.getElementById("binding-matrix-dialog").close();
  if (!side) return;
  if (layer === "shift" || layer === "normal") {
    editLayer = layer === "shift" ? "shift" : "normal";
    const lb = document.getElementById("btn-layer");
    lb.textContent = editLayer === "shift" ? "SHIFT" : "Normal";
    lb.classList.toggle("layer-shift", editLayer === "shift");
  }
  setViewMode(side);
  renderAll();
  if (slotId) {
    setTimeout(() => {
      const el = document.querySelector(`.pdf-select[data-side="${side}"][data-slot="${slotId}"]`);
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "center" });
        el.classList.add("held");
        setTimeout(() => el.classList.remove("held"), 1600);
      }
    }, 60);
  }
}

function formatMatrixAction(rawAction) {
  const friendlyOn = document.getElementById("matrix-friendly-labels")?.checked !== false;
  if (!friendlyOn) return rawAction;
  const labels = (typeof getEffectiveGameLabels === "function" ? getEffectiveGameLabels() : ((GAMES[currentGameId()] && GAMES[currentGameId()].labels) || {}));
  const act = String(rawAction || "");
  if (labels[act]) return `${labels[act]} (${act})`;
  return act;
}

function renderBindingMatrix() {
  const q = (document.getElementById("matrix-search").value || "").trim().toLowerCase();
  const srcF = document.getElementById("matrix-source").value;
  const layF = document.getElementById("matrix-layer").value;
  const all = collectMatrixEntries();
  const filtered = all.filter(r => {
    if (srcF !== "all" && r.source !== srcF) return false;
    if (layF !== "all" && r.layer !== layF) return false;
    if (!q) return true;
    const dispAct = formatMatrixAction(r.action);
    return `${r.source} ${r.layer} ${r.input} ${r.action} ${dispAct} ${r.slot}`.toLowerCase().includes(q);
  });
  document.getElementById("matrix-summary").textContent = `Showing ${filtered.length} of ${all.length} bindings`;
  const tbody = document.getElementById("matrix-rows");
  tbody.textContent = "";
  for (const r of filtered) {
    const tr = document.createElement("tr");
    tr.style.borderBottom = "1px solid var(--border)";
    for (const [txt, style] of [
      [r.source.toUpperCase(), "padding:6px 9px;font:700 10.5px var(--mono);color:var(--accent);"],
      [r.layer, "padding:6px 9px;font:11px var(--mono);color:var(--muted);"],
      [r.slot ? `${r.input} (${r.slot})` : r.input, "padding:6px 9px;font:600 11.5px var(--mono);"],
      [formatMatrixAction(r.action), "padding:6px 9px;"],
    ]) {
      const td = document.createElement("td");
      td.style.cssText = style;
      td.textContent = txt;
      tr.appendChild(td);
    }
    const tdAct = document.createElement("td");
    tdAct.style.cssText = "padding:5px 8px;text-align:right;";
    if (r.side) {
      const jb = document.createElement("button");
      jb.type = "button";
      jb.className = "small";
      jb.textContent = "Jump";
      jb.addEventListener("click", () => jumpToBinding(r.side, r.layer, r.slot));
      tdAct.appendChild(jb);
    }
    tr.appendChild(tdAct);
    tbody.appendChild(tr);
  }
}

function openBindingMatrixModal() {
  closeToolsPopover();
  renderBindingMatrix();
  document.getElementById("binding-matrix-dialog").showModal();
  setTimeout(() => document.getElementById("matrix-search").focus(), 40);
}

document.getElementById("btn-binding-matrix").addEventListener("click", openBindingMatrixModal);
document.getElementById("btn-bar-matrix").addEventListener("click", openBindingMatrixModal);
document.getElementById("matrix-search").addEventListener("input", renderBindingMatrix);
document.getElementById("matrix-source").addEventListener("change", renderBindingMatrix);
document.getElementById("matrix-layer").addEventListener("change", renderBindingMatrix);
document.getElementById("matrix-friendly-labels")?.addEventListener("change", renderBindingMatrix);
document.getElementById("binding-matrix-close").addEventListener("click", () => {
  document.getElementById("binding-matrix-dialog").close();
});

// ---------------------------------------------------------------------------
// External Importer (Joystick Gremlin XML / Elite .binds / DCS .diff.lua)
// ---------------------------------------------------------------------------
let extImportParsedCfg = null;
let extImportFilename = "";

function openExternalImportModal() {
  closeToolsPopover();
  extImportParsedCfg = null;
  document.getElementById("btn-ext-imp-load").disabled = true;
  const dh = document.getElementById("ext-imp-diff");
  if (dh) dh.textContent = "";
  document.getElementById("external-import-dialog").showModal();
}

document.getElementById("btn-external-import").addEventListener("click", openExternalImportModal);
document.getElementById("ext-imp-file").addEventListener("change", async (e) => {
  const file = e.target.files && e.target.files[0];
  if (!file) return;
  extImportFilename = file.name || "";
  document.getElementById("ext-imp-text").value = await file.text();
});
document.getElementById("btn-ext-imp-parse").addEventListener("click", async () => {
  const text = document.getElementById("ext-imp-text").value;
  const fmt = document.getElementById("ext-imp-format").value;
  const prev = document.getElementById("ext-imp-preview");
  const loadBtn = document.getElementById("btn-ext-imp-load");
  const diffHost = document.getElementById("ext-imp-diff");
  extImportParsedCfg = null;
  loadBtn.disabled = true;
  if (diffHost) diffHost.textContent = "";
  try {
    const res = await fetch("/api/import/external", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, filename: extImportFilename, format: fmt, apply: false }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || `HTTP ${res.status}`);
    extImportParsedCfg = d.config;
    loadBtn.disabled = false;
    const warnTxt = (d.warnings && d.warnings.length) ? ` | Warnings: ${d.warnings.join("; ")}` : "";
    prev.textContent = `Detected: ${d.format} | Mapped ${d.mapped_buttons} button(s), ${d.mapped_axes} axis/axes${warnTxt}`;
    renderInlineDiff(diffHost, d.diff, "Imported bindings match your current saved config.");
  } catch (e) {
    prev.textContent = "Parse failed: " + e.message;
  }
});
document.getElementById("btn-ext-imp-load").addEventListener("click", () => {
  if (!extImportParsedCfg) return;
  cfg = extImportParsedCfg;
  setDirty(true);
  renderAll();
  document.getElementById("external-import-dialog").close();
  showToast("Imported external profile — click Save & Apply to persist.");
});
document.getElementById("external-import-close").addEventListener("click", () => {
  document.getElementById("external-import-dialog").close();
});

// ---------------------------------------------------------------------------
// Automatic Config Snapshot History ("Time Machine")
// ---------------------------------------------------------------------------
async function refreshSnapshots() {
  const status = document.getElementById("snapshots-status");
  const host = document.getElementById("snapshots-list");
  status.textContent = "Loading snapshots…";
  host.textContent = "";
  try {
    const res = await fetch("/api/snapshots");
    const d = await res.json();
    const list = d.snapshots || [];
    status.textContent = list.length ? `${list.length} snapshot(s) available` : "No snapshots yet — snapshots are created automatically when saving config changes.";
    if (!list.length) {
      const emp = document.createElement("div");
      emp.style.cssText = "padding:14px;border:1px dashed var(--border);border-radius:8px;color:var(--muted);font-size:12px;";
      emp.textContent = "Nothing saved yet.";
      host.appendChild(emp);
      return;
    }
    for (const sn of list) {
      const row = document.createElement("div");
      row.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--panel);";
      const left = document.createElement("div");
      const top = document.createElement("div");
      top.style.cssText = "font:700 12px var(--mono);color:var(--text);";
      top.textContent = `${sn.created_at} · ${sn.reason}`;
      const sub = document.createElement("div");
      sub.style.cssText = "font:11.5px var(--mono);color:var(--muted);";
      sub.textContent = `Game: ${(sn.game || "?").toUpperCase()} | Mode: ${(sn.output_mode || "xbox").toUpperCase()} | Stick: ${sn.stick_buttons} btns · Throttle: ${sn.throttle_buttons} btns`;
      left.append(top, sub);

      const acts = document.createElement("div");
      acts.style.cssText = "display:flex;gap:6px;";
      const btnDiff = document.createElement("button");
      btnDiff.type = "button";
      btnDiff.className = "small";
      btnDiff.textContent = "Preview Diff";
      btnDiff.addEventListener("click", async () => {
        const wrap = document.getElementById("snap-diff-wrap");
        const title = document.getElementById("snap-diff-title");
        const rows = document.getElementById("snap-diff-rows");
        wrap.style.display = "block";
        title.textContent = `Snapshot Diff: ${sn.created_at} (${sn.reason}) vs Active Config`;
        rows.textContent = "Loading diff…";
        try {
          const pr = await fetch("/api/snapshots/preview?id=" + encodeURIComponent(sn.id));
          const pd = await pr.json();
          if (!pr.ok) throw new Error(pd.error || `HTTP ${pr.status}`);
          renderInlineDiff(rows, pd.diff, "This snapshot is identical to your current saved config.");
        } catch (err) {
          rows.textContent = "Diff failed: " + err.message;
        }
      });
      const btnRest = document.createElement("button");
      btnRest.type = "button";
      btnRest.className = "small primary";
      btnRest.textContent = "Restore";
      btnRest.addEventListener("click", async () => {
        const r = await fetch("/api/snapshots/restore", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: sn.id }),
        });
        const rd = await r.json();
        if (!r.ok) { showToast("Restore failed: " + (rd.error || r.status), true); return; }
        cfg = rd.config;
        setDirty(false);
        renderAll();
        refreshSnapshots();
        showToast(`Restored snapshot ${sn.created_at}`);
      });
      const btnDel = document.createElement("button");
      btnDel.type = "button";
      btnDel.className = "small danger-text";
      btnDel.textContent = "Delete";
      btnDel.addEventListener("click", async () => {
        await fetch("/api/snapshots/delete", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: sn.id }),
        });
        refreshSnapshots();
      });
      acts.append(btnDiff, btnRest, btnDel);
      row.append(left, acts);
      host.appendChild(row);
    }
  } catch (e) {
    status.textContent = "Failed to load snapshots: " + e.message;
  }
}

function openSnapshotsModal() {
  closeToolsPopover();
  document.getElementById("snapshots-dialog").showModal();
  refreshSnapshots();
}

document.getElementById("btn-snapshots").addEventListener("click", openSnapshotsModal);
document.getElementById("btn-snap-refresh").addEventListener("click", refreshSnapshots);
document.getElementById("snapshots-close").addEventListener("click", () => {
  document.getElementById("snapshots-dialog").close();
});
document.getElementById("btn-open-hud").addEventListener("click", () => {
  closeToolsPopover();
  window.open("/hud", "_blank");
});
document.getElementById("tester-close").addEventListener("click", () => {
  document.getElementById("tester-dialog").close();
});

// ---------------------------------------------------------------------------
// Sim Binding File Exporter (Elite / Star Citizen / DCS)
// ---------------------------------------------------------------------------
let activeSimExport = { target: "elite", filename: "VKB-FlightDeck.4.1.binds", content: "" };

let discoveredExportDirs = {};

async function refreshSimExportDirs() {
  try {
    const res = await fetch("/api/steam/discover");
    if (res.ok) {
      const d = await res.json();
      discoveredExportDirs = d.export_dirs || {};
      const destInp = document.getElementById("sim-export-dest");
      if (destInp && !destInp.value.trim()) {
        destInp.value = discoveredExportDirs[activeSimExport.target] || "";
      }
    }
  } catch {}
}

async function loadSimExport(target) {
  activeSimExport.target = target;
  for (const [id, t] of [["btn-sim-exp-elite", "elite"], ["btn-sim-exp-sc", "starcitizen"], ["btn-sim-exp-dcs", "dcs"]]) {
    document.getElementById(id).classList.toggle("primary", t === target);
  }
  const destInp = document.getElementById("sim-export-dest");
  if (destInp) destInp.value = discoveredExportDirs[target] || "";
  const meta = document.getElementById("sim-export-meta");
  const prev = document.getElementById("sim-export-preview");
  meta.textContent = "Generating…";
  try {
    const res = await fetch("/api/export/sim?target=" + encodeURIComponent(target));
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const cd = res.headers.get("Content-Disposition") || "";
    const m = cd.match(/filename="([^"]+)"/);
    const fname = m ? m[1] : `${target}.txt`;
    const txt = await res.text();
    activeSimExport = { target, filename: fname, content: txt };
    meta.textContent = `File: ${fname} (${txt.length} bytes)`;
    prev.value = txt;
  } catch (e) {
    meta.textContent = "Export error: " + e.message;
    prev.value = "";
  }
}

function openSimExportModal() {
  closeToolsPopover();
  document.getElementById("sim-export-dialog").showModal();
  refreshSimExportDirs();
  loadSimExport(activeSimExport.target || "elite");
}

document.getElementById("sim-export-save-direct").addEventListener("click", async () => {
  const dest = document.getElementById("sim-export-dest").value.trim();
  const st = document.getElementById("sim-export-save-status");
  if (!dest) { st.textContent = "Enter a destination folder path first."; return; }
  try {
    const res = await fetch("/api/export/sim/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target: activeSimExport.target, dest_dir: dest }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || `HTTP ${res.status}`);
    st.textContent = `Saved ${d.path}${d.backup_path ? " (backup: " + d.backup_path + ")" : ""}`;
    showToast(`Saved ${d.filename} to game folder!`);
  } catch (e) {
    st.textContent = "Save failed: " + e.message;
  }
});

document.getElementById("btn-sim-export").addEventListener("click", openSimExportModal);
document.getElementById("btn-sim-exp-elite").addEventListener("click", () => loadSimExport("elite"));
document.getElementById("btn-sim-exp-sc").addEventListener("click", () => loadSimExport("starcitizen"));
document.getElementById("btn-sim-exp-dcs").addEventListener("click", () => loadSimExport("dcs"));
document.getElementById("sim-export-copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(activeSimExport.content || "");
    showToast(`Copied ${activeSimExport.filename}!`);
  } catch {
    showToast("Copy failed — select text manually.", true);
  }
});
document.getElementById("sim-export-download").addEventListener("click", () => {
  const blob = new Blob([activeSimExport.content || ""], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = activeSimExport.filename || "bindings.txt";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
});
document.getElementById("sim-export-close").addEventListener("click", () => {
  document.getElementById("sim-export-dialog").close();
});

function buildKneeboardDOM(target) {
  target.textContent = "";
  const game = GAMES[currentGameId()];
  const s = cfg.settings || {};
  const _om = currentOutputMode();
  const modeLbl = _om === "thrustmaster" ? "Thrustmaster T.Flight HOTAS" : (_om === "hotas" ? "Combined Virtual HOTAS (32 Btns, 8 Axes)" : "Xbox 360 + Keyboard");
  const hdr = document.createElement("p");
  hdr.style.margin = "0 0 8px";
  hdr.textContent = `Game: ${game.name} | Output: ${modeLbl} | Deadzone: ${Math.round((s.deadzone ?? 0.04)*100)}% | Expo: ${Number(s.expo ?? 1.25).toFixed(2)} | Tempo: ${s.tempo_ms || 300}ms`;
  target.appendChild(hdr);

  const grid = document.createElement("div");
  grid.className = "kb-grid";

  const makeTable = (title, cols, rows) => {
    const card = document.createElement("div");
    card.className = "kb-card";
    const h3 = document.createElement("h3");
    h3.textContent = title;
    card.appendChild(h3);
    const tbl = document.createElement("table");
    tbl.className = "kb-table";
    const thead = document.createElement("thead");
    const htr = document.createElement("tr");
    for (const c of cols) {
      const th = document.createElement("th"); th.textContent = c; htr.appendChild(th);
    }
    thead.appendChild(htr); tbl.appendChild(thead);
    const tbody = document.createElement("tbody");
    for (const r of rows) {
      const tr = document.createElement("tr");
      for (const cell of r) {
        const td = document.createElement("td"); td.textContent = cell; tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
    tbl.appendChild(tbody); card.appendChild(tbl); grid.appendChild(card);
  };

  for (const [side, label] of [["stick", "Stick"], ["throttle", "Throttle"], ["aux", "Pedals / Aux"]]) {
    const dev = cfg[side] || {};
    const rows = [];
    const tempoSide = (cfg.tempo && cfg.tempo[side]) || {};
    const nums = [...new Set([
      ...Object.keys(dev.buttons || {}),
      ...Object.keys(dev.shift_buttons || {}),
      ...Object.keys(tempoSide),
    ])].sort((a, b) => Number(a) - Number(b));
    for (const b of nums) {
      const norm = (dev.buttons && dev.buttons[b]) || "";
      const shft = (dev.shift_buttons && dev.shift_buttons[b]) || "";
      const trule = tempoSide[b];
      const normTxt = norm ? (game.labels[norm] ? `${norm} (${game.labels[norm]})` : norm) : "—";
      const altParts = [];
      if (shft) altParts.push(`Shift: ${shft}`);
      if (trule && (trule.short || trule.long)) altParts.push(`Tempo: ${trule.short || "-"} / ${trule.long || "-"}`);
      rows.push([`B${b}`, normTxt, altParts.join(" | ") || "—"]);
    }
    for (const [ax, role] of Object.entries(dev.axes || {})) {
      rows.push([ax, role, "Axis"]);
    }
    if (dev.hat && dev.hat !== "NONE") rows.push(["HAT", dev.hat, "8-way POV"]);
    if (rows.length) makeTable(`${label} Bindings`, ["Input", "Function", "Shift / Tempo"], rows);
  }

  const dial = cfg.mode_dial || {};
  if (dial.enabled && dial.slots && typeof dial.slots === "object") {
    const dialRows = Object.entries(dial.slots).sort((a, b) => Number(a[0]) - Number(b[0])).map(([slot, spec]) => {
      const target = (spec && (spec.target || spec.profile || spec.detent_preset)) || "—";
      const kind = (spec && spec.kind) || "profile";
      return [`Pos ${slot}`, kind, target];
    });
    if (dialRows.length) makeTable("STECS 5-Pos Mode Dial", ["Pos", "Type", "Target"], dialRows);
  }

  const dets = (cfg.throttle_detents && Array.isArray(cfg.throttle_detents.detents)) ? cfg.throttle_detents.detents : [];
  if (dets.length) {
    const detRows = dets.map(d => [
      d.name || "Detent",
      `${Math.round((Number(d.pos ?? 0)) * 100)}%`,
      d.action || (d.snap ? "Snap Zone" : "—"),
    ]);
    makeTable("Throttle Detents", ["Detent", "Pos", "Trigger / Snap"], detRows);
  }

  const macroRows = Object.entries(cfg.macros || {}).map(([n, spec]) => {
    const steps = (spec && spec.steps) ? spec.steps.map(x => typeof x === "string" ? x : x.action) : (Array.isArray(spec) ? spec : []);
    return [n, steps.join(" → ")];
  });
  if (macroRows.length) makeTable("Defined Macros", ["Macro", "Sequence"], macroRows);
  target.appendChild(grid);
}

let kneeboardViewMode = "table";

function kneeboardDiagramQuery() {
  const side = document.getElementById("kb-diag-side")?.value || "both";
  const layer = document.getElementById("kb-diag-layer")?.value || "both";
  const labels = document.getElementById("kb-diag-labels")?.value || "friendly";
  const theme = document.getElementById("kb-diag-theme")?.value || "dark";
  const swap = document.getElementById("kb-diag-swap")?.checked ? "1" : "0";
  const aux = document.getElementById("kb-diag-aux")?.checked ? "1" : "0";
  return {
    side,
    layer,
    labels,
    theme,
    swap,
    aux,
    qs: `side=${encodeURIComponent(side)}&layer=${encodeURIComponent(layer)}&labels=${encodeURIComponent(labels)}&theme=${encodeURIComponent(theme)}&swap=${swap}&aux=${aux}`,
  };
}

function refreshKneeboardDiagramPreview() {
  if (kneeboardViewMode !== "diagram") return;
  const dq = kneeboardDiagramQuery();
  const dw = document.getElementById("kneeboard-diagram-wrap");
  if (dw) dw.style.background = dq.theme === "light" ? "#ffffff" : "#0b0f14";
  document.getElementById("kneeboard-diagram-img").src = `/api/kneeboard-diagram.svg?${dq.qs}&t=${Date.now()}`;
}

function setKneeboardViewMode(mode) {
  kneeboardViewMode = mode === "diagram" ? "diagram" : "table";
  const isDiag = kneeboardViewMode === "diagram";
  document.getElementById("btn-kb-mode-table").classList.toggle("primary", !isDiag);
  document.getElementById("btn-kb-mode-diagram").classList.toggle("primary", isDiag);
  const ctrl = document.getElementById("kb-diag-controls");
  if (ctrl) ctrl.style.display = isDiag ? "flex" : "none";
  document.getElementById("kneeboard-body").style.display = isDiag ? "none" : "";
  const dw = document.getElementById("kneeboard-diagram-wrap");
  dw.style.display = isDiag ? "block" : "none";
  if (isDiag) refreshKneeboardDiagramPreview();
}

document.getElementById("btn-kb-mode-table").addEventListener("click", () => setKneeboardViewMode("table"));
document.getElementById("btn-kb-mode-diagram").addEventListener("click", () => setKneeboardViewMode("diagram"));
document.getElementById("kb-diag-side")?.addEventListener("change", refreshKneeboardDiagramPreview);
document.getElementById("kb-diag-layer")?.addEventListener("change", refreshKneeboardDiagramPreview);
document.getElementById("kb-diag-labels")?.addEventListener("change", refreshKneeboardDiagramPreview);
document.getElementById("kb-diag-theme")?.addEventListener("change", refreshKneeboardDiagramPreview);
document.getElementById("kb-diag-swap")?.addEventListener("change", refreshKneeboardDiagramPreview);
document.getElementById("kb-diag-aux")?.addEventListener("change", refreshKneeboardDiagramPreview);

document.getElementById("btn-kneeboard").addEventListener("click", () => {
  closeToolsPopover();
  const swEl = document.getElementById("kb-diag-swap");
  if (swEl) swEl.checked = !!(cfg.settings && cfg.settings.swap_side_by_side);
  buildKneeboardDOM(document.getElementById("kneeboard-body"));
  setKneeboardViewMode(kneeboardViewMode);
  document.getElementById("kneeboard-dialog").showModal();
});
document.getElementById("kneeboard-close").addEventListener("click", () => {
  document.getElementById("kneeboard-dialog").close();
});
document.getElementById("btn-kneeboard-print").addEventListener("click", () => {
  const pa = document.getElementById("kneeboard-print-area");
  buildKneeboardDOM(pa);
  document.getElementById("kneeboard-dialog").close();
  document.body.classList.add("print-kneeboard");
  window.print();
});
window.addEventListener("afterprint", () => {
  document.body.classList.remove("print-kneeboard");
});
document.getElementById("btn-kneeboard-download").addEventListener("click", () => {
  const pa = document.getElementById("kneeboard-print-area");
  buildKneeboardDOM(pa);
  const docHtml = `<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>VKB FlightDeck Kneeboard</title><style>body{font-family:system-ui,sans-serif;padding:20px;color:#0f172a;background:#fff}h3{margin:10px 0 4px;color:#0369a1;font-size:13px}table{width:100%;border-collapse:collapse;margin-bottom:12px;font-size:12px}th,td{border:1px solid #cbd5e1;padding:4px 8px;text-align:left}.kb-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}.kb-card{border:1px solid #cbd5e1;border-radius:8px;padding:10px}</style></head><body><h1>VKB FlightDeck Kneeboard</h1>${pa.innerHTML}</body></html>`;
  const blob = new Blob([docHtml], { type: "text/html" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = `kneeboard-${currentGameId()}.html`; a.click();
  URL.revokeObjectURL(a.href);
});
document.getElementById("btn-kneeboard-svg").addEventListener("click", async () => {
  const dq = kneeboardDiagramQuery();
  const ep = kneeboardViewMode === "diagram" ? `/api/kneeboard-diagram.svg?${dq.qs}` : "/api/kneeboard.svg";
  const themeTag = dq.theme === "light" ? "-light" : "";
  const suffix = kneeboardViewMode === "diagram" ? `-diagram-${dq.side}-${dq.layer}${themeTag}` : "";
  try {
    const res = await fetch(ep);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const svg = await res.text();
    const blob = new Blob([svg], { type: "image/svg+xml" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = `kneeboard${suffix}-${currentGameId()}.svg`; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1500);
  } catch (e) {
    showToast("SVG export failed: " + e.message, true);
  }
});
document.getElementById("btn-kneeboard-png").addEventListener("click", async () => {
  const dq = kneeboardDiagramQuery();
  const ep = kneeboardViewMode === "diagram" ? `/api/kneeboard-diagram.svg?${dq.qs}` : "/api/kneeboard.svg";
  const themeTag = dq.theme === "light" ? "-light" : "";
  const suffix = kneeboardViewMode === "diagram" ? `-diagram-${dq.side}-${dq.layer}${themeTag}` : "";
  try {
    const res = await fetch(ep);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const svgText = await res.text();
    const svgBlob = new Blob([svgText], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(svgBlob);
    const img = new Image();
    await new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = () => reject(new Error("Could not rasterize SVG"));
      img.src = url;
    });
    const canvas = document.createElement("canvas");
    canvas.width = (img.naturalWidth || 1200) * 2;
    canvas.height = (img.naturalHeight || 800) * 2;
    const ctx = canvas.getContext("2d");
    ctx.scale(2, 2);
    ctx.drawImage(img, 0, 0);
    URL.revokeObjectURL(url);
    canvas.toBlob(blob => {
      if (!blob) return;
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = `kneeboard${suffix}-${currentGameId()}.png`; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    }, "image/png");
  } catch (e) {
    showToast("PNG export failed: " + e.message, true);
  }
});

// ---------------------------------------------------------------------------
// Live Curve Dot Preview
// ---------------------------------------------------------------------------
function updateCurveLiveDot(data) {
  const dot = document.getElementById("curve-live-dot");
  const ceDot = document.getElementById("curve-editor-live-dot");
  const ceOpen = Boolean(document.getElementById("curve-editor-dialog")?.open);
  if (!dot && !ceDot) return;
  const xOut = data.xbox || {};
  const magForRole = (r) => {
    let m = 0;
    if (r === "LY") m = Math.abs(Number(xOut.ly || 0)) / 32767;
    else if (r === "LX" || r === "global") m = Math.max(Math.abs(Number(xOut.lx || 0)), Math.abs(Number(xOut.ly || 0))) / 32767;
    else if (r === "RX") m = Math.abs(Number(xOut.rx || 0)) / 32767;
    else if (r === "RY") m = Math.abs(Number(xOut.ry || 0)) / 32767;
    else if (r === "THROTTLE") m = Number(data.throttle_norm || 0);
    else if (r === "TWIST_YAW" || r === "RUDDER_YAW") m = Math.abs(Number(xOut.rx || 0)) / 32767;
    return Math.max(0, Math.min(1, m));
  };

  if (dot) {
    const { role, dz, expo, sat, points } = activeCurveParams();
    const mag = magForRole(role);
    if (mag < 0.005) {
      dot.style.display = "none";
    } else {
      let y = 0;
      if (mag >= dz) {
        const m = Math.min(1, (mag - dz) / Math.max(1e-6, 1 - dz));
        y = (points ? evalCurvePoints(m, points) : Math.pow(m, expo)) * sat;
      }
      dot.setAttribute("cx", (mag * 140).toFixed(1));
      dot.setAttribute("cy", (84 - y * 84).toFixed(1));
      dot.style.display = "";
    }
  }

  if (ceDot && ceOpen) {
    const mag = magForRole(typeof curveEditRole !== "undefined" ? curveEditRole : "LX");
    if (mag < 0.005) {
      ceDot.style.display = "none";
    } else {
      const y = (typeof curveEditPts !== "undefined" && curveEditPts.length >= 2) ? evalCurvePoints(mag, curveEditPts) : mag;
      ceDot.setAttribute("cx", (20 + mag * 420).toFixed(1));
      ceDot.setAttribute("cy", (20 + (1 - Math.max(0, Math.min(1, y))) * 200).toFixed(1));
      ceDot.style.display = "";
    }
  } else if (ceDot) {
    ceDot.style.display = "none";
  }
}

// ---------------------------------------------------------------------------
// Community Profile Share Codes (VKB1:...) & Markdown / Reddit Export
// ---------------------------------------------------------------------------
async function generateShareCode() {
  const out = document.getElementById("share-code-out");
  const mdOut = document.getElementById("share-md-out");
  const meta = document.getElementById("share-code-meta");
  meta.textContent = "Encoding…";
  try {
    const res = await fetch("/api/share/encode", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config: cfg }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || `HTTP ${res.status}`);
    out.value = d.code || "";
    if (mdOut) mdOut.value = d.markdown || "";
    meta.textContent = `${(d.code || "").length} chars — ready to paste into Discord, Reddit, or GitHub.`;
  } catch (e) {
    meta.textContent = "Encode failed: " + e.message;
  }
}

document.getElementById("btn-share-copy-md")?.addEventListener("click", async () => {
  try {
    const md = document.getElementById("share-md-out")?.value || "";
    if (!md) throw new Error("Summary not generated yet");
    await navigator.clipboard.writeText(md);
    showToast("Copied Reddit / Discord Markdown summary!");
  } catch {
    showToast("Copy failed — expand preview to copy manually.", true);
  }
});

function openShareCodeModal() {
  closeToolsPopover();
  document.getElementById("share-code-dialog").showModal();
  generateShareCode();
}

document.getElementById("btn-share-code").addEventListener("click", openShareCodeModal);
document.getElementById("btn-share-gen").addEventListener("click", generateShareCode);
document.getElementById("btn-share-copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("share-code-out").value || "");
    showToast("Copied VKB1 share code!");
  } catch {
    showToast("Copy failed — select code manually.", true);
  }
});
document.getElementById("btn-share-apply").addEventListener("click", async () => {
  const code = document.getElementById("share-code-in").value.trim();
  const st = document.getElementById("share-import-status");
  if (!code) { st.textContent = "Paste a VKB1:... code first."; return; }
  try {
    const res = await fetch("/api/share/decode", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || `HTTP ${res.status}`);
    cfg = d.config;
    setDirty(true);
    renderAll();
    st.textContent = "Decoded! Click Save & Apply to activate.";
    showToast("Loaded shared profile — Save & Apply to activate.");
  } catch (e) {
    st.textContent = "Decode error: " + e.message;
  }
});
document.getElementById("share-code-close").addEventListener("click", () => {
  document.getElementById("share-code-dialog").close();
});

// ---------------------------------------------------------------------------
// Reactive LED Palette Editor (Per-Profile, RAM-Only 0xA5 0x0A)
// ---------------------------------------------------------------------------
const DEFAULT_LED_PALETTE = {
  paused: { label: "Paused", rgb: [7, 4, 0], mode: "fast_blink" },
  shift: { label: "Shift Layer", rgb: [0, 7, 7], mode: "constant" },
  sim_caution: { label: "Sim Master Caution", rgb: [7, 0, 0], mode: "ultra_fast" },
  sim_silent: { label: "Sim Silent Running", rgb: [7, 3, 0], mode: "fast_blink" },
  sim_hardpoints: { label: "Sim Hardpoints Out", rgb: [7, 0, 0], mode: "constant" },
  sim_gear: { label: "Sim Landing Gear", rgb: [0, 7, 0], mode: "constant" },
  sim_supercruise: { label: "Sim Supercruise", rgb: [0, 6, 7], mode: "slow_blink" },
  afterburner: { label: "Afterburner Detent", rgb: [7, 0, 0], mode: "fast_blink" },
  a1_mouse: { label: "A1 Mouse Mode", rgb: [7, 0, 7], mode: "constant" },
  mode_dial_1: { label: "Mode Dial Pos 1", rgb: [0, 7, 0], mode: "constant" },
  mode_dial_2: { label: "Mode Dial Pos 2", rgb: [0, 3, 7], mode: "constant" },
  mode_dial_3: { label: "Mode Dial Pos 3", rgb: [7, 6, 0], mode: "constant" },
  mode_dial_4: { label: "Mode Dial Pos 4", rgb: [5, 0, 7], mode: "constant" },
  mode_dial_5: { label: "Mode Dial Pos 5", rgb: [7, 3, 0], mode: "constant" },
  idle: { label: "Idle / Default", rgb: [0, 1, 4], mode: "constant" },
};
let ledPaletteDraft = {};
let lastScannedLedId = null;

const LED_PALETTE_GROUPS = [
  { id: "core", title: "Flight & Layer States", keys: ["idle", "shift", "a1_mouse", "afterburner", "paused"] },
  { id: "dial", title: "STECS 5-Pos Mode Dial", keys: ["mode_dial_1", "mode_dial_2", "mode_dial_3", "mode_dial_4", "mode_dial_5"] },
  { id: "sim", title: "Sim Telemetry Alerts", keys: ["sim_gear", "sim_supercruise", "sim_hardpoints", "sim_silent", "sim_caution"] },
];

let activeLedTab = "core";
let ledMasterMode = "default"; // "default" | "reactive" | "stealth"

const LED_MODE_LABELS = [
  ["off", "Off"],
  ["constant", "Solid"],
  ["slow_blink", "Slow Blink"],
  ["fast_blink", "Fast Blink"],
  ["ultra_fast", "Rapid Pulse"],
];

function syncLedMasterMode(mode) {
  ledMasterMode = mode === "stealth" ? "stealth" : (mode === "reactive" ? "reactive" : "default");
  document.getElementById("btn-palette-factory-restore")?.classList.toggle("active", ledMasterMode === "default");
  document.getElementById("btn-led-mode-reactive")?.classList.toggle("active", ledMasterMode === "reactive");
  document.getElementById("btn-palette-all-off")?.classList.toggle("active", ledMasterMode === "stealth");
  const rxCb = document.getElementById("palette-reactive-toggle");
  if (rxCb) rxCb.checked = ledMasterMode === "reactive";
}

function setLedTab(tabId) {
  activeLedTab = ["core", "dial", "sim", "hw"].includes(tabId) ? tabId : "core";
  document.querySelectorAll("[data-led-tab]").forEach(btn => {
    btn.setAttribute("aria-selected", btn.dataset.ledTab === activeLedTab ? "true" : "false");
  });
  const rowsHost = document.getElementById("led-palette-rows");
  const hwPanel = document.getElementById("led-adv-routing");
  const dialBar = document.getElementById("led-dial-sync-bar");
  const isHw = activeLedTab === "hw";
  if (rowsHost) rowsHost.style.display = isHw ? "none" : "grid";
  if (hwPanel) hwPanel.style.display = isHw ? "grid" : "none";
  if (dialBar) dialBar.style.display = activeLedTab === "dial" ? "flex" : "none";
  if (!isHw) renderLedPaletteModal();
}

function rgb3ToCss(rgb) {
  const c = v => Math.round((Math.max(0, Math.min(7, Number(v || 0))) / 7) * 255);
  return `rgb(${c(rgb[0])}, ${c(rgb[1])}, ${c(rgb[2])})`;
}

function rgb3ToHex(rgb) {
  const h = v => Math.round((Math.max(0, Math.min(7, Number(v || 0))) / 7) * 255).toString(16).padStart(2, "0");
  return `#${h(rgb[0])}${h(rgb[1])}${h(rgb[2])}`;
}

function hexToRgb3(hex) {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(String(hex || "").trim());
  if (!m) return [0, 0, 0];
  const q = x => Math.max(0, Math.min(7, Math.round((parseInt(x, 16) / 255) * 7)));
  return [q(m[1]), q(m[2]), q(m[3])];
}

function _updatePerDeviceRowVisibility() {
  const cb = document.getElementById("palette-per-device");
  const row = document.getElementById("palette-per-device-row");
  if (row) row.style.display = cb && cb.checked ? "flex" : "none";
}

function renderLedPaletteModal() {
  const host = document.getElementById("led-palette-rows");
  if (!host) return;
  host.textContent = "";
  const grp = LED_PALETTE_GROUPS.find(g => g.id === activeLedTab) || LED_PALETTE_GROUPS[0];
  for (const key of grp.keys) {
    const def = DEFAULT_LED_PALETTE[key];
    if (!def) continue;
    const cur = ledPaletteDraft[key] || { rgb: [...def.rgb], rgb2: [0, 0, 0], mode: def.mode, color_mode: "color1" };
    ledPaletteDraft[key] = {
      rgb: [...(cur.rgb || def.rgb)],
      rgb2: [...(cur.rgb2 || [0, 0, 0])],
      mode: cur.mode || def.mode,
      color_mode: cur.color_mode || "color1",
    };
    const entry = ledPaletteDraft[key];
    const row = document.createElement("div");
    row.className = "led-row";

    const picker1 = document.createElement("input");
    picker1.type = "color";
    picker1.className = "led-color-picker";
    picker1.value = rgb3ToHex(entry.rgb);
    picker1.title = `${def.label} color — RGB (${entry.rgb.join(",")})`;

    const lbl = document.createElement("span");
    lbl.className = "led-meta-name";
    lbl.textContent = def.label;

    picker1.addEventListener("input", () => {
      entry.rgb = hexToRgb3(picker1.value);
      picker1.title = `${def.label} color — RGB (${entry.rgb.join(",")})`;
      if (ledMasterMode !== "reactive") syncLedMasterMode("reactive");
    });

    const mSel = document.createElement("select");
    mSel.className = "dlg-select";
    mSel.title = "Blink pattern";
    for (const [mv, ml] of LED_MODE_LABELS) {
      const o = document.createElement("option");
      o.value = mv;
      o.textContent = ml;
      mSel.appendChild(o);
    }
    mSel.value = entry.mode;
    mSel.addEventListener("change", () => {
      entry.mode = mSel.value;
      if (ledMasterMode !== "reactive") syncLedMasterMode("reactive");
    });

    const cmSel = document.createElement("select");
    cmSel.className = "dlg-select";
    cmSel.title = "Color mode";
    for (const [cv, cl] of [["color1", "Single Color"], ["color1_alt_2", "Alternate 1 / 2"], ["color1_plus_2", "Blend 1 + 2"]]) {
      const o = document.createElement("option");
      o.value = cv;
      o.textContent = cl;
      cmSel.appendChild(o);
    }
    cmSel.value = entry.color_mode;

    const c2Slot = document.createElement("div");
    c2Slot.className = "led-c2-slot";
    const picker2 = document.createElement("input");
    picker2.type = "color";
    picker2.className = "led-color-picker secondary";
    picker2.value = rgb3ToHex(entry.rgb2);
    picker2.title = `Secondary color — RGB (${entry.rgb2.join(",")})`;
    picker2.style.visibility = entry.color_mode === "color1" ? "hidden" : "visible";
    picker2.addEventListener("input", () => {
      entry.rgb2 = hexToRgb3(picker2.value);
      picker2.title = `Secondary color — RGB (${entry.rgb2.join(",")})`;
      if (ledMasterMode !== "reactive") syncLedMasterMode("reactive");
    });
    c2Slot.appendChild(picker2);

    cmSel.addEventListener("change", () => {
      entry.color_mode = cmSel.value;
      picker2.style.visibility = cmSel.value === "color1" ? "hidden" : "visible";
      if (ledMasterMode !== "reactive") syncLedMasterMode("reactive");
    });

    const testBtn = document.createElement("button");
    testBtn.type = "button";
    testBtn.className = "small led-test-btn";
    testBtn.textContent = "Test";
    testBtn.addEventListener("click", async () => {
      const st = document.getElementById("led-palette-preview-out");
      const [r1, g1, b1] = entry.rgb;
      const [r2, g2, b2] = entry.rgb2 || [0, 0, 0];
      const cm = entry.color_mode || "color1";
      const ledIdsRaw = (document.getElementById("palette-led-ids")?.value || (cfg.settings && cfg.settings.reactive_led_ids) || "0, 10").trim();
      try {
        const res = await fetch("/api/leds/live", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "set", led_ids: ledIdsRaw, rgb: [r1, g1, b1], rgb2: [r2, g2, b2], color_mode: cm, mode: entry.mode }),
        });
        const d = await res.json();
        const modeLabel = (LED_MODE_LABELS.find(([mv]) => mv === entry.mode) || [entry.mode, entry.mode])[1];
        const tag = d.devices_updated > 0 ? `Sent to ${d.devices_updated} controller(s)` : "Previewed (0 controllers detected)";
        st.textContent = `${tag}: ${def.label} - ${modeLabel} on LEDs [${(d.led_ids || []).join(", ")}]`;
        st.title = `RGB (${r1},${g1},${b1}) CRC=${d.crc_hex} | ${d.frame_hex}`;
      } catch (e) {
        st.textContent = "Live test failed: " + e.message;
      }
    });

    row.append(picker1, lbl, mSel, cmSel, c2Slot, testBtn);
    host.appendChild(row);
  }
}

function openLedPaletteModal() {
  closeToolsPopover();
  ledPaletteDraft = JSON.parse(JSON.stringify(cfg.reactive_led_palette || {}));
  const s = cfg.settings || {};
  const initMode = s.led_stealth_off ? "stealth" : (s.reactive_leds ? "reactive" : "default");
  syncLedMasterMode(initMode);
  const idsInp = document.getElementById("palette-led-ids");
  if (idsInp) {
    idsInp.value = s.reactive_led_ids || String(s.reactive_led_id ?? "0, 10");
  }
  const perDev = document.getElementById("palette-per-device");
  if (perDev) perDev.checked = Boolean(s.per_device_leds);
  const stickInp = document.getElementById("palette-stick-ids");
  if (stickInp) stickInp.value = s.stick_led_ids || "10";
  const thrInp = document.getElementById("palette-throttle-ids");
  if (thrInp) thrInp.value = s.throttle_led_ids || "0, 2";
  const dialSync = document.getElementById("palette-dial-led-sync");
  if (dialSync) dialSync.checked = s.stecs_dial_led_sync !== false;
  const dialId = document.getElementById("palette-dial-led-id");
  if (dialId) dialId.value = String(s.stecs_dial_led_id ?? 2);
  _updatePerDeviceRowVisibility();
  setLedTab("core");
  document.getElementById("led-palette-dialog").showModal();
}

document.querySelectorAll("[data-led-tab]").forEach(btn => {
  btn.addEventListener("click", () => setLedTab(btn.dataset.ledTab || "core"));
});
document.getElementById("btn-led-mode-reactive")?.addEventListener("click", () => {
  syncLedMasterMode("reactive");
  const st = document.getElementById("led-palette-preview-out");
  if (st) st.textContent = "Custom / Reactive selected — adjust colors below and click Apply.";
});

document.getElementById("palette-per-device")?.addEventListener("change", _updatePerDeviceRowVisibility);
document.getElementById("btn-menu-led-palette").addEventListener("click", openLedPaletteModal);
document.getElementById("btn-led-palette").addEventListener("click", openLedPaletteModal);
document.querySelectorAll(".palette-ids-chip").forEach(btn => {
  btn.addEventListener("click", () => {
    const idsInp = document.getElementById("palette-led-ids");
    if (idsInp) idsInp.value = btn.dataset.ledIds || "0, 10";
  });
});
document.getElementById("btn-palette-all-off")?.addEventListener("click", async () => {
  syncLedMasterMode("stealth");
  const st = document.getElementById("led-palette-preview-out");
  try {
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "off", led_ids: "0, 1, 2, 10, 11" }),
    });
    const d = await res.json();
    st.textContent = d.devices_updated > 0
      ? `All LEDs muted on ${d.devices_updated} controller(s) — click Apply to save.`
      : "Sent LED Off (0 controllers detected).";
    showToast(d.devices_updated > 0 ? `Muted LEDs on ${d.devices_updated} controller(s).` : "Sent RAM LED Off (0 controllers detected).");
  } catch (e) {
    st.textContent = "All Off failed: " + e.message;
  }
});
document.getElementById("btn-palette-restore-idle")?.addEventListener("click", async () => {
  const st = document.getElementById("led-palette-preview-out");
  const ledIdsRaw = (document.getElementById("palette-led-ids")?.value || "0, 10").trim();
  const idleRule = ledPaletteDraft.idle || DEFAULT_LED_PALETTE.idle;
  try {
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "set",
        led_ids: ledIdsRaw,
        rgb: idleRule.rgb,
        rgb2: idleRule.rgb2 || [0, 0, 0],
        color_mode: idleRule.color_mode || "color1",
        mode: idleRule.mode,
      }),
    });
    const d = await res.json();
    st.textContent = `[IDLE · ${d.devices_updated} device(s)] LEDs=[${(d.led_ids || []).join(",")}] CRC=${d.crc_hex}`;
    showToast(d.devices_updated > 0 ? `Restored Idle LEDs on ${d.devices_updated} controller(s)!` : "Previewed Idle LEDs (0 controllers detected).");
  } catch (e) {
    st.textContent = "Restore failed: " + e.message;
  }
});
document.getElementById("btn-palette-factory-restore")?.addEventListener("click", async () => {
  syncLedMasterMode("default");
  const st = document.getElementById("led-palette-preview-out");
  st.textContent = "Restoring factory NVRAM LEDs in RAM (read-only)…";
  try {
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "factory_restore" }),
    });
    const d = await res.json();
    st.textContent = (d.devices_updated || 0) > 0
      ? `Restored factory LEDs on ${d.devices_updated} controller(s) — click Apply to save.`
      : "No VKB controllers updated.";
    showToast((d.devices_updated || 0) > 0 ? `Restored factory LEDs on ${d.devices_updated} controller(s).` : "No VKB controllers updated.");
  } catch (e) {
    st.textContent = "Factory restore failed: " + e.message;
  }
});
document.getElementById("btn-palette-import-factory")?.addEventListener("click", async () => {
  const st = document.getElementById("led-palette-preview-out");
  st.textContent = "Reading NVRAM LED table (+0x3B8, read-only) to import factory colors…";
  try {
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "import_factory_palette" }),
    });
    const d = await res.json();
    const patch = d.palette_patch || {};
    const keys = Object.keys(patch);
    for (const [k, v] of Object.entries(patch)) {
      ledPaletteDraft[k] = JSON.parse(JSON.stringify(v));
    }
    renderLedPaletteModal();
    if (keys.length) {
      st.textContent = `[IMPORTED FROM NVRAM · ${d.devices_read || 0} device(s)] Loaded ${keys.length} state(s): ${keys.join(", ")} (click Apply Palette to save)`;
      showToast(`Imported ${keys.length} factory LED state(s) from NVRAM!`);
    } else {
      st.textContent = `[IMPORT · ${d.devices_read || 0} device(s)] No factory LED rules found on connected controllers.`;
      showToast("No factory LED rules found (0 controllers read).", true);
    }
  } catch (e) {
    st.textContent = "Factory import failed: " + e.message;
  }
});

async function runLedScannerBlink(targetId) {
  const idInp = document.getElementById("palette-scan-id");
  const roleSel = document.getElementById("palette-scan-role");
  const st = document.getElementById("led-palette-preview-out");
  const ledId = Math.max(0, Math.min(31, Number(targetId) || 0));
  if (idInp) idInp.value = String(ledId);
  const role = (roleSel && roleSel.value) || "all";
  try {
    if (lastScannedLedId !== null && lastScannedLedId !== ledId) {
      await fetch("/api/leds/live", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "off", led_ids: String(lastScannedLedId), device_role: role }),
      });
    }
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "set",
        led_ids: String(ledId),
        rgb: [7, 0, 7],
        rgb2: [7, 7, 7],
        color_mode: "color1_alt_2",
        mode: "fast_blink",
        device_role: role,
      }),
    });
    const d = await res.json();
    lastScannedLedId = ledId;
    st.textContent = `[SCAN · ${role.toUpperCase()} · ${d.devices_updated} device(s)] Blinking LED #${ledId} (Magenta ↔ White) | CRC=${d.crc_hex}`;
  } catch (e) {
    st.textContent = "LED scan failed: " + e.message;
  }
}

document.getElementById("btn-led-scan-prev")?.addEventListener("click", () => {
  const cur = Number(document.getElementById("palette-scan-id")?.value || 0);
  runLedScannerBlink((cur + 31) % 32);
});
document.getElementById("btn-led-scan-next")?.addEventListener("click", () => {
  const cur = Number(document.getElementById("palette-scan-id")?.value || 0);
  runLedScannerBlink((cur + 1) % 32);
});
document.getElementById("btn-led-scan-blink")?.addEventListener("click", () => {
  const cur = Number(document.getElementById("palette-scan-id")?.value || 0);
  runLedScannerBlink(cur);
});
document.getElementById("led-palette-reset").addEventListener("click", () => {
  ledPaletteDraft = {};
  renderLedPaletteModal();
});
document.getElementById("led-palette-cancel").addEventListener("click", () => {
  document.getElementById("led-palette-dialog").close();
});
document.getElementById("led-palette-save").addEventListener("click", () => {
  cfg.reactive_led_palette = JSON.parse(JSON.stringify(ledPaletteDraft));
  cfg.settings ||= {};
  cfg.settings.reactive_leds = ledMasterMode === "reactive";
  cfg.settings.led_stealth_off = ledMasterMode === "stealth";
  const optRx = document.getElementById("opt-reactive-leds");
  if (optRx) optRx.checked = cfg.settings.reactive_leds;
  const optSt = document.getElementById("opt-led-stealth");
  if (optSt) optSt.checked = cfg.settings.led_stealth_off;
  if (typeof syncBarStealthBtn === "function") syncBarStealthBtn();
  const idsInp = document.getElementById("palette-led-ids");
  if (idsInp && idsInp.value.trim()) {
    cfg.settings.reactive_led_ids = idsInp.value.trim();
    const firstNum = parseInt(cfg.settings.reactive_led_ids.split(/[\s,;]+/)[0], 10);
    if (Number.isFinite(firstNum)) cfg.settings.reactive_led_id = Math.max(0, Math.min(127, firstNum));
    const tunInp = document.getElementById("opt-reactive-led-ids");
    if (tunInp) tunInp.value = cfg.settings.reactive_led_ids;
  }
  const perDev = document.getElementById("palette-per-device");
  if (perDev) cfg.settings.per_device_leds = Boolean(perDev.checked);
  const stickInp = document.getElementById("palette-stick-ids");
  if (stickInp && stickInp.value.trim()) cfg.settings.stick_led_ids = stickInp.value.trim();
  const thrInp = document.getElementById("palette-throttle-ids");
  if (thrInp && thrInp.value.trim()) cfg.settings.throttle_led_ids = thrInp.value.trim();
  const dialSync = document.getElementById("palette-dial-led-sync");
  if (dialSync) cfg.settings.stecs_dial_led_sync = Boolean(dialSync.checked);
  const dialId = document.getElementById("palette-dial-led-id");
  if (dialId) cfg.settings.stecs_dial_led_id = Math.max(0, Math.min(31, Number(dialId.value) || 2));
  setDirty(true);
  document.getElementById("led-palette-dialog").close();
  showToast("Applied Reactive LED Palette — Save & Apply to persist.");
});

// ---------------------------------------------------------------------------
// Profile Diff Viewer
// ---------------------------------------------------------------------------
async function runProfileDiff() {
  const left = document.getElementById("diff-left").value;
  const right = document.getElementById("diff-right").value;
  const sum = document.getElementById("diff-summary");
  const rowsHost = document.getElementById("profile-diff-rows");
  sum.textContent = "Comparing…";
  rowsHost.textContent = "";
  try {
    const res = await fetch("/api/profiles/diff", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ left, right, current_config: cfg }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || `HTTP ${res.status}`);
    sum.textContent = d.identical ? "Profiles are identical (0 differences)." : `${d.change_count} difference(s) found.`;
    for (const ch of d.changes || []) {
      const r = document.createElement("div");
      r.style.cssText = "display:grid;grid-template-columns:180px 1fr 1fr;gap:8px;padding:6px 8px;border:1px solid var(--border);border-radius:6px;background:var(--panel);font:11.5px/1.35 var(--mono);";
      const k = document.createElement("span");
      k.style.color = "var(--accent)";
      k.textContent = `${ch.section}.${ch.key}`;
      const b = document.createElement("span");
      b.style.color = "#f85149";
      b.textContent = ch.before === undefined || ch.before === null ? "—" : (typeof ch.before === "object" ? JSON.stringify(ch.before) : String(ch.before));
      const a = document.createElement("span");
      a.style.color = "#3fb97a";
      a.textContent = ch.after === undefined || ch.after === null ? "—" : (typeof ch.after === "object" ? JSON.stringify(ch.after) : String(ch.after));
      r.append(k, b, a);
      rowsHost.appendChild(r);
    }
  } catch (e) {
    sum.textContent = "Diff error: " + e.message;
  }
}

async function openProfileDiffModal() {
  closeToolsPopover();
  const names = await refreshProfiles();
  for (const [id, defVal] of [["diff-left", "__saved__"], ["diff-right", "__active__"]]) {
    const sel = document.getElementById(id);
    sel.textContent = "";
    for (const [val, lbl] of [["__saved__", "Saved Active Config"], ["__active__", "Current Unsaved Edits"], ...names.map(n => [n, `Profile: ${n}`])]) {
      const o = document.createElement("option");
      o.value = val; o.textContent = lbl;
      sel.appendChild(o);
    }
    sel.value = defVal;
  }
  document.getElementById("profile-diff-dialog").showModal();
  runProfileDiff();
}

document.getElementById("btn-profile-diff").addEventListener("click", openProfileDiffModal);
document.getElementById("btn-run-profile-diff").addEventListener("click", runProfileDiff);
document.getElementById("profile-diff-close").addEventListener("click", () => {
  document.getElementById("profile-diff-dialog").close();
});

// ---------------------------------------------------------------------------
// Axis-to-Button Bands & Button-to-Axis Ramps
// ---------------------------------------------------------------------------
let axisBandsDraft = [];

function renderAxisBandsModal() {
  const host = document.getElementById("axis-bands-list");
  host.textContent = "";
  if (!axisBandsDraft.length) {
    const emp = document.createElement("div");
    emp.style.cssText = "font-size:12px;color:var(--muted);padding:4px 0;";
    emp.textContent = "No Axis-to-Button bands configured yet. Click + Add Band above.";
    host.appendChild(emp);
    return;
  }
  axisBandsDraft.forEach((b, idx) => {
    const row = document.createElement("div");
    row.style.cssText = "display:grid;grid-template-columns:86px 96px 66px 66px 1fr auto;gap:6px;align-items:center;";
    const sSel = document.createElement("select"); sSel.className = "dlg-select"; sSel.style.marginBottom = "0";
    for (const sv of ["stick", "throttle", "aux"]) {
      const o = document.createElement("option"); o.value = sv; o.textContent = sv;
      sSel.appendChild(o);
    }
    sSel.value = b.side || "throttle";
    sSel.addEventListener("change", () => { b.side = sSel.value; });
    const axSel = document.createElement("select"); axSel.className = "dlg-select"; axSel.style.marginBottom = "0";
    for (const av of ["ABS_X", "ABS_Y", "ABS_Z", "ABS_RX", "ABS_RY", "ABS_RZ"]) {
      const o = document.createElement("option"); o.value = av; o.textContent = av;
      axSel.appendChild(o);
    }
    axSel.value = b.axis || "ABS_Z";
    axSel.addEventListener("change", () => { b.axis = axSel.value; });
    const loInp = document.createElement("input"); loInp.type = "number"; loInp.step = "0.05"; loInp.min = "0"; loInp.max = "1";
    loInp.className = "dlg-input"; loInp.style.marginBottom = "0"; loInp.value = String(b.min ?? 0.0);
    loInp.addEventListener("change", () => { b.min = Math.max(0, Math.min(1, parseFloat(loInp.value) || 0)); });
    const hiInp = document.createElement("input"); hiInp.type = "number"; hiInp.step = "0.05"; hiInp.min = "0"; hiInp.max = "1";
    hiInp.className = "dlg-input"; hiInp.style.marginBottom = "0"; hiInp.value = String(b.max ?? 0.3);
    hiInp.addEventListener("change", () => { b.max = Math.max(0, Math.min(1, parseFloat(hiInp.value) || 0)); });
    const actSel = document.createElement("select"); actSel.className = "dlg-select"; actSel.style.marginBottom = "0";
    populateActionSelect(actSel, b.action || "KB_F");
    actSel.addEventListener("change", () => { b.action = actSel.value; });
    const del = document.createElement("button"); del.type = "button"; del.className = "small danger-text"; del.textContent = "×";
    del.addEventListener("click", () => { axisBandsDraft.splice(idx, 1); renderAxisBandsModal(); });
    row.append(sSel, axSel, loInp, hiInp, actSel, del);
    host.appendChild(row);
  });
}

function openAxisBandsModal() {
  closeToolsPopover();
  axisBandsDraft = JSON.parse(JSON.stringify(cfg.axis_bands || []));
  const ramps = Array.isArray(cfg.button_ramps) ? cfg.button_ramps : [];
  const r1 = ramps.find(r => r && r.id === 1) || { target_axis: "AUX_SLIDER", rate: 0.45, default_val: 0.5 };
  const r2 = ramps.find(r => r && r.id === 2) || { target_axis: "RY", rate: 0.45, default_val: 0.5 };
  document.getElementById("ramp-1-target").value = r1.target_axis || "AUX_SLIDER";
  document.getElementById("ramp-1-rate").value = String(r1.rate ?? 0.45);
  document.getElementById("ramp-1-default").value = String(r1.default_val ?? 0.5);
  document.getElementById("ramp-2-target").value = r2.target_axis || "RY";
  document.getElementById("ramp-2-rate").value = String(r2.rate ?? 0.45);
  document.getElementById("ramp-2-default").value = String(r2.default_val ?? 0.5);
  renderAxisBandsModal();
  document.getElementById("axis-bands-dialog").showModal();
}

document.getElementById("btn-axis-bands").addEventListener("click", openAxisBandsModal);
document.getElementById("btn-axis-band-add").addEventListener("click", () => {
  axisBandsDraft.push({ side: "stick", axis: "ABS_Z", min: 0.70, max: 1.0, action: "KB_F", enabled: true });
  renderAxisBandsModal();
});
document.getElementById("axis-bands-cancel").addEventListener("click", () => {
  document.getElementById("axis-bands-dialog").close();
});
document.getElementById("axis-bands-save").addEventListener("click", () => {
  cfg.axis_bands = JSON.parse(JSON.stringify(axisBandsDraft));
  cfg.button_ramps = [
    {
      id: 1,
      name: "Aux Slider Ramp",
      target_axis: document.getElementById("ramp-1-target").value,
      rate: Math.max(0.05, Math.min(2.0, parseFloat(document.getElementById("ramp-1-rate").value) || 0.45)),
      default_val: Math.max(0, Math.min(1, parseFloat(document.getElementById("ramp-1-default").value) || 0.5)),
    },
    {
      id: 2,
      name: "Camera / Zoom Ramp",
      target_axis: document.getElementById("ramp-2-target").value,
      rate: Math.max(0.05, Math.min(2.0, parseFloat(document.getElementById("ramp-2-rate").value) || 0.45)),
      default_val: Math.max(0, Math.min(1, parseFloat(document.getElementById("ramp-2-default").value) || 0.5)),
    },
  ];
  setDirty(true);
  document.getElementById("axis-bands-dialog").close();
  showToast("Applied Axis Bands & Button Ramps — Save & Apply to activate.");
});

// ---------------------------------------------------------------------------
// Custom Audio Cues Modal
// ---------------------------------------------------------------------------
const CUE_EVENTS = ["detent", "dial", "shift_on", "shift_off", "pause", "resume", "ministick", "trim"];
let customCuesDraft = {};

function openAudioCuesModal() {
  customCuesDraft = { ...((cfg.settings && cfg.settings.custom_audio_cues) || {}) };
  const host = document.getElementById("audio-cues-rows");
  host.textContent = "";
  for (const kind of CUE_EVENTS) {
    const row = document.createElement("div");
    row.style.cssText = "display:grid;grid-template-columns:110px 1fr auto;gap:8px;align-items:center;";
    const lbl = document.createElement("span");
    lbl.style.cssText = "font:600 12px var(--mono);color:var(--text);";
    lbl.textContent = kind;
    const inp = document.createElement("input");
    inp.type = "text"; inp.className = "dlg-input"; inp.style.marginBottom = "0";
    inp.placeholder = "(built-in theme synth) or /path/to/sound.wav";
    inp.value = customCuesDraft[kind] || "";
    inp.addEventListener("input", () => { customCuesDraft[kind] = inp.value.trim(); });
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "small"; btn.textContent = "Test";
    btn.addEventListener("click", async () => {
      const st = document.getElementById("audio-cues-status");
      try {
        const res = await fetch("/api/audio/test", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ kind, theme: (cfg.settings && cfg.settings.audio_theme) || "fighter", custom_path: inp.value.trim() }),
        });
        const d = await res.json();
        st.textContent = d.ok ? `[TESTED · ${kind}] ${d.path}` : `Error: ${d.error}`;
      } catch (e) {
        st.textContent = "Audio test failed: " + e.message;
      }
    });
    row.append(lbl, inp, btn);
    host.appendChild(row);
  }
  document.getElementById("audio-cues-dialog").showModal();
}

document.getElementById("btn-audio-cues").addEventListener("click", openAudioCuesModal);
document.getElementById("audio-cues-cancel").addEventListener("click", () => {
  document.getElementById("audio-cues-dialog").close();
});
document.getElementById("audio-cues-save").addEventListener("click", () => {
  cfg.settings ||= {};
  const cleaned = {};
  for (const [k, v] of Object.entries(customCuesDraft)) {
    if (v) cleaned[k] = v;
  }
  cfg.settings.custom_audio_cues = cleaned;
  setDirty(true);
  document.getElementById("audio-cues-dialog").close();
  showToast("Applied Audio Cues — Save & Apply to activate.");
});

// ---------------------------------------------------------------------------
// 1-Click Linux Desktop Setup, Headless CLI Helper & Self-Updater
// ---------------------------------------------------------------------------
let setupCliPrefix = "VKB-FlightDeck-x86_64.AppImage";
let bridgeServiceInstalled = false;

function updateSetupCliCommands() {
  const prof = document.getElementById("setup-cli-profile")?.value || "my-profile";
  const ledSpec = document.getElementById("setup-cli-leds-mode")?.value || "off";
  const swEl = document.getElementById("setup-cli-switch-cmd");
  const stEl = document.getElementById("setup-cli-status-cmd");
  const ldEl = document.getElementById("setup-cli-leds-cmd");
  if (swEl) swEl.value = `${setupCliPrefix} --switch-profile "${prof}"`;
  if (stEl) stEl.value = `${setupCliPrefix} --status --json`;
  if (ldEl) ldEl.value = `${setupCliPrefix} --leds "${ledSpec}"`;
}

async function refreshSetupStatus() {
  const list = document.getElementById("setup-status-list");
  list.textContent = "Checking local setup…";
  try {
    const [res, profNames] = await Promise.all([fetch("/api/setup/status"), refreshProfiles()]);
    const d = await res.json();
    document.getElementById("setup-version-badge").textContent = `v${d.version} (build ${d.build_id})`;
    document.getElementById("setup-udev-cmd").value = d.udev_command || "";
    setupCliPrefix = d.cli_prefix || 'python3 "vkb-ac8-configurator.py"';
    const cliSel = document.getElementById("setup-cli-profile");
    if (cliSel) {
      const prev = cliSel.value;
      cliSel.textContent = "";
      const listNames = (profNames && profNames.length) ? profNames : ["my-profile"];
      for (const n of listNames) {
        const o = document.createElement("option");
        o.value = n; o.textContent = n;
        cliSel.appendChild(o);
      }
      if (listNames.includes(prev)) cliSel.value = prev;
    }
    updateSetupCliCommands();
    bridgeServiceInstalled = Boolean(d.bridge_service_installed);
    const svcBtn = document.getElementById("btn-toggle-bridge-service");
    if (svcBtn) {
      svcBtn.textContent = bridgeServiceInstalled ? "Disable Headless Bridge Service" : "Enable Headless Bridge Service";
    }
    const rows = [
      ["Desktop Launcher (.desktop)", d.desktop_installed, d.desktop_path],
      ["System Tray Autostart (XDG)", d.tray_autostart_installed, d.autostart_path],
      ["Headless Bridge Service (systemd --user)", d.bridge_service_installed, d.bridge_service_path || "~/.config/systemd/user/vkb-flightdeck-bridge.service"],
      ["App Icon (256×256)", d.icon_installed, "hicolor/256x256/apps"],
      ["/dev/uinput Writable", d.uinput_ok, "Xbox / Keyboard / Mouse"],
      ["/dev/uhid Writable", d.uhid_ok, "T.Flight Hotas 4"],
      ["udev Rule (70-vkb-flightdeck.rules)", d.udev_installed, "Non-root hidraw access"],
    ];
    list.textContent = "";
    for (const [label, ok, detail] of rows) {
      const r = document.createElement("div");
      r.style.cssText = "display:grid;grid-template-columns:46px 1fr;gap:8px;align-items:center;padding:5px 8px;border:1px solid var(--border);border-radius:6px;background:var(--card);";
      const b = document.createElement("span");
      b.textContent = ok ? "OK" : "TODO";
      b.style.cssText = `font:700 10.5px var(--mono);color:${ok ? "#3fb97a" : "#e3b341"};`;
      const txt = document.createElement("div");
      txt.innerHTML = "";
      const s = document.createElement("strong");
      s.textContent = label + " ";
      const m = document.createElement("span");
      m.style.cssText = "color:var(--muted);font-size:11px;";
      m.textContent = detail || "";
      txt.append(s, m);
      r.append(b, txt);
      list.appendChild(r);
    }
  } catch (e) {
    list.textContent = "Failed to load setup status: " + e.message;
  }
}

function openSetupModal() {
  closeToolsPopover();
  document.getElementById("setup-dialog").showModal();
  refreshSetupStatus();
}

document.getElementById("btn-setup-updates").addEventListener("click", openSetupModal);
document.getElementById("btn-menu-migration")?.addEventListener("click", openSetupModal);

async function exportFullMigrationZip() {
  const st = document.getElementById("mig-status");
  if (st) st.textContent = "Packaging full configuration backup (.zip)…";
  try {
    const res = await fetch("/api/migration/export");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const cd = res.headers.get("Content-Disposition") || "";
    const m = cd.match(/filename="([^"]+)"/);
    const fname = m ? m[1] : "vkb-flightdeck-migration.zip";
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = fname;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    if (st) st.textContent = `Exported ${fname} (${Math.round(blob.size / 1024)} KiB).`;
    showToast("Exported Full Machine Backup (.zip)!");
  } catch (e) {
    if (st) st.textContent = "Backup export failed: " + e.message;
    showToast("Backup export failed: " + e.message, true);
  }
}

document.getElementById("btn-mig-export")?.addEventListener("click", exportFullMigrationZip);
document.getElementById("btn-mig-import")?.addEventListener("click", () => {
  document.getElementById("mig-import-file")?.click();
});
document.getElementById("mig-import-file")?.addEventListener("change", async (e) => {
  const file = e.target.files && e.target.files[0];
  e.target.value = "";
  if (!file) return;
  const st = document.getElementById("mig-status");
  const ok = await showModal({
    title: "Restore Full Machine Backup",
    message: `Restore "${file.name}"? Your current active config will be snapshotted first, and saved profiles/snapshots from the archive will be imported.`,
    okLabel: "Restore Backup",
  });
  if (!ok) return;
  if (st) st.textContent = "Validating and restoring archive…";
  try {
    const buf = new Uint8Array(await file.arrayBuffer());
    let bin = "";
    const chunk = 0x8000;
    for (let i = 0; i < buf.length; i += chunk) {
      bin += String.fromCharCode(...buf.subarray(i, i + chunk));
    }
    const zip_b64 = btoa(bin);
    const res = await fetch("/api/migration/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ zip_b64, overwrite_profiles: true, include_snapshots: true }),
    });
    const d = await res.json();
    if (!res.ok || !d.ok) throw new Error(d.error || `HTTP ${res.status}`);
    if (d.config) {
      cfg = d.config;
      setDirty(false);
    }
    await refreshProfiles();
    renderAll();
    refreshSetupStatus();
    const summary = `Restored active=${d.restored_active ? "yes" : "no"}, ${(d.imported_profiles || []).length} profile(s), ${d.imported_snapshots || 0} snapshot(s).`;
    if (st) st.textContent = summary;
    showToast("Full Machine Backup restored!");
  } catch (err) {
    if (st) st.textContent = "Restore failed: " + err.message;
    showToast("Restore failed: " + err.message, true);
  }
});
document.getElementById("setup-cli-profile")?.addEventListener("change", updateSetupCliCommands);
document.getElementById("setup-cli-leds-mode")?.addEventListener("change", updateSetupCliCommands);
document.getElementById("btn-copy-cli-leds")?.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("setup-cli-leds-cmd").value || "");
    showToast("Copied --leds CLI command!");
  } catch {
    showToast("Copy failed — select command manually.", true);
  }
});
document.getElementById("btn-copy-cli-switch")?.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("setup-cli-switch-cmd").value || "");
    showToast("Copied --switch-profile command!");
  } catch {
    showToast("Copy failed — select command manually.", true);
  }
});
document.getElementById("btn-copy-cli-status")?.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("setup-cli-status-cmd").value || "");
    showToast("Copied --status --json command!");
  } catch {
    showToast("Copy failed — select command manually.", true);
  }
});
document.getElementById("btn-check-updates").addEventListener("click", async () => {
  const out = document.getElementById("update-status-out");
  out.textContent = "Checking GitHub Releases…";
  try {
    const res = await fetch("/api/update-check");
    const d = await res.json();
    if (!d.ok) {
      out.textContent = `Could not reach GitHub Releases: ${d.error}`;
      return;
    }
    if (d.update_available) {
      out.textContent = `Update available: ${d.latest_tag} (you have v${d.current_version}). Visit ${d.release_url}`;
    } else {
      out.textContent = `Up to date — running v${d.current_version} (latest: ${d.latest_tag}).`;
    }
  } catch (e) {
    out.textContent = "Update check failed: " + e.message;
  }
});
document.getElementById("btn-update-dryrun")?.addEventListener("click", async () => {
  const out = document.getElementById("update-status-out");
  out.textContent = "Previewing AppImage self-update (dry run)…";
  try {
    const res = await fetch("/api/update-apply", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dry_run: true }),
    });
    const d = await res.json();
    if (!res.ok || !d.ok) throw new Error(d.error || `HTTP ${res.status}`);
    out.textContent = `[DRY RUN] Latest: ${d.latest_tag} (${d.update_available ? "UPDATE AVAILABLE" : "up to date"}) → ${d.dest_path} (SHA-256 verified from ${d.sha_url})`;
  } catch (e) {
    out.textContent = "Preview failed: " + e.message;
  }
});
document.getElementById("btn-update-apply")?.addEventListener("click", async () => {
  const out = document.getElementById("update-status-out");
  const ok = await showModal({
    title: "Download & Update AppImage",
    message: "Download the latest VKB-FlightDeck-x86_64.AppImage from GitHub Releases, verify its SHA-256 checksum, and atomically replace your AppImage?",
    okLabel: "Download & Verify",
  });
  if (!ok) return;
  out.textContent = "Downloading & verifying SHA-256 checksum…";
  try {
    const res = await fetch("/api/update-apply", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dry_run: false }),
    });
    const d = await res.json();
    if (!res.ok || !d.ok) throw new Error(d.error || `HTTP ${res.status}`);
    out.textContent = `Updated ${d.dest_path} (SHA-256 ${String(d.sha256 || "").slice(0, 16)}…, ${Math.round((d.bytes || 0) / 1024)} KiB). Relaunch FlightDeck to run the new build.`;
    showToast("AppImage updated & SHA-256 verified!");
  } catch (e) {
    out.textContent = "Self-update failed: " + e.message;
    showToast("Self-update failed: " + e.message, true);
  }
});
document.getElementById("btn-toggle-bridge-service")?.addEventListener("click", async () => {
  const enable = !bridgeServiceInstalled;
  try {
    const res = await fetch("/api/setup/bridge-service", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enable }),
    });
    const d = await res.json();
    if (!res.ok || !d.ok) throw new Error(d.error || `HTTP ${res.status}`);
    showToast(enable ? "Enabled headless systemd --user bridge service!" : "Disabled headless bridge service.");
    refreshSetupStatus();
  } catch (e) {
    showToast("Bridge service update failed: " + e.message, true);
  }
});
document.getElementById("btn-install-desktop").addEventListener("click", async () => {
  try {
    const res = await fetch("/api/setup/install", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tray_autostart: true }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || `HTTP ${res.status}`);
    showToast("Installed desktop launcher & KDE tray autostart!");
    refreshSetupStatus();
  } catch (e) {
    showToast("Install failed: " + e.message, true);
  }
});
document.getElementById("btn-copy-udev-cmd").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("setup-udev-cmd").value || "");
    showToast("Copied sudo udev rules command!");
  } catch {
    showToast("Copy failed — select command manually.", true);
  }
});
document.getElementById("setup-close").addEventListener("click", () => {
  document.getElementById("setup-dialog").close();
});

document.getElementById("btn-pause").addEventListener("click", async () => {
  closeToolsPopover();
  const res = await fetch("/api/pause", { method: "POST" });
  const d = await res.json();
  updatePauseBtn(d.paused);
  showToast(d.paused ? "Virtual Pad Paused" : "Virtual Pad Resumed", d.paused);
});
// ---------------------------------------------------------------------------
// Community Profile Library Browser
// ---------------------------------------------------------------------------
let libCategories = ["All"];
let libProfiles = [];
let libActiveCategory = "All";
let libSelectedId = "";
let libSelectedPayload = null;

function renderLibraryCategories() {
  const host = document.getElementById("lib-cat-bar");
  if (!host) return;
  host.textContent = "";
  for (const cat of libCategories) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "small" + (cat === libActiveCategory ? " primary" : "");
    btn.textContent = cat;
    btn.addEventListener("click", () => {
      libActiveCategory = cat;
      renderLibraryCategories();
      fetchLibraryProfiles();
    });
    host.appendChild(btn);
  }
}

function renderLibraryCards() {
  const host = document.getElementById("lib-cards");
  if (!host) return;
  host.textContent = "";
  if (!libProfiles.length) {
    const empty = document.createElement("div");
    empty.style.cssText = "padding:14px;border:1px dashed var(--border);border-radius:8px;color:var(--muted);font-size:12px;";
    empty.textContent = "No matching profiles found.";
    host.appendChild(empty);
    return;
  }
  for (const p of libProfiles) {
    const btn = document.createElement("button");
    btn.type = "button";
    const active = p.id === libSelectedId;
    btn.style.cssText =
      `text-align:left;display:grid;gap:4px;padding:9px 11px;border-radius:8px;cursor:pointer;` +
      `border:1px solid ${active ? "var(--accent)" : "var(--border)"};` +
      `background:${active ? "rgba(77,157,224,0.14)" : "var(--card)"};color:var(--text);`;
    const title = document.createElement("div");
    title.style.cssText = "font-size:12.5px;font-weight:700;line-height:1.25;";
    title.textContent = p.name;
    const meta = document.createElement("div");
    meta.style.cssText = "display:flex;flex-wrap:wrap;gap:5px;font:600 10.5px var(--mono);color:var(--muted);";
    meta.textContent = `${p.category} · ${String(p.output_mode || "").toUpperCase()} · ${p.hardware}`;
    btn.append(title, meta);
    btn.addEventListener("click", () => selectLibraryProfile(p.id));
    host.appendChild(btn);
  }
}

function renderLibraryDetail(entry, payload) {
  const host = document.getElementById("lib-detail");
  if (!host) return;
  host.textContent = "";
  if (!entry) {
    const empty = document.createElement("div");
    empty.style.cssText = "color:var(--muted);font-size:12.5px;";
    empty.textContent = "Select a profile on the left to preview its bindings, curves, detents, and actions.";
    host.appendChild(empty);
    return;
  }

  const h2 = document.createElement("div");
  h2.style.cssText = "font-size:15px;font-weight:700;color:var(--text);";
  h2.textContent = entry.name;

  const badges = document.createElement("div");
  badges.style.cssText = "display:flex;flex-wrap:wrap;gap:6px;";
  for (const [txt, cls] of [
    [entry.category, "pill on"],
    [String(entry.output_mode || "").toUpperCase(), "pill"],
    [entry.hardware, "pill"],
  ]) {
    const sp = document.createElement("span");
    sp.className = cls;
    sp.textContent = txt;
    badges.appendChild(sp);
  }

  const desc = document.createElement("div");
  desc.style.cssText = "font-size:12.5px;line-height:1.45;color:var(--muted);";
  desc.textContent = entry.description || "";

  const hlWrap = document.createElement("div");
  const hlTitle = document.createElement("div");
  hlTitle.style.cssText = "font:700 10.5px var(--mono);color:var(--accent);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px;";
  hlTitle.textContent = "Highlights";
  const ul = document.createElement("ul");
  ul.style.cssText = "margin:0;padding-left:18px;display:grid;gap:3px;font-size:12px;color:var(--text);";
  for (const h of entry.highlights || []) {
    const li = document.createElement("li");
    li.textContent = h;
    ul.appendChild(li);
  }
  hlWrap.append(hlTitle, ul);

  const stats = entry.stats || {};
  const statsBox = document.createElement("div");
  statsBox.style.cssText = "display:grid;grid-template-columns:repeat(4,1fr);gap:6px;";
  for (const [lbl, val] of [
    ["Stick Btns", stats.stick_buttons ?? 0],
    ["Throttle Btns", stats.throttle_buttons ?? 0],
    ["Detents", stats.detents ?? 0],
    ["Curves", stats.curves ?? 0],
  ]) {
    const c = document.createElement("div");
    c.style.cssText = "padding:6px 8px;border:1px solid var(--border);border-radius:6px;background:var(--card);text-align:center;";
    const v = document.createElement("div");
    v.style.cssText = "font:700 14px var(--mono);color:var(--accent);";
    v.textContent = String(val);
    const l = document.createElement("div");
    l.style.cssText = "font:600 10px var(--mono);color:var(--muted);";
    l.textContent = lbl;
    c.append(v, l);
    statsBox.appendChild(c);
  }

  const actions = document.createElement("div");
  actions.style.cssText = "display:flex;flex-wrap:wrap;gap:6px;margin-top:auto;padding-top:6px;border-top:1px solid var(--border);";
  const btnLoad = document.createElement("button");
  btnLoad.id = "btn-lib-load";
  btnLoad.type = "button";
  btnLoad.className = "small primary";
  btnLoad.textContent = "Load into Editor";
  btnLoad.addEventListener("click", async () => {
    try {
      const data = payload || await (await fetch("/api/library/item?id=" + encodeURIComponent(entry.id))).json();
      if (!data.config) throw new Error(data.error || "Missing profile config");
      cfg = data.config;
      setDirty(true);
      renderAll();
      document.getElementById("profile-library-dialog").close();
      showToast(`Loaded "${entry.name}" — click Save & Apply to activate.`);
    } catch (e) {
      showToast("Load failed: " + e.message, true);
    }
  });

  const btnSave = document.createElement("button");
  btnSave.id = "btn-lib-save-profile";
  btnSave.type = "button";
  btnSave.className = "small";
  btnSave.textContent = "Save to My Profiles…";
  btnSave.addEventListener("click", async () => {
    try {
      const res = await fetch("/api/library/install", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: entry.id, apply_active: false, save_as: entry.id }),
      });
      const d = await res.json();
      if (!res.ok) throw new Error(d.error || `HTTP ${res.status}`);
      await refreshProfiles();
      showToast(`Saved "${d.saved_name || entry.id}" to My Profiles (ready for Mode Dial)!`);
    } catch (e) {
      showToast("Save failed: " + e.message, true);
    }
  });

  const btnShare = document.createElement("button");
  btnShare.id = "btn-lib-copy-share";
  btnShare.type = "button";
  btnShare.className = "small";
  btnShare.textContent = "Copy VKB1 Share Code";
  btnShare.addEventListener("click", async () => {
    try {
      const data = payload || await (await fetch("/api/library/item?id=" + encodeURIComponent(entry.id))).json();
      await navigator.clipboard.writeText(data.share_code || "");
      showToast(`Copied VKB1 share code for ${entry.id}!`);
    } catch {
      showToast("Copy failed — clipboard unavailable.", true);
    }
  });

  actions.append(btnLoad, btnSave, btnShare);
  const diffHost = document.createElement("div");
  diffHost.id = "lib-diff-wrap";
  diffHost.style.cssText = "display:grid;gap:4px;max-height:150px;overflow-y:auto;";
  if (payload && payload.diff) {
    renderInlineDiff(diffHost, payload.diff, "Matches your current saved config.");
  }
  host.append(h2, badges, desc, hlWrap, statsBox, diffHost, actions);
}

async function selectLibraryProfile(id) {
  libSelectedId = id;
  libSelectedPayload = null;
  renderLibraryCards();
  const entry = libProfiles.find(p => p.id === id);
  renderLibraryDetail(entry, null);
  try {
    const res = await fetch("/api/library/item?id=" + encodeURIComponent(id));
    if (!res.ok) return;
    const data = await res.json();
    if (libSelectedId === id) {
      libSelectedPayload = data;
      renderLibraryDetail(entry || data.profile, data);
    }
  } catch {}
}

async function fetchLibraryProfiles() {
  const q = (document.getElementById("lib-search")?.value || "").trim();
  const qs = new URLSearchParams();
  if (libActiveCategory && libActiveCategory !== "All") qs.set("category", libActiveCategory);
  if (q) qs.set("q", q);
  try {
    const res = await fetch("/api/library" + (qs.toString() ? `?${qs}` : ""));
    if (!res.ok) return;
    const data = await res.json();
    libCategories = data.categories || ["All"];
    libProfiles = data.profiles || [];
    renderLibraryCategories();
    if (!libProfiles.some(p => p.id === libSelectedId)) {
      libSelectedId = libProfiles[0]?.id || "";
      libSelectedPayload = null;
    }
    renderLibraryCards();
    if (libSelectedId) {
      selectLibraryProfile(libSelectedId);
    } else {
      renderLibraryDetail(null, null);
    }
  } catch {}
}

function openProfileLibraryModal() {
  closeToolsPopover();
  document.getElementById("profile-library-dialog").showModal();
  fetchLibraryProfiles();
}

document.getElementById("btn-profile-library").addEventListener("click", openProfileLibraryModal);
document.getElementById("lib-search").addEventListener("input", () => fetchLibraryProfiles());
document.getElementById("profile-library-close").addEventListener("click", () => {
  document.getElementById("profile-library-dialog").close();
});

document.getElementById("btn-save-profile").addEventListener("click", async () => {
  closeToolsPopover();
  const name = await showModal({
    title: "Save Profile",
    message: "Enter a profile name (letters, numbers, - or _):",
    okLabel: "Save Profile",
    inputDefault: "ac8-custom",
  });
  if (!name) return;
  const res = await fetch("/api/profiles", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ name, config: cfg }) });
  if (res.ok) { await refreshProfiles(); showToast(`Profile "${name}" saved!`); }
  else { showToast("Could not save profile", true); }
});
document.getElementById("btn-del-profile").addEventListener("click", async () => {
  closeToolsPopover();
  const names = await refreshProfiles();
  if (!names.length) { showToast("No saved profiles to delete", true); return; }
  const name = await showModal({
    title: "Delete Profile",
    message: "Choose a saved profile to delete:",
    okLabel: "Delete Profile",
    danger: true,
    selectOptions: names,
  });
  if (!name) return;
  await fetch("/api/profiles/delete", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ name }) });
  await refreshProfiles(); showToast(`Deleted "${name}"`);
});

// ---------------------------------------------------------------------------
// Binding Coverage & Dead-Button Auditor
// ---------------------------------------------------------------------------
let lastAuditReport = null;

function _applyAuditSuggestionToCfg(sug) {
  if (!sug || !sug.side || !sug.action) return false;
  cfg[sug.side] ||= { buttons: {}, shift_buttons: {}, axes: {}, hat: "NONE" };
  if (sug.kind === "btn" && sug.btn) {
    cfg[sug.side].buttons ||= {};
    cfg[sug.side].buttons[String(sug.btn)] = sug.action;
    return true;
  }
  if (sug.kind === "axis" && sug.axis) {
    cfg[sug.side].axes ||= {};
    cfg[sug.side].axes[String(sug.axis)] = sug.action;
    return true;
  }
  if (sug.kind === "hat") {
    cfg[sug.side].hat = sug.action;
    return true;
  }
  return false;
}

function renderAuditReport(rep) {
  lastAuditReport = rep;
  const pill = document.getElementById("audit-summary-pill");
  const ess = rep.essential || { covered: [], missing: [], covered_count: 0, total_count: 0, coverage_pct: 100 };
  pill.textContent = `${rep.overall_coverage_pct}% Buttons · ${ess.covered_count}/${ess.total_count} Essential`;
  pill.className = "pill " + ((ess.missing || []).length ? "warn" : "on");

  const barsHost = document.getElementById("audit-coverage-bars");
  barsHost.textContent = "";
  for (const [side, title] of [["stick", "Stick Coverage"], ["throttle", "Throttle Coverage"]]) {
    const s = (rep.sides || {})[side] || { bound_buttons: 0, total_buttons: 0, coverage_pct: 0, bound_axes: 0, total_axes: 0 };
    const card = document.createElement("div");
    card.style.cssText = "padding:10px 12px;border:1px solid var(--border);border-radius:8px;background:var(--panel);display:grid;gap:6px;";
    const top = document.createElement("div");
    top.style.cssText = "display:flex;justify-content:space-between;align-items:baseline;font-size:12px;";
    const st = document.createElement("strong");
    st.textContent = title;
    const pct = document.createElement("span");
    pct.style.cssText = "font:700 12px var(--mono);color:var(--accent);";
    pct.textContent = `${s.coverage_pct}%`;
    top.append(st, pct);

    const track = document.createElement("div");
    track.style.cssText = "height:8px;background:#0d1117;border:1px solid var(--border);border-radius:999px;overflow:hidden;";
    const fill = document.createElement("div");
    fill.style.cssText = `height:100%;width:${Math.max(0, Math.min(100, s.coverage_pct))}%;background:var(--accent);`;
    track.appendChild(fill);

    const sub = document.createElement("div");
    sub.style.cssText = "font:11px var(--mono);color:var(--muted);";
    sub.textContent = `${s.bound_buttons}/${s.total_buttons} buttons bound · ${s.bound_axes}/${s.total_axes} axes bound`;
    card.append(top, track, sub);
    barsHost.appendChild(card);
  }

  const essTitle = document.getElementById("audit-essential-title");
  const gameName = (GAMES[rep.game] && GAMES[rep.game].name) || String(rep.game || "").toUpperCase();
  essTitle.textContent = `Essential Actions for ${gameName} (${ess.covered_count}/${ess.total_count})`;
  const assignAllBtn = document.getElementById("btn-audit-assign-all");
  const actionableMissing = (ess.missing || []).filter(m => m.suggestion);
  assignAllBtn.style.display = actionableMissing.length ? "" : "none";

  const essHost = document.getElementById("audit-essential-list");
  essHost.textContent = "";
  if (!(ess.missing || []).length) {
    const ok = document.createElement("div");
    ok.style.cssText = "font:600 12px var(--mono);color:#3fb97a;";
    ok.textContent = `All ${ess.total_count} essential controls are bound for ${gameName}.`;
    essHost.appendChild(ok);
  } else {
    for (const m of ess.missing) {
      const row = document.createElement("div");
      row.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 8px;border:1px solid var(--border);border-radius:6px;background:var(--card);";
      const left = document.createElement("div");
      left.style.cssText = "font-size:12px;";
      const tag = document.createElement("span");
      tag.style.cssText = "font:700 10.5px var(--mono);color:#e3b341;margin-right:8px;";
      tag.textContent = "MISSING";
      const lbl = document.createElement("strong");
      lbl.textContent = m.label;
      const hint = document.createElement("span");
      hint.style.cssText = "color:var(--muted);font:11px var(--mono);margin-left:6px;";
      hint.textContent = `(${(m.keys || []).join(" / ")})`;
      left.append(tag, lbl, hint);
      row.appendChild(left);

      if (m.suggestion) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "small primary";
        btn.textContent = `Auto-Assign: ${m.suggestion.side} ${m.suggestion.btn ? "B" + m.suggestion.btn : m.suggestion.slot}`;
        btn.title = m.suggestion.summary || "";
        btn.addEventListener("click", () => {
          if (_applyAuditSuggestionToCfg(m.suggestion)) {
            setDirty(true);
            renderAll();
            showToast(m.suggestion.summary || "Auto-assigned control");
            refreshAuditModal();
          }
        });
        row.appendChild(btn);
      }
      essHost.appendChild(row);
    }
  }

  const coveredRow = document.createElement("div");
  coveredRow.style.cssText = "display:flex;flex-wrap:wrap;gap:5px;margin-top:4px;";
  for (const c of ess.covered || []) {
    const ch = document.createElement("span");
    ch.className = "pill on";
    ch.style.fontSize = "10.5px";
    ch.textContent = c.label;
    coveredRow.appendChild(ch);
  }
  if ((ess.covered || []).length) essHost.appendChild(coveredRow);

  const unbHost = document.getElementById("audit-unbound-list");
  unbHost.textContent = "";
  for (const [side, label] of [["stick", "Stick"], ["throttle", "Throttle"]]) {
    const slots = ((rep.sides || {})[side] || {}).unbound_slots || [];
    const sec = document.createElement("div");
    const hdr = document.createElement("div");
    hdr.style.cssText = "font:700 11px var(--mono);color:var(--muted);margin-bottom:4px;text-transform:uppercase;";
    hdr.textContent = `${label} — ${slots.length} unbound button(s)`;
    sec.appendChild(hdr);
    const chips = document.createElement("div");
    chips.style.cssText = "display:flex;flex-wrap:wrap;gap:5px;";
    if (!slots.length) {
      const done = document.createElement("span");
      done.style.cssText = "font:11.5px var(--mono);color:#3fb97a;";
      done.textContent = "100% bound!";
      chips.appendChild(done);
    } else {
      for (const sl of slots) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "small";
        b.style.cssText = "font:600 11px var(--mono);padding:3px 7px;";
        b.textContent = `B${sl.btn} (${sl.slot})`;
        b.title = `Jump to ${label} ${sl.slot}`;
        b.addEventListener("click", () => {
          document.getElementById("audit-dialog").close();
          jumpToBinding(side, "normal", sl.slot);
        });
        chips.appendChild(b);
      }
    }
    sec.appendChild(chips);
    unbHost.appendChild(sec);
  }

  const warnHost = document.getElementById("audit-warnings-list");
  warnHost.textContent = "";
  const w = rep.warnings || {};
  const lines = [];
  if ((w.unused_macros || []).length) {
    lines.push({ sev: "WARN", msg: `Unused macro(s): ${w.unused_macros.join(", ")} — defined in Tempo & Macros but not bound to any button, detent, or band.` });
  }
  if (w.empty_detents) {
    lines.push({ sev: "WARN", msg: "Throttle Detents are enabled, but 0 detent zones are defined." });
  }
  for (const ov of w.overlaps || []) {
    const gLabels = (GAMES[rep.game] && GAMES[rep.game].labels) || {};
    const actLbl = gLabels[ov.action] ? `${gLabels[ov.action]} (${ov.action})` : ov.action;
    lines.push({
      sev: "INFO",
      msg: `${ov.side.toUpperCase()} duplicate: ${actLbl} is on ${(ov.buttons || []).join(", ")}.`,
      overlap: ov,
    });
  }
  if (!lines.length) {
    const ok = document.createElement("div");
    ok.style.cssText = "font:600 12px var(--mono);color:#3fb97a;";
    ok.textContent = "No unused macros, empty detent sets, or same-controller duplicates found.";
    warnHost.appendChild(ok);
  } else {
    for (const item of lines) {
      const row = document.createElement("div");
      row.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:5px 8px;border:1px solid var(--border);border-radius:6px;background:var(--card);";
      const left = document.createElement("div");
      left.style.cssText = "display:flex;align-items:baseline;gap:8px;flex:1;min-width:220px;";
      const b = document.createElement("span");
      b.style.cssText = `font:700 10.5px var(--mono);color:${item.sev === "WARN" ? "#e3b341" : "var(--accent)"};`;
      b.textContent = item.sev;
      const t = document.createElement("span");
      t.textContent = item.msg;
      left.append(b, t);
      row.appendChild(left);
      if (item.overlap && Array.isArray(item.overlap.buttons) && item.overlap.buttons.length >= 2) {
        const ov = item.overlap;
        const btns = ov.buttons.map(x => String(x).replace(/^B/i, ""));
        const actWrap = document.createElement("div");
        actWrap.style.cssText = "display:flex;gap:5px;flex-wrap:wrap;";
        const keepBtn = document.createElement("button");
        keepBtn.type = "button";
        keepBtn.className = "small";
        keepBtn.textContent = `Keep B${btns[0]} · Clear Dupes`;
        keepBtn.addEventListener("click", () => {
          const map = cfg[ov.side] && cfg[ov.side].buttons;
          if (!map) return;
          for (let i = 1; i < btns.length; i++) {
            delete map[btns[i]];
          }
          setDirty(true);
          renderAll();
          showToast(`Kept ${ov.side} B${btns[0]} and cleared ${btns.length - 1} duplicate(s)`);
          refreshAuditModal();
        });
        actWrap.appendChild(keepBtn);
        row.appendChild(actWrap);
      }
      warnHost.appendChild(row);
    }
  }
}

async function refreshAuditModal() {
  const pill = document.getElementById("audit-summary-pill");
  if (pill) pill.textContent = "Auditing…";
  try {
    const res = await fetch("/api/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config: cfg }),
    });
    const rep = await res.json();
    if (!res.ok) throw new Error(rep.error || `HTTP ${res.status}`);
    renderAuditReport(rep);
  } catch (e) {
    if (pill) pill.textContent = "Audit error: " + e.message;
  }
}

function openAuditModal() {
  closeToolsPopover();
  document.getElementById("audit-dialog").showModal();
  refreshAuditModal();
}

document.getElementById("btn-audit").addEventListener("click", openAuditModal);
document.getElementById("btn-audit-pill")?.addEventListener("click", openAuditModal);
document.getElementById("btn-audit-refresh").addEventListener("click", refreshAuditModal);
document.getElementById("btn-audit-assign-all").addEventListener("click", () => {
  const missing = (lastAuditReport && lastAuditReport.essential && lastAuditReport.essential.missing) || [];
  let count = 0;
  for (const m of missing) {
    if (m.suggestion && _applyAuditSuggestionToCfg(m.suggestion)) count += 1;
  }
  if (count > 0) {
    setDirty(true);
    renderAll();
    showToast(`Auto-assigned ${count} missing essential action(s) — click Save & Apply to persist.`);
    refreshAuditModal();
  }
});
document.getElementById("audit-close").addEventListener("click", () => {
  document.getElementById("audit-dialog").close();
});

// ---------------------------------------------------------------------------
// Custom Game Action Labels & Keyboard Shortcuts Cheatsheet (?)
// ---------------------------------------------------------------------------
let customLabelsDraft = {};

function openCustomLabelsModal() {
  closeToolsPopover();
  const base = (GAMES[currentGameId()] && GAMES[currentGameId()].labels) || {};
  customLabelsDraft = { ...(cfg.custom_labels || {}) };
  const host = document.getElementById("custom-labels-rows");
  if (host) {
    host.textContent = "";
    const keys = ["A", "B", "X", "Y", "LB", "RB", "HIGH_G", "FLARES", "LT", "RT", "R3", "L3", "BACK", "START"];
    for (const k of keys) {
      const wrap = document.createElement("label");
      wrap.style.cssText = "display:grid;gap:3px;font-size:11.5px;color:var(--muted);";
      const sp = document.createElement("span");
      sp.style.cssText = "font:700 10.5px var(--mono);color:var(--accent);";
      sp.textContent = `${k} (default: ${base[k] || k})`;
      const inp = document.createElement("input");
      inp.type = "text";
      inp.className = "dlg-input";
      inp.style.marginBottom = "0";
      inp.placeholder = base[k] || k;
      inp.value = customLabelsDraft[k] || "";
      inp.addEventListener("input", () => {
        const v = inp.value.trim();
        if (v) customLabelsDraft[k] = v;
        else delete customLabelsDraft[k];
      });
      wrap.append(sp, inp);
      host.appendChild(wrap);
    }
  }
  document.getElementById("custom-labels-dialog").showModal();
}

document.getElementById("btn-custom-labels")?.addEventListener("click", openCustomLabelsModal);
document.getElementById("custom-labels-clear")?.addEventListener("click", () => {
  customLabelsDraft = {};
  cfg.custom_labels = {};
  setDirty(true);
  renderAll();
  document.getElementById("custom-labels-dialog").close();
  showToast("Reset custom action labels to game defaults.");
});
document.getElementById("custom-labels-cancel")?.addEventListener("click", () => {
  document.getElementById("custom-labels-dialog").close();
});
document.getElementById("custom-labels-save")?.addEventListener("click", () => {
  cfg.custom_labels = { ...customLabelsDraft };
  setDirty(true);
  renderAll();
  document.getElementById("custom-labels-dialog").close();
  showToast("Applied custom action labels — click Save & Apply to persist.");
});

function openShortcutsModal() {
  closeToolsPopover();
  document.getElementById("shortcuts-dialog").showModal();
}

document.getElementById("btn-shortcuts")?.addEventListener("click", openShortcutsModal);
document.getElementById("shortcuts-close")?.addEventListener("click", () => {
  document.getElementById("shortcuts-dialog").close();
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "?" || e.ctrlKey || e.metaKey || e.altKey) return;
  const tag = (e.target && e.target.tagName || "").toUpperCase();
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (e.target && e.target.isContentEditable)) return;
  const dlg = document.getElementById("shortcuts-dialog");
  if (!dlg) return;
  e.preventDefault();
  if (dlg.open) dlg.close();
  else openShortcutsModal();
});

// ---------------------------------------------------------------------------
// OBS / Stream Telemetry HUD URL Builder
// ---------------------------------------------------------------------------
function buildObsHudUrl() {
  const p = new URLSearchParams();
  if (document.getElementById("obs-opt-transparent")?.checked) p.set("transparent", "1");
  if (document.getElementById("obs-opt-compact")?.checked) p.set("compact", "1");
  if (document.getElementById("obs-opt-hide-top")?.checked) p.set("hide_top", "1");
  if (document.getElementById("obs-opt-hide-trim")?.checked) p.set("hide_trim", "1");
  if (document.getElementById("obs-opt-hide-ann")?.checked) p.set("hide_ann", "1");
  const scale = document.getElementById("obs-opt-scale")?.value || "1";
  if (scale && scale !== "1") p.set("scale", scale);
  const qs = p.toString();
  return `${window.location.origin}/hud${qs ? "?" + qs : ""}`;
}

function refreshObsHudBuilder() {
  const url = buildObsHudUrl();
  const inp = document.getElementById("obs-hud-url");
  if (inp) inp.value = url;
  const frm = document.getElementById("obs-hud-frame");
  if (frm) frm.src = url;
}

function openObsHudModal() {
  closeToolsPopover();
  refreshObsHudBuilder();
  document.getElementById("obs-hud-dialog")?.showModal();
}

document.getElementById("btn-obs-hud")?.addEventListener("click", openObsHudModal);
for (const id of ["obs-opt-transparent", "obs-opt-compact", "obs-opt-hide-top", "obs-opt-hide-trim", "obs-opt-hide-ann", "obs-opt-scale"]) {
  document.getElementById(id)?.addEventListener("change", refreshObsHudBuilder);
}
document.getElementById("btn-obs-hud-copy")?.addEventListener("click", async () => {
  const url = document.getElementById("obs-hud-url")?.value || buildObsHudUrl();
  try {
    await navigator.clipboard.writeText(url);
    showToast("Copied OBS Browser Source URL!");
  } catch {
    showToast("Copy failed — select URL manually.", true);
  }
});
document.getElementById("btn-obs-hud-open")?.addEventListener("click", () => {
  window.open(buildObsHudUrl(), "_blank");
});
document.getElementById("obs-hud-close")?.addEventListener("click", () => {
  const frm = document.getElementById("obs-hud-frame");
  if (frm) frm.src = "about:blank";
  document.getElementById("obs-hud-dialog")?.close();
});

// ---------------------------------------------------------------------------
// About VKB FlightDeck Dialog
// ---------------------------------------------------------------------------
let _aboutLastMeta = null;
let _aboutLastHw = null;

async function refreshAboutHardware() {
  const list = document.getElementById("about-hw-list");
  if (!list) return;
  list.textContent = "Scanning connected VKB controllers (read-only, zero writes)…";
  try {
    const res = await fetch("/api/hw/njoy32/health-check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
    const d = await res.json();
    _aboutLastHw = d;
    const ctrls = d.controllers || [];
    if (!ctrls.length) {
      list.textContent = d.dry_run
        ? "Offline / test mode (live USB scan disabled)."
        : "No VKB controllers currently detected over hidraw.";
      return;
    }
    list.textContent = "";
    for (const c of ctrls) {
      const row = document.createElement("div");
      row.style.cssText = "display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:3px 0;border-bottom:1px solid rgba(148,163,184,0.12);";
      const left = document.createElement("span");
      left.style.color = "var(--text)";
      left.textContent = `${c.product || "VKB Controller"} (${c.path || "?"})`;
      const right = document.createElement("span");
      const fw = c.fw_version || "FW ?";
      const cmp = c.fw_compare && c.fw_compare.status ? ` · ${c.fw_compare.status.replace(/_/g, " ").toUpperCase()}` : "";
      right.style.color = (c.fw_compare && c.fw_compare.status === "newer_on_disk") ? "#f59e0b" : "#3fb97a";
      right.textContent = `${fw}${cmp}`;
      row.append(left, right);
      list.appendChild(row);
    }
  } catch (e) {
    list.textContent = "Hardware check skipped: " + e.message;
  }
}

async function openAboutModal() {
  closeToolsPopover();
  const dlg = document.getElementById("about-dialog");
  if (!dlg) return;
  dlg.showModal();
  const pill = document.getElementById("about-version-pill");
  const info = document.getElementById("about-build-info");
  try {
    const res = await fetch("/api/meta");
    if (res.ok) {
      const m = await res.json();
      _aboutLastMeta = m;
      if (pill) pill.textContent = `v${m.version || "?"}`;
      if (info) {
        const runtime = m.appimage ? "AppImage" : "Python Source";
        info.textContent = `v${m.version || "?"} (${(m.build_id || "").slice(0, 8) || "dev"}) · ${runtime}\nPython ${m.python_version || "?"} · ${m.platform || "Linux"}`;
        info.style.whiteSpace = "pre-line";
      }
    }
  } catch {
    if (info) info.textContent = "Could not load /api/meta.";
  }
  refreshAboutHardware();
}

document.getElementById("btn-about")?.addEventListener("click", openAboutModal);
document.getElementById("about-refresh-hw")?.addEventListener("click", refreshAboutHardware);
document.getElementById("about-close")?.addEventListener("click", () => {
  document.getElementById("about-dialog")?.close();
});
document.getElementById("about-check-updates")?.addEventListener("click", () => {
  document.getElementById("about-dialog")?.close();
  if (typeof openSetupModal === "function") openSetupModal();
});
document.getElementById("about-copy-info")?.addEventListener("click", async () => {
  const m = _aboutLastMeta || {};
  const ctrls = (_aboutLastHw && _aboutLastHw.controllers) || [];
  const hwLines = ctrls.length
    ? ctrls.map(c => `- ${c.product || "VKB"} (${c.pid_hex || "?"}) FW ${c.fw_version || "?"}`)
    : ["- None detected"];
  const txt = [
    `VKB FlightDeck v${m.version || "?"} (${m.appimage ? "AppImage" : "Source"}, build ${(m.build_id || "").slice(0, 8)})`,
    `Platform: ${m.platform || "Linux"} | Python ${m.python_version || "?"}`,
    "Connected VKB Hardware:",
    ...hwLines,
  ].join("\n");
  try {
    await navigator.clipboard.writeText(txt);
    showToast("Copied system & hardware summary!");
  } catch {
    showToast("Copy failed — clipboard unavailable.", true);
  }
});

