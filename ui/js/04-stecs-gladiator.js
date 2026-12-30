function _normWatcherEntry(val) {
  if (val && typeof val === "object") {
    return {
      profile: String(val.profile || "").trim(),
      detent_preset: String(val.detent_preset || "").trim(),
      led_mode: String(val.led_mode || "").trim(),
    };
  }
  return { profile: String(val || "").trim(), detent_preset: "", led_mode: "" };
}

function _packWatcherEntry(obj) {
  const p = String(obj.profile || "").trim();
  const d = String(obj.detent_preset || "").trim();
  const l = String(obj.led_mode || "").trim();
  if (!d && !l) return p;
  return { profile: p, detent_preset: d, led_mode: l };
}

function renderWatchersList() {
  const list = document.getElementById("watchers-list");
  list.textContent = "";
  const entries = Object.entries(watcherDraft || {});
  const detPresets = Object.keys(typeof getAllDetentPresets === "function" ? getAllDetentPresets() : (typeof BUILTIN_DETENT_PRESETS !== "undefined" ? BUILTIN_DETENT_PRESETS : {}));
  for (const [pat, rawVal] of entries) {
    const entry = _normWatcherEntry(rawVal);
    const row = document.createElement("div");
    row.className = "watcher-row";
    row.style.gridTemplateColumns = "minmax(130px, 1.1fr) minmax(130px, 1fr) minmax(120px, 0.9fr) minmax(110px, 0.85fr) auto";
    const patInp = document.createElement("input");
    patInp.className = "dlg-input";
    patInp.value = pat;
    patInp.readOnly = true;

    const sel = document.createElement("select");
    sel.className = "dlg-select";
    sel.title = "Saved profile to load";
    const off = document.createElement("option");
    off.value = ""; off.textContent = "(Profile: None)";
    sel.appendChild(off);
    const opts = [...new Set([...(cachedProfiles || []), ...(entry.profile ? [entry.profile] : [])])];
    for (const p of opts) {
      const o = document.createElement("option");
      o.value = p; o.textContent = p;
      sel.appendChild(o);
    }
    sel.value = entry.profile || "";

    const detSel = document.createElement("select");
    detSel.className = "dlg-select";
    detSel.title = "Optional STECS detent preset to apply on launch";
    const detOff = document.createElement("option");
    detOff.value = ""; detOff.textContent = "(Detents: Keep)";
    detSel.appendChild(detOff);
    for (const dk of [...new Set([...detPresets, ...(entry.detent_preset ? [entry.detent_preset] : [])])]) {
      const o = document.createElement("option");
      o.value = dk; o.textContent = dk;
      detSel.appendChild(o);
    }
    detSel.value = entry.detent_preset || "";

    const ledSel = document.createElement("select");
    ledSel.className = "dlg-select";
    ledSel.title = "Optional LED mode to apply on launch (RAM-only)";
    for (const [lv, ll] of [["", "(LEDs: Keep)"], ["reactive", "LEDs: Reactive"], ["stealth", "LEDs: Stealth Off"], ["factory", "LEDs: Factory"]]) {
      const o = document.createElement("option");
      o.value = lv; o.textContent = ll;
      ledSel.appendChild(o);
    }
    ledSel.value = entry.led_mode || "";

    const sync = () => {
      watcherDraft[pat] = _packWatcherEntry({
        profile: sel.value,
        detent_preset: detSel.value,
        led_mode: ledSel.value,
      });
    };
    sel.addEventListener("change", sync);
    detSel.addEventListener("change", sync);
    ledSel.addEventListener("change", sync);

    const del = document.createElement("button");
    del.type = "button";
    del.className = "small danger-text";
    del.textContent = "×";
    del.title = `Remove ${pat}`;
    del.addEventListener("click", () => { delete watcherDraft[pat]; renderWatchersList(); });
    row.append(patInp, sel, detSel, ledSel, del);
    list.appendChild(row);
  }
}

document.getElementById("btn-watchers").addEventListener("click", async () => {
  closeToolsPopover();
  await refreshProfiles();
  watcherDraft = { ...(cfg.game_watchers || {}) };
  renderWatchersList();
  document.getElementById("watcher-new-pat").value = "";
  document.getElementById("watchers-dialog").showModal();
});
document.getElementById("btn-watcher-add").addEventListener("click", () => {
  const inp = document.getElementById("watcher-new-pat");
  const pat = inp.value.trim();
  if (!pat) return;
  watcherDraft[pat] = watcherDraft[pat] || "";
  inp.value = "";
  renderWatchersList();
});
document.getElementById("btn-watchers-scan").addEventListener("click", async () => {
  const out = document.getElementById("watchers-scan-out");
  out.textContent = "Scanning Steam / Proton libraries…";
  try {
    const res = await fetch("/api/steam/discover");
    const d = await res.json();
    out.textContent = "";
    const sims = d.installed_sims || [];
    if (!sims.length) {
      out.textContent = `Scanned ${(d.steam_libraries || []).length} Steam library folder(s); no known flight/space sims detected.`;
      return;
    }
    for (const s of sims) {
      const row = document.createElement("div");
      row.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;padding:4px 8px;border:1px solid var(--border);border-radius:6px;background:var(--card);";
      const lbl = document.createElement("span");
      lbl.textContent = `${s.name} (${s.watcher})`;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "small";
      btn.textContent = "Add";
      btn.addEventListener("click", () => {
        watcherDraft[s.watcher] = watcherDraft[s.watcher] || "";
        renderWatchersList();
      });
      row.append(lbl, btn);
      out.appendChild(row);
    }
  } catch (e) {
    out.textContent = "Steam scan failed: " + e.message;
  }
});
document.getElementById("watchers-cancel").addEventListener("click", () => {
  document.getElementById("watchers-dialog").close();
});
document.getElementById("watchers-save").addEventListener("click", () => {
  cfg.game_watchers = { ...watcherDraft };
  setDirty(true);
  document.getElementById("watchers-dialog").close();
  showToast("Updated Game Watchers — Save & Apply to enable on bridge.");
});

let tempoDraft = { stick: {}, throttle: {}, aux: {} };
let macrosDraft = {};

function populateActionSelect(sel, val = "NONE") {
  sel.textContent = "";
  for (const [actVal, lbl] of getButtonActions()) {
    if (actVal === "SHIFT") continue;
    const o = document.createElement("option");
    o.value = actVal; o.textContent = lbl;
    sel.appendChild(o);
  }
  sel.value = val || "NONE";
}

function renderTempoMacrosModal() {
  const tList = document.getElementById("tempo-rules-list");
  tList.textContent = "";
  for (const side of ["stick", "throttle", "aux"]) {
    for (const [btn, rule] of Object.entries(tempoDraft[side] || {})) {
      const row = document.createElement("div");
      row.style.cssText = "display:grid;grid-template-columns:100px 1fr 1fr auto;gap:6px;align-items:center;";
      const lbl = document.createElement("span");
      lbl.style.fontFamily = "var(--mono)"; lbl.style.fontSize = "12px";
      lbl.textContent = `${side.toUpperCase()} B${btn}`;
      const sSel = document.createElement("select"); sSel.className = "dlg-select"; sSel.style.marginBottom = "0";
      populateActionSelect(sSel, rule.short || "NONE");
      sSel.addEventListener("change", () => { rule.short = sSel.value === "NONE" ? "" : sSel.value; });
      const lSel = document.createElement("select"); lSel.className = "dlg-select"; lSel.style.marginBottom = "0";
      populateActionSelect(lSel, rule.long || "NONE");
      lSel.addEventListener("change", () => { rule.long = lSel.value === "NONE" ? "" : lSel.value; });
      const del = document.createElement("button"); del.type = "button"; del.className = "small danger-text"; del.textContent = "×";
      del.addEventListener("click", () => { delete tempoDraft[side][btn]; renderTempoMacrosModal(); });
      row.append(lbl, sSel, lSel, del);
      tList.appendChild(row);
    }
  }
  if (!tList.children.length) {
    const empty = document.createElement("div");
    empty.style.cssText = "font-size:12px;color:var(--muted);padding:4px 0;";
    empty.textContent = "No Tempo rules configured yet.";
    tList.appendChild(empty);
  }

  const mList = document.getElementById("macros-list");
  mList.textContent = "";
  for (const [mname, spec] of Object.entries(macrosDraft || {})) {
    const row = document.createElement("div");
    row.style.cssText = "display:grid;grid-template-columns:110px 1fr auto auto;gap:6px;align-items:center;";
    const nInp = document.createElement("input"); nInp.className = "dlg-input"; nInp.style.marginBottom = "0"; nInp.value = mname; nInp.readOnly = true;
    const rawSteps = (spec && Array.isArray(spec.steps)) ? spec.steps : (Array.isArray(spec) ? spec : []);
    const sInp = document.createElement("input"); sInp.className = "dlg-input"; sInp.style.marginBottom = "0";
    sInp.value = rawSteps.map(s => typeof s === "string" ? s : (s.kind === "wait" ? `WAIT(${s.delay_ms || 100})` : (s.action || ""))).join(", ");
    sInp.addEventListener("change", () => {
      const parsed = sInp.value.split(",").map(x => x.trim()).filter(Boolean).map(a => {
        const wm = a.match(/^WAIT\((\d+)\)$/i);
        return wm ? { kind: "wait", action: "", hold_ms: 0, delay_ms: Number(wm[1]) } : { kind: "tap", action: a, hold_ms: 50, delay_ms: 70 };
      });
      macrosDraft[mname] = { steps: parsed };
    });
    const editBtn = document.createElement("button"); editBtn.type = "button"; editBtn.className = "small"; editBtn.textContent = "Edit";
    editBtn.addEventListener("click", () => {
      document.getElementById("macro-new-name").value = mname;
      activeMacroEditName = mname;
      renderMacroStepEditor();
    });
    const del = document.createElement("button"); del.type = "button"; del.className = "small danger-text"; del.textContent = "×";
    del.addEventListener("click", () => {
      delete macrosDraft[mname];
      if (activeMacroEditName === mname) activeMacroEditName = "";
      renderTempoMacrosModal();
    });
    row.append(nInp, sInp, editBtn, del);
    mList.appendChild(row);
  }
  if (!mList.children.length) {
    const empty = document.createElement("div");
    empty.style.cssText = "font-size:12px;color:var(--muted);padding:4px 0;";
    empty.textContent = "No Macros defined yet.";
    mList.appendChild(empty);
  }
  renderMacroStepEditor();
}

let activeMacroEditName = "";
let macroRecording = false;
let macroRecordLastMs = 0;

function ensureActiveMacroName() {
  const inp = document.getElementById("macro-new-name");
  const clean = (activeMacroEditName || inp.value.trim()).replace(/[^a-zA-Z0-9_-]/g, "");
  if (!clean) return "";
  activeMacroEditName = clean;
  inp.value = clean;
  macrosDraft[clean] ||= { steps: [] };
  if (!Array.isArray(macrosDraft[clean].steps)) macrosDraft[clean].steps = [];
  return clean;
}

function renderMacroStepEditor() {
  const host = document.getElementById("macro-steps-editor");
  const st = document.getElementById("macro-edit-status");
  if (!host || !st) return;
  host.textContent = "";
  const mname = activeMacroEditName && macrosDraft[activeMacroEditName] ? activeMacroEditName : "";
  if (!mname) {
    st.textContent = macroRecording
      ? "Recording live… enter a macro name above, then press buttons on your controller."
      : "Click Edit on a macro above or type a name and click + Add Step.";
    return;
  }
  const steps = macrosDraft[mname].steps || [];
  st.textContent = `${macroRecording ? "● RECORDING — " : ""}Editing "${mname}" (${steps.length} step${steps.length === 1 ? "" : "s"})`;
  steps.forEach((step, idx) => {
    if (typeof step === "string") steps[idx] = { kind: "tap", action: step, hold_ms: 50, delay_ms: 70 };
    const s = steps[idx];
    const row = document.createElement("div");
    row.style.cssText = "display:grid;grid-template-columns:86px 1fr 66px 66px auto auto auto;gap:4px;align-items:center;";
    const kSel = document.createElement("select"); kSel.className = "dlg-select"; kSel.style.marginBottom = "0";
    for (const kv of ["tap", "press", "release", "wait"]) {
      const o = document.createElement("option"); o.value = kv; o.textContent = kv;
      kSel.appendChild(o);
    }
    kSel.value = s.kind || "tap";
    kSel.addEventListener("change", () => { s.kind = kSel.value; renderMacroStepEditor(); });
    const aSel = document.createElement("select"); aSel.className = "dlg-select"; aSel.style.marginBottom = "0";
    populateActionSelect(aSel, s.action || "A");
    aSel.disabled = (kSel.value === "wait");
    aSel.addEventListener("change", () => { s.action = aSel.value; });
    const hInp = document.createElement("input"); hInp.type = "number"; hInp.className = "dlg-input"; hInp.style.marginBottom = "0"; hInp.title = "Hold ms"; hInp.value = String(s.hold_ms ?? 50);
    hInp.disabled = (kSel.value !== "tap");
    hInp.addEventListener("change", () => { s.hold_ms = Math.max(10, Number(hInp.value) || 50); });
    const dInp = document.createElement("input"); dInp.type = "number"; dInp.className = "dlg-input"; dInp.style.marginBottom = "0"; dInp.title = "Delay/Wait ms"; dInp.value = String(s.delay_ms ?? 70);
    dInp.addEventListener("change", () => { s.delay_ms = Math.max(10, Number(dInp.value) || 70); });
    const up = document.createElement("button"); up.type = "button"; up.className = "small"; up.textContent = "↑";
    up.disabled = idx === 0;
    up.addEventListener("click", () => { [steps[idx - 1], steps[idx]] = [steps[idx], steps[idx - 1]]; renderMacroStepEditor(); });
    const dn = document.createElement("button"); dn.type = "button"; dn.className = "small"; dn.textContent = "↓";
    dn.disabled = idx === steps.length - 1;
    dn.addEventListener("click", () => { [steps[idx + 1], steps[idx]] = [steps[idx], steps[idx + 1]]; renderMacroStepEditor(); });
    const del = document.createElement("button"); del.type = "button"; del.className = "small danger-text"; del.textContent = "×";
    del.addEventListener("click", () => { steps.splice(idx, 1); renderTempoMacrosModal(); });
    row.append(kSel, aSel, hInp, dInp, up, dn, del);
    host.appendChild(row);
  });
}

document.getElementById("btn-macro-step-add").addEventListener("click", () => {
  const mname = ensureActiveMacroName();
  if (!mname) { showToast("Enter a macro name first.", true); return; }
  macrosDraft[mname].steps.push({ kind: "tap", action: "A", hold_ms: 50, delay_ms: 70 });
  renderTempoMacrosModal();
});
document.getElementById("btn-macro-record").addEventListener("click", () => {
  macroRecording = !macroRecording;
  macroRecordLastMs = Date.now();
  const btn = document.getElementById("btn-macro-record");
  btn.classList.toggle("primary", macroRecording);
  btn.textContent = macroRecording ? "■ Stop Recording" : "● Record Live";
  if (macroRecording) ensureActiveMacroName();
  renderMacroStepEditor();
});

document.getElementById("btn-tempo-macros").addEventListener("click", () => {
  closeToolsPopover();
  tempoDraft = JSON.parse(JSON.stringify(cfg.tempo || { stick: {}, throttle: {}, aux: {} }));
  macrosDraft = JSON.parse(JSON.stringify(cfg.macros || {}));
  document.getElementById("tempo-ms-input").value = String((cfg.settings && cfg.settings.tempo_ms) || 300);
  populateActionSelect(document.getElementById("tempo-new-short"), "A");
  populateActionSelect(document.getElementById("tempo-new-long"), "HIGH_G");
  document.getElementById("tempo-new-btn").value = "";
  document.getElementById("macro-new-name").value = "";
  document.getElementById("macro-new-steps").value = "";
  renderTempoMacrosModal();
  document.getElementById("tempo-macros-dialog").showModal();
});
document.getElementById("btn-tempo-add").addEventListener("click", () => {
  const side = document.getElementById("tempo-new-side").value;
  const btn = document.getElementById("tempo-new-btn").value.trim();
  const sAct = document.getElementById("tempo-new-short").value;
  const lAct = document.getElementById("tempo-new-long").value;
  if (!btn || (sAct === "NONE" && lAct === "NONE")) return;
  tempoDraft[side] ||= {};
  tempoDraft[side][btn] = { short: sAct === "NONE" ? "" : sAct, long: lAct === "NONE" ? "" : lAct };
  document.getElementById("tempo-new-btn").value = "";
  renderTempoMacrosModal();
});
document.getElementById("btn-macro-add").addEventListener("click", () => {
  const name = document.getElementById("macro-new-name").value.trim().replace(/[^a-zA-Z0-9_-]/g, "");
  const rawSteps = document.getElementById("macro-new-steps").value;
  const steps = rawSteps.split(",").map(x => x.trim()).filter(Boolean).map(a => ({ action: a, hold_ms: 50, delay_ms: 70 }));
  if (!name || !steps.length) return;
  macrosDraft[name] = { steps };
  document.getElementById("macro-new-name").value = "";
  document.getElementById("macro-new-steps").value = "";
  renderTempoMacrosModal();
});
document.getElementById("tempo-macros-cancel").addEventListener("click", () => {
  document.getElementById("tempo-macros-dialog").close();
});
document.getElementById("tempo-macros-save").addEventListener("click", () => {
  cfg.settings.tempo_ms = Math.max(100, Math.min(1500, parseInt(document.getElementById("tempo-ms-input").value || "300", 10)));
  cfg.tempo = tempoDraft;
  cfg.macros = macrosDraft;
  setDirty(true);
  document.getElementById("tempo-macros-dialog").close();
  renderAll();
  showToast("Applied Tempo & Macros — Save & Apply to activate on bridge.");
});

// ---------------------------------------------------------------------------
// Software Throttle Detents & STECS 5-Position Mode Dial Switcher
// ---------------------------------------------------------------------------
const BUILTIN_DETENT_PRESETS = {
  none: { label: "None (Linear / Default)", zones: [] },
  idle_ab: {
    label: "Idle Cutoff + Afterburner (MIL 80%)",
    zones: [
      { name: "Idle Cutoff", pos: 0.06, width: 0.04, mode: "below", snap: 0.0, action: "NONE", trigger: "hold" },
      { name: "Afterburner", pos: 0.80, width: 0.04, mode: "above", snap: 0.80, action: "RT", trigger: "hold" },
    ],
  },
  ab_only: {
    label: "Afterburner Detent Only (80%)",
    zones: [
      { name: "Afterburner", pos: 0.80, width: 0.04, mode: "above", snap: 0.80, action: "RT", trigger: "hold" },
    ],
  },
  center_space: {
    label: "Center Reverse Detent (50% Space)",
    zones: [
      { name: "Center Stop", pos: 0.50, width: 0.06, mode: "in", snap: 0.50, action: "NONE", trigger: "hold" },
    ],
  },
  ac_cruise_ab: {
    label: "Ace Combat (Idle + Cruise 50% + AB 82%)",
    zones: [
      { name: "Idle Cutoff", pos: 0.05, width: 0.03, mode: "below", snap: 0.0, action: "NONE", trigger: "hold" },
      { name: "Cruise Center", pos: 0.50, width: 0.05, mode: "in", snap: 0.50, action: "NONE", trigger: "hold" },
      { name: "Afterburner", pos: 0.82, width: 0.04, mode: "above", snap: 0.82, action: "RT", trigger: "hold" },
    ],
  },
};

let detentsDraft = { enabled: false, active_preset: "none", zones: [], presets: {} };
let modeDialDraft = { enabled: false, side: "throttle", positions: [] };
let lastAxesRaw = {};
let lastHeldBtns = { stick: [], throttle: [], aux: [] };
let lastModeDialStatus = "";

function defaultModeDialConfig() {
  return {
    enabled: false,
    side: "throttle",
    positions: [1, 2, 3, 4, 5].map(i => ({
      slot: i, btn: String(2 + i), label: `Pos ${i}`, target_type: "none", target: "",
    })),
  };
}

function getAllDetentPresets(customMap) {
  const out = {};
  for (const [k, v] of Object.entries(BUILTIN_DETENT_PRESETS)) out[k] = { ...v, builtin: true };
  for (const [k, v] of Object.entries(customMap || {})) {
    if (v && typeof v === "object") out[k] = { label: v.label || k, zones: v.zones || [], builtin: false };
  }
  return out;
}

function getLiveThrottleNorm() {
  const thAxes = (lastAxesRaw && lastAxesRaw.throttle) || {};
  const mapped = Object.entries((cfg.throttle && cfg.throttle.axes) || {})
    .filter(([, role]) => role === "THROTTLE")
    .map(([ax]) => thAxes[ax])
    .filter(info => info && info.max > info.min);
  const src = mapped.length ? mapped : [thAxes.ABS_X, thAxes.ABS_Y].filter(info => info && info.max > info.min);
  if (!src.length) return null;
  let norm = src.reduce((acc, info) => acc + Math.max(0, Math.min(1, (info.val - info.min) / (info.max - info.min))), 0) / src.length;
  if (cfg.settings && cfg.settings.invert_throttle) norm = 1.0 - norm;
  return Math.max(0, Math.min(1, norm));
}

function updateDetentAndDialBarButtons() {
  const db = document.getElementById("btn-bar-detents");
  if (db) {
    const td = cfg.throttle_detents || {};
    const count = (td.zones || []).length;
    db.classList.toggle("active", !!(td.enabled && count > 0));
    db.textContent = (td.enabled && count > 0) ? `Detents (${count})` : "Detents";
  }
  const mb = document.getElementById("btn-bar-mode-dial");
  if (mb) {
    const md = cfg.mode_dial || {};
    const bound = (md.positions || []).filter(p => p.target_type && p.target_type !== "none" && p.target).length;
    mb.classList.toggle("active", !!(md.enabled && bound > 0));
    const heldTh = (lastHeldBtns && lastHeldBtns.throttle) || [];
    const cur = (md.positions || []).find(p => heldTh.includes(String(p.btn)));
    mb.textContent = (md.enabled && cur) ? `Dial: Pos ${cur.slot}` : (md.enabled ? `Dial (${bound})` : "Mode Dial");
  }
}

function renderDetentGauge() {
  const gauge = document.getElementById("detents-gauge");
  if (!gauge) return;
  gauge.querySelectorAll(".detent-zone-band").forEach(el => el.remove());
  const needle = document.getElementById("detents-live-needle");
  const zones = detentsDraft.zones || [];
  const live = getLiveThrottleNorm();
  const activeNames = [];
  for (const z of zones) {
    const pos = Math.max(0, Math.min(1, Number(z.pos ?? 0.5)));
    const width = Math.max(0, Math.min(0.25, Number(z.width ?? 0.04)));
    const mode = z.mode || "in";
    let lo = 0, hi = 1;
    if (mode === "below") { lo = 0; hi = pos; }
    else if (mode === "above") { lo = pos; hi = 1; }
    else { lo = Math.max(0, pos - width / 2); hi = Math.min(1, pos + width / 2); }
    const band = document.createElement("div");
    band.className = `detent-zone-band ${mode}`;
    band.style.left = `${(lo * 100).toFixed(1)}%`;
    band.style.width = `${Math.max(1.2, (hi - lo) * 100).toFixed(1)}%`;
    band.textContent = (hi - lo) >= 0.09 ? (z.name || mode) : "";
    band.title = `${z.name || "Detent"} (${mode} @ ${Math.round(pos * 100)}%)`;
    gauge.insertBefore(band, needle);
    if (live !== null) {
      const isAct = mode === "below" ? live <= pos : (mode === "above" ? live >= pos : Math.abs(live - pos) <= width / 2);
      if (isAct && detentsDraft.enabled) activeNames.push(z.name || mode);
    }
  }
  const pctEl = document.getElementById("detents-live-pct");
  const actEl = document.getElementById("detents-live-active");
  if (live === null) {
    if (pctEl) pctEl.textContent = "Live STECS Throttle: (no axis data)";
    if (needle) needle.style.left = "0%";
  } else {
    const pct = Math.round(live * 100);
    if (pctEl) pctEl.textContent = `Live STECS Throttle: ${pct}%`;
    if (needle) needle.style.left = `calc(${(live * 100).toFixed(1)}% - 1px)`;
  }
  if (actEl) actEl.textContent = activeNames.length ? `Active: ${activeNames.join(", ")}` : "Active: none";
}

function populateDetentPresetSelect() {
  const sel = document.getElementById("detents-preset-sel");
  const prev = sel.value || detentsDraft.active_preset || "idle_ab";
  sel.textContent = "";
  const all = getAllDetentPresets(detentsDraft.presets);
  for (const [k, v] of Object.entries(all)) {
    const o = document.createElement("option");
    o.value = k;
    o.textContent = v.builtin ? v.label : `${v.label} (Custom)`;
    sel.appendChild(o);
  }
  sel.value = all[prev] ? prev : "idle_ab";
  document.getElementById("btn-detent-del-preset").disabled = !all[sel.value] || all[sel.value].builtin;
}

function renderDetentsModal() {
  document.getElementById("detents-enabled").checked = !!detentsDraft.enabled;
  populateDetentPresetSelect();
  const list = document.getElementById("detents-list");
  list.textContent = "";
  (detentsDraft.zones || []).forEach((z, idx) => {
    const row = document.createElement("div");
    row.className = "detent-row";

    const nameInp = document.createElement("input");
    nameInp.className = "dlg-input"; nameInp.placeholder = "Detent name"; nameInp.value = z.name || "";
    nameInp.addEventListener("input", () => { z.name = nameInp.value; renderDetentGauge(); });

    const posWrap = document.createElement("div"); posWrap.className = "detent-pos-wrap";
    const posInp = document.createElement("input");
    posInp.className = "dlg-input"; posInp.type = "number"; posInp.min = "0"; posInp.max = "100"; posInp.step = "1";
    posInp.value = String(Math.round(Number(z.pos ?? 0.5) * 100));
    posInp.addEventListener("change", () => {
      z.pos = Math.max(0, Math.min(1, Number(posInp.value || 0) / 100));
      renderDetentGauge();
    });
    const capBtn = document.createElement("button");
    capBtn.type = "button"; capBtn.className = "small"; capBtn.textContent = "Cap";
    capBtn.title = "Capture current physical STECS throttle position";
    capBtn.addEventListener("click", () => {
      const live = getLiveThrottleNorm();
      if (live === null) { showToast("Move your STECS throttle first", true); return; }
      z.pos = Math.round(live * 100) / 100;
      posInp.value = String(Math.round(z.pos * 100));
      renderDetentGauge();
      showToast(`Captured ${Math.round(z.pos * 100)}% for "${z.name || "Detent"}"`);
    });
    posWrap.append(posInp, capBtn);

    const wInp = document.createElement("input");
    wInp.className = "dlg-input"; wInp.type = "number"; wInp.min = "0"; wInp.max = "25"; wInp.step = "1";
    wInp.value = String(Math.round(Number(z.width ?? 0.04) * 100));
    wInp.addEventListener("change", () => {
      z.width = Math.max(0, Math.min(0.25, Number(wInp.value || 0) / 100));
      renderDetentGauge();
    });

    const modeSel = document.createElement("select");
    modeSel.className = "dlg-select";
    for (const [val, lbl] of [["below", "Below ≤"], ["in", "In Zone"], ["above", "Above ≥"]]) {
      const o = document.createElement("option"); o.value = val; o.textContent = lbl; modeSel.appendChild(o);
    }
    modeSel.value = z.mode || "in";
    modeSel.addEventListener("change", () => { z.mode = modeSel.value; renderDetentGauge(); });

    const snapInp = document.createElement("input");
    snapInp.className = "dlg-input"; snapInp.type = "number"; snapInp.min = "0"; snapInp.max = "100"; snapInp.step = "1";
    snapInp.placeholder = "off";
    snapInp.value = (z.snap === null || z.snap === undefined || z.snap === "") ? "" : String(Math.round(Number(z.snap) * 100));
    snapInp.addEventListener("change", () => {
      const raw = snapInp.value.trim();
      z.snap = raw === "" ? null : Math.max(0, Math.min(1, Number(raw) / 100));
    });

    const actSel = document.createElement("select");
    actSel.className = "dlg-select";
    populateActionSelect(actSel, z.action || "NONE");
    actSel.addEventListener("change", () => { z.action = actSel.value; });

    const trigSel = document.createElement("select");
    trigSel.className = "dlg-select";
    for (const [val, lbl] of [["hold", "Hold"], ["pulse_enter", "Pulse Enter"], ["pulse_exit", "Pulse Exit"]]) {
      const o = document.createElement("option"); o.value = val; o.textContent = lbl; trigSel.appendChild(o);
    }
    trigSel.value = z.trigger || "hold";
    trigSel.addEventListener("change", () => { z.trigger = trigSel.value; });

    const delBtn = document.createElement("button");
    delBtn.type = "button"; delBtn.className = "small danger-text"; delBtn.textContent = "×";
    delBtn.addEventListener("click", () => { detentsDraft.zones.splice(idx, 1); renderDetentsModal(); });

    row.append(nameInp, posWrap, wInp, modeSel, snapInp, actSel, trigSel, delBtn);
    list.appendChild(row);
  });
  if (!list.children.length) {
    const empty = document.createElement("div");
    empty.style.cssText = "font-size:12px;color:var(--muted);padding:6px 2px;";
    empty.textContent = "No detent zones configured — load a preset or click '+ Capture at Current Throttle'.";
    list.appendChild(empty);
  }
  renderDetentGauge();
}

function openDetentsModal() {
  closeToolsPopover();
  detentsDraft = JSON.parse(JSON.stringify(cfg.throttle_detents || { enabled: false, active_preset: "none", zones: [], presets: {} }));
  detentsDraft.zones ||= [];
  detentsDraft.presets ||= {};
  renderDetentsModal();
  document.getElementById("detents-dialog").showModal();
}

document.getElementById("btn-detents").addEventListener("click", openDetentsModal);
document.getElementById("btn-bar-detents").addEventListener("click", openDetentsModal);
document.getElementById("detents-enabled").addEventListener("change", e => {
  detentsDraft.enabled = e.target.checked;
  renderDetentGauge();
});
document.getElementById("detents-preset-sel").addEventListener("change", () => {
  const key = document.getElementById("detents-preset-sel").value;
  const all = getAllDetentPresets(detentsDraft.presets);
  document.getElementById("btn-detent-del-preset").disabled = !all[key] || all[key].builtin;
});
document.getElementById("btn-detent-load-preset").addEventListener("click", () => {
  const key = document.getElementById("detents-preset-sel").value;
  const all = getAllDetentPresets(detentsDraft.presets);
  const p = all[key];
  if (!p) return;
  detentsDraft.active_preset = key;
  detentsDraft.enabled = key !== "none";
  detentsDraft.zones = JSON.parse(JSON.stringify(p.zones || []));
  renderDetentsModal();
  showToast(`Loaded preset: ${p.label}`);
});
document.getElementById("btn-detent-save-preset").addEventListener("click", async () => {
  const raw = await showModal({
    title: "Save Detent Preset",
    message: "Enter a name for this custom throttle detent preset (assignable to the STECS Mode Dial too):",
    okLabel: "Save Preset",
    inputDefault: "My STECS Detents",
  });
  if (!raw) return;
  const key = raw.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "custom_detent";
  detentsDraft.presets ||= {};
  detentsDraft.presets[key] = { label: raw, zones: JSON.parse(JSON.stringify(detentsDraft.zones || [])) };
  detentsDraft.active_preset = key;
  populateDetentPresetSelect();
  document.getElementById("detents-preset-sel").value = key;
  document.getElementById("btn-detent-del-preset").disabled = false;
  showToast(`Saved detent preset "${raw}"`);
});
document.getElementById("btn-detent-del-preset").addEventListener("click", () => {
  const key = document.getElementById("detents-preset-sel").value;
  if (!key || BUILTIN_DETENT_PRESETS[key]) return;
  delete detentsDraft.presets[key];
  if (detentsDraft.active_preset === key) detentsDraft.active_preset = "none";
  populateDetentPresetSelect();
});
document.getElementById("btn-detent-add").addEventListener("click", () => {
  detentsDraft.zones.push({ name: "Detent", pos: 0.80, width: 0.04, mode: "above", snap: 0.80, action: "NONE", trigger: "hold" });
  detentsDraft.enabled = true;
  renderDetentsModal();
});
document.getElementById("btn-detent-capture-new").addEventListener("click", () => {
  const live = getLiveThrottleNorm();
  if (live === null) { showToast("Move your STECS throttle first", true); return; }
  const pos = Math.round(live * 100) / 100;
  const mode = pos <= 0.15 ? "below" : (pos >= 0.65 ? "above" : "in");
  const snap = pos <= 0.15 ? 0.0 : pos;
  const name = pos <= 0.15 ? "Idle Cutoff" : (pos >= 0.65 ? "Afterburner" : "Cruise Detent");
  detentsDraft.zones.push({ name, pos, width: 0.04, mode, snap, action: mode === "above" ? "RT" : "NONE", trigger: "hold" });
  detentsDraft.enabled = true;
  renderDetentsModal();
  showToast(`Added "${name}" at ${Math.round(pos * 100)}%`);
});
document.getElementById("detents-cancel").addEventListener("click", () => {
  document.getElementById("detents-dialog").close();
});
document.getElementById("detents-save").addEventListener("click", () => {
  cfg.throttle_detents = JSON.parse(JSON.stringify(detentsDraft));
  setDirty(true);
  document.getElementById("detents-dialog").close();
  renderAll();
  showToast("Applied Throttle Detents — Save & Apply to activate on bridge.");
});

function updateModeDialLiveHighlight() {
  const heldTh = (lastHeldBtns && lastHeldBtns.throttle) || [];
  let activeSlot = null;
  document.querySelectorAll("#mode-dial-list .dial-row").forEach(row => {
    const btn = row.dataset.btn || "";
    const isOn = btn && heldTh.includes(btn);
    row.classList.toggle("latched", !!isOn);
    if (isOn) activeSlot = row.dataset.slot;
  });
  const pill = document.getElementById("mode-dial-live-pill");
  if (pill) {
    if (activeSlot) {
      pill.textContent = `Dial: Pos ${activeSlot}`;
      pill.className = "pill ok";
    } else {
      pill.textContent = "Dial: —";
      pill.className = "pill";
    }
  }
}

function renderModeDialModal() {
  document.getElementById("mode-dial-enabled").checked = !!modeDialDraft.enabled;
  const list = document.getElementById("mode-dial-list");
  list.textContent = "";
  const allPresets = getAllDetentPresets((cfg.throttle_detents && cfg.throttle_detents.presets) || {});
  (modeDialDraft.positions || []).forEach(pos => {
    const row = document.createElement("div");
    row.className = "dial-row";
    row.dataset.slot = String(pos.slot);
    row.dataset.btn = String(pos.btn || "");

    const lbl = document.createElement("div");
    lbl.style.cssText = "font-family:var(--mono);font-weight:700;font-size:12px;color:var(--accent);";
    lbl.textContent = `Pos ${pos.slot}`;

    const btnInp = document.createElement("input");
    btnInp.className = "dlg-input"; btnInp.type = "text"; btnInp.value = `B${pos.btn || ""}`;
    btnInp.title = "Physical button number on throttle (STECS 5-pos dial is B3–B7)";
    btnInp.addEventListener("change", () => {
      const cleaned = btnInp.value.replace(/[^0-9]/g, "");
      pos.btn = cleaned;
      btnInp.value = cleaned ? `B${cleaned}` : "";
      row.dataset.btn = cleaned;
      updateModeDialLiveHighlight();
    });

    const typeSel = document.createElement("select");
    typeSel.className = "dlg-select";
    for (const [val, txt] of [["none", "Unused (Normal)"], ["profile", "Saved Profile"], ["detent", "Detent Preset"]]) {
      const o = document.createElement("option"); o.value = val; o.textContent = txt; typeSel.appendChild(o);
    }
    typeSel.value = pos.target_type || "none";

    const tgtSel = document.createElement("select");
    tgtSel.className = "dlg-select";
    const fillTargets = () => {
      tgtSel.textContent = "";
      if (typeSel.value === "profile") {
        tgtSel.disabled = false;
        const profs = [...new Set([...(cachedProfiles || []), ...(pos.target ? [pos.target] : [])])];
        if (!profs.length) {
          const o = document.createElement("option"); o.value = ""; o.textContent = "(No saved profiles yet)"; tgtSel.appendChild(o);
        } else {
          for (const p of profs) { const o = document.createElement("option"); o.value = p; o.textContent = p; tgtSel.appendChild(o); }
        }
        tgtSel.value = profs.includes(pos.target) ? pos.target : (profs[0] || "");
        pos.target = tgtSel.value;
      } else if (typeSel.value === "detent") {
        tgtSel.disabled = false;
        for (const [k, v] of Object.entries(allPresets)) {
          const o = document.createElement("option"); o.value = k; o.textContent = v.builtin ? v.label : `${v.label} (Custom)`; tgtSel.appendChild(o);
        }
        tgtSel.value = allPresets[pos.target] ? pos.target : "idle_ab";
        pos.target = tgtSel.value;
      } else {
        tgtSel.disabled = true;
        const o = document.createElement("option"); o.value = ""; o.textContent = "—"; tgtSel.appendChild(o);
        pos.target = "";
      }
    };
    typeSel.addEventListener("change", () => { pos.target_type = typeSel.value; fillTargets(); });
    tgtSel.addEventListener("change", () => { pos.target = tgtSel.value; });
    fillTargets();

    row.append(lbl, btnInp, typeSel, tgtSel);
    list.appendChild(row);
  });
  updateModeDialLiveHighlight();
}

async function openModeDialModal() {
  closeToolsPopover();
  await refreshProfiles();
  const src = cfg.mode_dial && Array.isArray(cfg.mode_dial.positions) && cfg.mode_dial.positions.length
    ? cfg.mode_dial
    : defaultModeDialConfig();
  modeDialDraft = JSON.parse(JSON.stringify(src));
  renderModeDialModal();
  document.getElementById("mode-dial-dialog").showModal();
}

document.getElementById("btn-mode-dial").addEventListener("click", openModeDialModal);
document.getElementById("btn-bar-mode-dial").addEventListener("click", openModeDialModal);
document.getElementById("mode-dial-enabled").addEventListener("change", e => { modeDialDraft.enabled = e.target.checked; });
document.getElementById("mode-dial-cancel").addEventListener("click", () => {
  document.getElementById("mode-dial-dialog").close();
});
document.getElementById("mode-dial-save").addEventListener("click", () => {
  cfg.mode_dial = JSON.parse(JSON.stringify(modeDialDraft));
  setDirty(true);
  document.getElementById("mode-dial-dialog").close();
  renderAll();
  showToast("Applied Mode Dial — Save & Apply to activate on bridge.");
});

// ---------------------------------------------------------------------------
// STECS Thumb Roller & Encoders Preset / Customizer Dialog
// ---------------------------------------------------------------------------
function updateRollerCustomRow() {
  const role = document.getElementById("enc-roller-role").value;
  const isCustom = role === "STEP_CUSTOM";
  document.getElementById("enc-roller-up").disabled = !isCustom;
  document.getElementById("enc-roller-down").disabled = !isCustom;
  document.getElementById("enc-roller-custom-row").style.opacity = isCustom ? "1" : "0.5";
  const isStep = role.startsWith("STEP_");
  document.getElementById("enc-roller-steps").disabled = !isStep;
}

function populateRollerRoleSelect(current) {
  const sel = document.getElementById("enc-roller-role");
  sel.textContent = "";
  for (const [val, lbl, dis] of getAxisOptions()) {
    const o = document.createElement("option");
    o.value = val; o.textContent = lbl; o.disabled = !!dis;
    sel.appendChild(o);
  }
  sel.value = [...sel.options].some(o => o.value === current) ? current : "NONE";
}

function applyEncoderPresetToDialog(preset) {
  document.getElementById("enc-roller-role").value = preset.roller;
  document.getElementById("enc-roller-steps").value = String(preset.steps || 24);
  document.getElementById("enc-roller-steps-lbl").textContent = `${preset.steps || 24} steps`;
  document.getElementById("enc-roller-up").value = preset.rollerUp || "WHEEL_UP";
  document.getElementById("enc-roller-down").value = preset.rollerDown || "WHEEL_DOWN";
  document.getElementById("enc-side-up").value = preset.sideUp;
  document.getElementById("enc-side-down").value = preset.sideDown;
  document.getElementById("enc-ring-up").value = preset.ringUp;
  document.getElementById("enc-ring-down").value = preset.ringDown;
  updateRollerCustomRow();
}

function openRollerEncodersModal() {
  closeToolsPopover();
  const s = cfg.settings || {};
  const tAxes = (cfg.throttle && cfg.throttle.axes) || {};
  const tBtns = (cfg.throttle && cfg.throttle.buttons) || {};
  populateRollerRoleSelect(tAxes.ABS_Z || "NONE");
  const steps = s.roller_steps || 24;
  document.getElementById("enc-roller-steps").value = String(steps);
  document.getElementById("enc-roller-steps-lbl").textContent = `${steps} steps`;
  populateActionSelect(document.getElementById("enc-roller-up"), s.roller_up_action || "WHEEL_UP");
  populateActionSelect(document.getElementById("enc-roller-down"), s.roller_down_action || "WHEEL_DOWN");
  populateActionSelect(document.getElementById("enc-side-up"), tBtns["15"] || "NONE");
  populateActionSelect(document.getElementById("enc-side-down"), tBtns["14"] || "NONE");
  populateActionSelect(document.getElementById("enc-ring-up"), tBtns["12"] || "NONE");
  populateActionSelect(document.getElementById("enc-ring-down"), tBtns["13"] || "NONE");
  updateRollerCustomRow();
  document.getElementById("roller-encoders-dialog").showModal();
}

document.getElementById("btn-roller-encoders").addEventListener("click", openRollerEncodersModal);
document.getElementById("btn-tuning-encoders").addEventListener("click", openRollerEncodersModal);
document.getElementById("enc-roller-role").addEventListener("change", updateRollerCustomRow);
document.getElementById("enc-roller-steps").addEventListener("input", e => {
  document.getElementById("enc-roller-steps-lbl").textContent = `${e.target.value} steps`;
});
document.getElementById("btn-enc-preset-fighter").addEventListener("click", () => {
  applyEncoderPresetToDialog({ roller: "STEP_ZOOM", steps: 24, sideUp: "KB_RBRACE", sideDown: "KB_LBRACE", ringUp: "KB_PGUP", ringDown: "KB_PGDN" });
});
document.getElementById("btn-enc-preset-space").addEventListener("click", () => {
  applyEncoderPresetToDialog({ roller: "STEP_WHEEL", steps: 24, sideUp: "KB_RBRACE", sideDown: "KB_LBRACE", ringUp: "KB_T", ringDown: "KB_TAB" });
});
document.getElementById("btn-enc-preset-arcade").addEventListener("click", () => {
  applyEncoderPresetToDialog({ roller: "RY", steps: 24, sideUp: "Y", sideDown: "X", ringUp: "FLARES", ringDown: "HIGH_G" });
});
document.getElementById("roller-encoders-cancel").addEventListener("click", () => {
  document.getElementById("roller-encoders-dialog").close();
});
document.getElementById("roller-encoders-save").addEventListener("click", () => {
  cfg.settings ||= {};
  cfg.throttle ||= { buttons: {}, axes: {}, hat: "DPAD" };
  cfg.throttle.axes ||= {};
  cfg.throttle.buttons ||= {};
  const role = document.getElementById("enc-roller-role").value;
  if (role && role !== "NONE") cfg.throttle.axes.ABS_Z = role;
  else delete cfg.throttle.axes.ABS_Z;
  cfg.settings.roller_steps = Math.max(8, Math.min(64, parseInt(document.getElementById("enc-roller-steps").value || "24", 10)));
  cfg.settings.roller_up_action = document.getElementById("enc-roller-up").value;
  cfg.settings.roller_down_action = document.getElementById("enc-roller-down").value;
  const setBtn = (k, v) => { if (v && v !== "NONE") cfg.throttle.buttons[k] = v; else delete cfg.throttle.buttons[k]; };
  setBtn("15", document.getElementById("enc-side-up").value);
  setBtn("14", document.getElementById("enc-side-down").value);
  setBtn("12", document.getElementById("enc-ring-up").value);
  setBtn("13", document.getElementById("enc-ring-down").value);
  setDirty(true);
  document.getElementById("roller-encoders-dialog").close();
  renderAll();
  showToast("Applied Roller & Encoders — Save & Apply to activate on bridge.");
});

// ---------------------------------------------------------------------------
// Gladiator EVO Base & A1 Ministick Dual-Mode Dialog
// ---------------------------------------------------------------------------
function openGladiatorBaseModal() {
  closeToolsPopover();
  const s = cfg.settings || {};
  const sAxes = (cfg.stick && cfg.stick.axes) || {};
  const sBtns = (cfg.stick && cfg.stick.buttons) || {};
  document.getElementById("glad-a1-mode").value = s.a1_ministick_mode || "analog";
  document.getElementById("glad-cycle-mouse").checked = s.a1_cycle_mouse !== false;
  const ms = Number.isFinite(Number(s.mouse_speed)) ? Number(s.mouse_speed) : 14;
  document.getElementById("glad-mouse-speed").value = String(ms);
  document.getElementById("glad-mouse-speed-val").textContent = String(ms);
  populateActionSelect(document.getElementById("glad-a1-click"), sBtns["20"] || "TOGGLE_A1_MODE");
  const wSel = document.getElementById("glad-wheel-role");
  wSel.textContent = "";
  for (const [val, lbl, dis] of getAxisOptions()) {
    const o = document.createElement("option");
    o.value = val; o.textContent = lbl; o.disabled = !!dis;
    wSel.appendChild(o);
  }
  wSel.value = [...wSel.options].some(o => o.value === (sAxes.ABS_Z || "NONE")) ? (sAxes.ABS_Z || "NONE") : "NONE";
  populateActionSelect(document.getElementById("glad-en1-up"), sBtns["23"] || "NONE");
  populateActionSelect(document.getElementById("glad-en1-down"), sBtns["24"] || "NONE");
  populateActionSelect(document.getElementById("glad-sw1-up"), sBtns["25"] || "NONE");
  populateActionSelect(document.getElementById("glad-sw1-down"), sBtns["26"] || "NONE");
  document.getElementById("gladiator-base-dialog").showModal();
}

function applyGladiatorPreset(p) {
  document.getElementById("glad-a1-mode").value = p.a1Mode;
  document.getElementById("glad-a1-click").value = p.a1Click;
  document.getElementById("glad-wheel-role").value = p.wheel;
  document.getElementById("glad-en1-up").value = p.en1Up;
  document.getElementById("glad-en1-down").value = p.en1Down;
  document.getElementById("glad-sw1-up").value = p.sw1Up;
  document.getElementById("glad-sw1-down").value = p.sw1Down;
}

document.getElementById("btn-gladiator-base").addEventListener("click", openGladiatorBaseModal);
document.getElementById("btn-tuning-gladiator").addEventListener("click", openGladiatorBaseModal);
document.getElementById("btn-glad-preset-flight").addEventListener("click", () => {
  applyGladiatorPreset({ a1Mode: "analog", a1Click: "TOGGLE_A1_MODE", wheel: "STEP_TRIM", en1Up: "KB_KP_PLUS", en1Down: "KB_KP_MINUS", sw1Up: "KB_G", sw1Down: "KB_F" });
});
document.getElementById("btn-glad-preset-space").addEventListener("click", () => {
  applyGladiatorPreset({ a1Mode: "analog", a1Click: "TOGGLE_A1_MODE", wheel: "STEP_WHEEL", en1Up: "KB_RBRACE", en1Down: "KB_LBRACE", sw1Up: "KB_T", sw1Down: "KB_C" });
});
document.getElementById("btn-glad-preset-arcade").addEventListener("click", () => {
  applyGladiatorPreset({ a1Mode: "hat", a1Click: "TOGGLE_A1_MODE", wheel: "NONE", en1Up: "Y", en1Down: "X", sw1Up: "FLARES", sw1Down: "HIGH_G" });
});
document.getElementById("glad-mouse-speed").addEventListener("input", (e) => {
  document.getElementById("glad-mouse-speed-val").textContent = e.target.value;
});
document.getElementById("gladiator-base-cancel").addEventListener("click", () => {
  document.getElementById("gladiator-base-dialog").close();
});
document.getElementById("gladiator-base-save").addEventListener("click", () => {
  cfg.settings ||= {};
  cfg.stick ||= { buttons: {}, axes: {}, hat: "DPAD" };
  cfg.stick.axes ||= {};
  cfg.stick.buttons ||= {};
  cfg.settings.a1_ministick_mode = document.getElementById("glad-a1-mode").value;
  cfg.settings.a1_cycle_mouse = !!document.getElementById("glad-cycle-mouse").checked;
  cfg.settings.mouse_speed = Number(document.getElementById("glad-mouse-speed").value) || 14;
  const wheel = document.getElementById("glad-wheel-role").value;
  if (wheel && wheel !== "NONE") cfg.stick.axes.ABS_Z = wheel;
  else delete cfg.stick.axes.ABS_Z;
  const setBtn = (k, v) => { if (v && v !== "NONE") cfg.stick.buttons[k] = v; else delete cfg.stick.buttons[k]; };
  setBtn("20", document.getElementById("glad-a1-click").value);
  setBtn("23", document.getElementById("glad-en1-up").value);
  setBtn("24", document.getElementById("glad-en1-down").value);
  setBtn("25", document.getElementById("glad-sw1-up").value);
  setBtn("26", document.getElementById("glad-sw1-down").value);
  setDirty(true);
  document.getElementById("gladiator-base-dialog").close();
  renderAll();
  showToast("Applied Gladiator Base & A1 — Save & Apply to activate on bridge.");
});

