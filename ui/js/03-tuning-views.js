function evalCurvePoints(mag, points) {
  const m = Math.max(0, Math.min(1, Number(mag)));
  if (!Array.isArray(points) || !points.length) return m;
  const pts = points
    .map(p => [Math.max(0, Math.min(1, Number(p[0]))), Math.max(0, Math.min(1, Number(p[1])))])
    .filter(p => Number.isFinite(p[0]) && Number.isFinite(p[1]))
    .sort((a, b) => a[0] - b[0]);
  if (!pts.length) return m;
  if (pts[0][0] > 0) pts.unshift([0, 0]);
  if (pts[pts.length - 1][0] < 1) pts.push([1, pts[pts.length - 1][1]]);
  for (let i = 0; i < pts.length - 1; i++) {
    const [x0, y0] = pts[i];
    const [x1, y1] = pts[i + 1];
    if (m <= x1) {
      if (x1 <= x0) return y1;
      return y0 + ((m - x0) / (x1 - x0)) * (y1 - y0);
    }
  }
  return pts[pts.length - 1][1];
}

function activeCurveParams() {
  const s = cfg.settings || {};
  const role = (document.getElementById("opt-curve-axis") && document.getElementById("opt-curve-axis").value) || "global";
  const ov = (role !== "global" && cfg.axis_curves && cfg.axis_curves[role]) || {};
  const points = (Array.isArray(ov.points) && ov.points.length >= 2) ? ov.points : null;
  return {
    role,
    dz: Number(ov.deadzone ?? s.deadzone ?? 0.04),
    expo: Number(ov.expo ?? s.expo ?? 1.25),
    negExpo: (typeof ov.neg_expo === "number") ? ov.neg_expo : null,
    sat: Number(ov.saturation ?? 1.0),
    smooth: Number(ov.smoothing ?? s.axis_smoothing ?? 0.0),
    points,
    isOverride: role !== "global" && Boolean(cfg.axis_curves && cfg.axis_curves[role]),
  };
}

function drawCurve() {
  const { dz, expo, negExpo, sat, points } = activeCurveParams();
  const W = 140, H = 84;
  document.getElementById("dz-rect").setAttribute("width", (dz * W).toFixed(1));
  const buildPath = (expVal) => {
    const pts = [];
    for (let i = 0; i <= 35; i++) {
      const x = i / 35;
      let y = 0;
      if (x >= dz) {
        const m = Math.min(1, (x - dz) / Math.max(1e-6, 1 - dz));
        y = (points ? evalCurvePoints(m, points) : Math.pow(m, expVal)) * sat;
      }
      pts.push((i === 0 ? "M" : "L") + (x * W).toFixed(1) + "," + (H - y * H).toFixed(1));
    }
    return pts.join(" ");
  };
  document.getElementById("curve-path").setAttribute("d", buildPath(expo));
  const negPath = document.getElementById("curve-neg-path");
  if (negPath) {
    if (!points && negExpo !== null && Math.abs(negExpo - expo) > 0.01) {
      negPath.setAttribute("d", buildPath(negExpo));
      negPath.style.display = "";
    } else {
      negPath.style.display = "none";
    }
  }
}

function updateModeUI() {
  const mode = currentOutputMode();
  const isTm = mode === "thrustmaster";
  const isHotas = mode === "hotas";
  document.querySelectorAll(".xbox-only-ctrl").forEach(el => {
    el.classList.toggle("mode-inactive", isTm || isHotas);
  });
  const game = GAMES[currentGameId()];
  const rec = game.recommended_mode === "thrustmaster" ? "T.Flight Hotas 4" : "Xbox 360 + KB";
  document.getElementById("mode-hint").textContent = isHotas
    ? `Combined Virtual HOTAS active: 1 unified 32-button, 8-axis joystick + Virtual Keyboard & Mouse Wheel. Ideal for sims that only read Controller #1 or split throttles.`
    : isTm
      ? `T.Flight Hotas 4 active: true analog Throttle & Rudder (Rz), 1 Hat, and Buttons 1–12 + Virtual Keyboard. (Recommended for ${game.name}: ${rec})`
      : `Xbox 360 + KB active: split LT/RT throttle, digital LB/RB twist yaw, and dual-stick Camera RX/RY. (Recommended for ${game.name}: ${rec})`;
}

function renderSettings() {
  const s = cfg.settings || {};
  document.getElementById("opt-game").value = currentGameId();
  document.getElementById("opt-mode").value = s.output_mode || "xbox";
  document.getElementById("opt-stick-model").value = (HARDWARE_MODELS[s.stick_model] ? s.stick_model : "gladiator_scg_rh");
  document.getElementById("opt-throttle-model").value = (HARDWARE_MODELS[s.throttle_model] ? s.throttle_model : "stecs_mini");
  document.getElementById("opt-aux-model").value = (HARDWARE_MODELS[s.aux_model] ? s.aux_model : "none");
  document.getElementById("opt-grab").checked = !!s.grab;
  document.getElementById("opt-cutoff").checked = !!s.throttle_idle_cutoff;
  document.getElementById("opt-smarthg").checked = !!s.smart_high_g;
  document.getElementById("opt-invy").checked = !!s.invert_y;
  document.getElementById("opt-invry").checked = !!s.invert_ry;
  document.getElementById("opt-invthr").checked = !!s.invert_throttle;
  document.getElementById("opt-invrud").checked = !!s.invert_rudder;
  document.getElementById("opt-autoswitch").checked = !!s.auto_switch;
  document.getElementById("opt-osd").checked = s.osd_notifications !== false;
  document.getElementById("opt-audio-cues").checked = !!s.audio_cues;
  document.getElementById("opt-audio-theme").value = s.audio_theme || "fighter";
  document.getElementById("opt-reactive-leds").checked = !!s.reactive_leds;
  const stEl = document.getElementById("opt-led-stealth");
  if (stEl) stEl.checked = !!s.led_stealth_off;
  if (typeof syncBarStealthBtn === "function") syncBarStealthBtn();
  if (typeof updateActiveProfilePill === "function") updateActiveProfilePill();
  if (typeof renderStecsGaugeMarkers === "function") renderStecsGaugeMarkers();
  const idsEl = document.getElementById("opt-reactive-led-ids");
  if (idsEl) idsEl.value = s.reactive_led_ids || String(Number.isFinite(Number(s.reactive_led_id)) ? Number(s.reactive_led_id) : "0, 10");
  const idEl = document.getElementById("opt-reactive-led-id");
  if (idEl) idEl.value = String(Number.isFinite(Number(s.reactive_led_id)) ? Number(s.reactive_led_id) : 10);
  document.getElementById("opt-opentrack").checked = !!s.opentrack_enabled;
  document.getElementById("opt-opentrack-port").value = String(Number(s.opentrack_port) || 4242);
  document.getElementById("opt-opentrack-target").value = s.opentrack_target || "camera";
  document.getElementById("opt-trim-step").value = String(Number(s.trim_step) || 0.025);
  document.getElementById("opt-sim-telemetry").checked = !!s.sim_telemetry_enabled;
  document.getElementById("opt-sim-telemetry-port").value = String(Number(s.sim_telemetry_port) || 47895);
  document.getElementById("opt-elite-status-path").value = s.elite_status_path || "";
  const scEl = document.getElementById("opt-sc-log-path");
  if (scEl) scEl.value = s.sc_log_path || "";
  const wp = document.getElementById("btn-wizard-pill");
  const hasStickBtns = cfg.stick && cfg.stick.buttons && Object.keys(cfg.stick.buttons).length > 0;
  if (wp) wp.style.display = (s.onboarding_done || hasStickBtns) ? "none" : "inline-flex";
  const sm = s.throttle_split_mode || "combined";
  document.getElementById("opt-split-mode").value = sm;
  document.getElementById("opt-split-right-role").value = s.split_right_role || "AUX_SLIDER";
  document.getElementById("split-right-role-wrap").style.display = (sm === "right_aux") ? "inline-flex" : "none";
  const { role, dz, expo: ex, sat, points, isOverride } = activeCurveParams();
  document.getElementById("opt-dz").value = dz;
  document.getElementById("lbl-dz").textContent = Math.round(dz * 100) + "%";
  const expoEl = document.getElementById("opt-expo");
  expoEl.value = ex;
  expoEl.disabled = Boolean(points);
  document.getElementById("lbl-expo").textContent = points ? `Custom (${points.length} pts)` : Number(ex).toFixed(2);
  const satEl = document.getElementById("opt-sat");
  if (satEl) {
    satEl.value = sat;
    satEl.disabled = (role === "global");
    document.getElementById("lbl-sat").textContent = Math.round(sat * 100) + "%";
  }
  const smEl = document.getElementById("opt-smooth");
  if (smEl) {
    const smVal = Number(activeCurveParams().smooth || 0);
    smEl.value = smVal;
    document.getElementById("lbl-smooth").textContent = smVal > 0 ? Math.round(smVal * 100) + "%" : "off";
  }
  const negExpoEl = document.getElementById("opt-neg-expo");
  if (negExpoEl) {
    const curNeg = activeCurveParams().negExpo;
    negExpoEl.disabled = (role === "global" || Boolean(points));
    negExpoEl.value = curNeg !== null ? curNeg : ex;
    document.getElementById("lbl-neg-expo").textContent = (role === "global" || curNeg === null) ? "sym" : Number(curNeg).toFixed(2);
  }
  const rstBtn = document.getElementById("btn-curve-reset");
  if (rstBtn) {
    rstBtn.disabled = !isOverride;
    rstBtn.textContent = isOverride ? `Reset ${role}` : "Reset Axis";
  }
  const tw = s.twist_threshold ?? 0.30;
  document.getElementById("opt-twist").value = tw;
  document.getElementById("lbl-twist").textContent = Math.round(tw * 100) + "%";
  const tc = s.throttle_center ?? 0.50;
  document.getElementById("opt-tcenter").value = tc;
  document.getElementById("lbl-tcenter").textContent = Math.round(tc * 100) + "%";
  const tdb = s.throttle_deadband ?? 0.05;
  document.getElementById("opt-tdb").value = tdb;
  document.getElementById("lbl-tdb").textContent = Math.round(tdb * 100) + "%";
  updateDetentAndDialBarButtons();
  updateModeUI();
  drawCurve();
}

function findBindingConflicts() {
  const issues = [];
  const axisTargets = {};
  const hatSides = [];
  const btnActionMap = { normal: {}, shift: {} };

  for (const side of ["stick", "throttle", "aux"]) {
    const dev = cfg[side] || {};
    const btns = dev.buttons || {};
    for (const [b, act] of Object.entries(btns)) {
      if (!act || act === "NONE") continue;
      (btnActionMap.normal[act] ||= []).push(`${side.toUpperCase()} B${b}`);
    }
    const sbtns = dev.shift_buttons || {};
    for (const [b, act] of Object.entries(sbtns)) {
      if (!act || act === "NONE") continue;
      (btnActionMap.shift[act] ||= []).push(`${side.toUpperCase()} Shift+B${b}`);
    }
    for (const [ax, role] of Object.entries(dev.axes || {})) {
      if (!role || role === "NONE") continue;
      (axisTargets[role] ||= []).push(`${side.toUpperCase()} ${ax}`);
    }
    if (dev.hat && dev.hat !== "NONE") hatSides.push(`${side.toUpperCase()} (${dev.hat})`);

    // Duplicate PDF slots pointing to the same physical button on the same device
    const slotByBtn = {};
    const pslots = (cfg.pdf_slots && cfg.pdf_slots[side]) || {};
    for (const [sid, meta] of Object.entries(pslots)) {
      if (meta && meta.type === "btn" && meta.btn) {
        const k = String(meta.btn);
        (slotByBtn[k] ||= []).push(sid);
      }
    }
    for (const [b, sids] of Object.entries(slotByBtn)) {
      if (sids.length > 1) {
        issues.push(`${side.toUpperCase()} B${b} is linked to multiple UI slots (${sids.join(", ")})`);
      }
    }
  }

  for (const [role, srcs] of Object.entries(axisTargets)) {
    if (srcs.length > 1 && role !== "THROTTLE") {
      issues.push(`Axis role ${role} assigned on multiple inputs: ${srcs.join(", ")}`);
    }
  }
  for (const [layer, map] of Object.entries(btnActionMap)) {
    for (const [act, srcs] of Object.entries(map)) {
      if (srcs.length > 1) {
        issues.push(`[${layer}] ${act} mapped ${srcs.length}x: ${srcs.join(", ")}`);
      }
    }
  }
  return issues;
}

function renderConflicts() {
  const pill = document.getElementById("conflict-pill");
  const panel = document.getElementById("conflict-panel");
  if (!pill || !panel) return;
  const issues = findBindingConflicts();
  if (!issues.length || activeView === "hw") {
    pill.style.display = "none";
    panel.style.display = "none";
    return;
  }
  pill.style.display = "inline-flex";
  pill.textContent = `${issues.length} Overlap${issues.length === 1 ? "" : "s"}`;
  if (!conflictPanelOpen) {
    panel.style.display = "none";
    return;
  }
  panel.textContent = "";
  const hdr = document.createElement("div");
  hdr.style.cssText = "display:flex;justify-content:space-between;align-items:center;font-weight:700;";
  const title = document.createElement("span");
  title.textContent = `Shared / Overlapping Bindings (${issues.length}):`;
  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "small";
  closeBtn.textContent = "Hide";
  closeBtn.addEventListener("click", () => { conflictPanelOpen = false; renderConflicts(); });
  hdr.append(title, closeBtn);
  const ul = document.createElement("ul");
  ul.className = "conflict-list";
  for (const msg of issues) {
    const li = document.createElement("li");
    li.textContent = msg;
    ul.appendChild(li);
  }
  panel.append(hdr, ul);
  panel.style.display = "flex";
}

function renderDetectBanner() {
  const banner = document.getElementById("detect-banner");
  const txt = document.getElementById("detect-text");
  if (!banner || !txt) return;
  if (activeView === "hw") {
    banner.style.display = "none";
    return;
  }
  const s = cfg.settings || {};
  const diffs = [];
  for (const [slot, settingKey] of [["stick", "stick_model"], ["throttle", "throttle_model"], ["aux", "aux_model"]]) {
    const det = detectedModels && detectedModels[slot];
    if (det && HARDWARE_MODELS[det] && det !== (s[settingKey] || "none")) {
      diffs.push([slot, settingKey, det, HARDWARE_MODELS[det].name]);
    }
  }
  const sig = diffs.map(d => `${d[0]}:${d[2]}`).join("|");
  if (!diffs.length || sig === dismissedDetect) {
    banner.style.display = "none";
    return;
  }
  banner.dataset.sig = sig;
  txt.textContent = "Detected USB VKB hardware: " + diffs.map(d => `${d[0].toUpperCase()} -> ${d[3]}`).join(" | ");
  banner.style.display = "flex";
}

function updateCalUI() {
  const statusEl = document.getElementById("cal-status");
  const btnStart = document.getElementById("btn-cal-start");
  const btnCenter = document.getElementById("btn-cal-center");
  const btnApply = document.getElementById("btn-cal-apply");
  if (!statusEl || !btnStart) return;
  const calCount = Object.values(cfg.axis_cal || {}).reduce((acc, m) => acc + Object.keys(m || {}).length, 0);
  if (calActive) {
    const seen = Object.keys(calStats).length;
    btnStart.textContent = "Cancel Calibration";
    btnCenter.style.display = "inline-flex";
    btnApply.style.display = "inline-flex";
    statusEl.textContent = `Recording min/max (${seen} axes seen) — sweep full range, release to center, then Capture Centers & Apply.`;
    statusEl.style.color = "var(--accent)";
  } else {
    btnStart.textContent = "Start Calibration";
    btnCenter.style.display = "none";
    btnApply.style.display = "none";
    statusEl.textContent = calCount ? `${calCount} calibrated axis${calCount === 1 ? "" : "es"} active` : "No custom calibration";
    statusEl.style.color = calCount ? "var(--ok)" : "var(--muted)";
  }
}

function updateAuditPill() {
  const pill = document.getElementById("btn-audit-pill");
  if (!pill || !cfg) return;
  const game = GAMES[currentGameId()] || GAMES.ac8;
  const active = new Set();
  const auxOn = cfg.settings && cfg.settings.aux_model && cfg.settings.aux_model !== "none";
  const sides = auxOn ? ["stick", "throttle", "aux"] : ["stick", "throttle"];
  for (const s of sides) {
    const dev = cfg[s] || {};
    for (const v of Object.values(dev.buttons || {})) if (v && v !== "NONE") active.add(v);
    for (const v of Object.values(dev.shift_buttons || {})) if (v && v !== "NONE") active.add(v);
    for (const v of Object.values(dev.axes || {})) if (v && v !== "NONE") active.add(v);
    if (dev.hat && dev.hat !== "NONE") active.add(dev.hat);
    for (const r of Object.values((cfg.tempo && cfg.tempo[s]) || {})) {
      if (r && r.short && r.short !== "NONE") active.add(r.short);
      if (r && r.long && r.long !== "NONE") active.add(r.long);
    }
  }
  for (const z of ((cfg.throttle_detents || {}).zones || [])) {
    if (z && z.action && z.action !== "NONE") active.add(z.action);
  }
  for (const b of (cfg.axis_bands || [])) {
    if (b && b.enabled !== false && b.action && b.action !== "NONE") active.add(b.action);
  }
  const checklist = game.checklist || [];
  let missing = 0;
  for (const [, keys] of checklist) {
    if (!keys.some(k => active.has(k))) missing += 1;
  }
  let boundBtns = 0, totalBtns = 0;
  for (const s of ["stick", "throttle"]) {
    const dev = cfg[s] || {};
    const btns = new Set();
    for (const meta of Object.values((cfg.pdf_slots && cfg.pdf_slots[s]) || {})) {
      if (meta && meta.type === "btn" && meta.btn) btns.add(String(meta.btn));
    }
    for (const b of Object.keys(dev.buttons || {})) btns.add(String(b));
    for (const b of Object.keys(dev.shift_buttons || {})) btns.add(String(b));
    totalBtns += btns.size;
    for (const b of btns) {
      const n = (dev.buttons || {})[b];
      const sh = (dev.shift_buttons || {})[b];
      const tr = ((cfg.tempo && cfg.tempo[s]) || {})[b];
      if ((n && n !== "NONE") || (sh && sh !== "NONE") || (tr && (tr.short || tr.long))) boundBtns += 1;
    }
  }
  const pct = totalBtns ? Math.round((boundBtns / totalBtns) * 100) : 0;
  const covered = checklist.length - missing;
  if (missing > 0) {
    pill.textContent = `Audit ${pct}% (${missing} missing)`;
    pill.className = "pill warn";
  } else {
    pill.textContent = `Audit ${pct}%`;
    pill.className = "pill on";
  }
}

function renderAll() {
  if (!cfg.aux) cfg.aux = { buttons: {}, shift_buttons: {}, axes: {}, hat: "DPAD" };
  renderSettings();
  renderChecklist();
  renderConflicts();
  updateAuditPill();
  renderDetectBanner();
  updateCalUI();

  const s = cfg.settings || {};
  const stickModel = HARDWARE_MODELS[s.stick_model] ? s.stick_model : "gladiator_scg_rh";
  const throttleModel = HARDWARE_MODELS[s.throttle_model] ? s.throttle_model : "stecs_mini";
  const auxModel = HARDWARE_MODELS[s.aux_model] ? s.aux_model : "none";

  document.getElementById("tab-stick").textContent = HARDWARE_MODELS[stickModel].tabLabel;
  document.getElementById("tab-throttle").textContent = HARDWARE_MODELS[throttleModel].tabLabel;
  document.getElementById("tab-aux").textContent = HARDWARE_MODELS[auxModel].tabLabel;

  const stEl = document.getElementById("sheet-stick");
  const stDef = HARDWARE_MODELS[stickModel];
  stEl.classList.remove("deck-mode");
  const stBoxes = stDef.diagram === "gladiator" ? GLADIATOR_BOXES : (diagramBoxes[stDef.diagram] || []);
  renderSheet("stick", stBoxes, stEl, stDef.diagram);

  const thEl = document.getElementById("sheet-throttle");
  const extEl = document.getElementById("stecs-ext-deck");
  const thDef = HARDWARE_MODELS[throttleModel];
  thEl.classList.remove("deck-mode");
  const thBoxes = thDef.diagram === "stecs" ? STECS_BOXES : (diagramBoxes[thDef.diagram] || []);
  renderSheet("throttle", thBoxes, thEl, thDef.diagram);

  extEl.textContent = "";
  if (thDef.extDiagrams && thDef.extDiagrams.length) {
    for (const [extKey, extTitle] of thDef.extDiagrams) {
      const hdr = document.createElement("div");
      hdr.className = "ext-pane-hdr";
      hdr.textContent = extTitle;
      const sub = document.createElement("div");
      sub.id = `sheet-${extKey}`;
      sub.className = "sheet";
      extEl.append(hdr, sub);
      renderSheet("throttle", diagramBoxes[extKey] || [], sub, extKey);
    }
  } else {
    extEl.style.display = "none";
  }

  const auxEl = document.getElementById("sheet-aux");
  const auxDef = HARDWARE_MODELS[auxModel];
  if (auxDef.mode === "diagram" && auxDef.diagram) {
    auxEl.classList.remove("deck-mode");
    renderSheet("aux", diagramBoxes[auxDef.diagram] || [], auxEl, auxDef.diagram);
  } else {
    auxEl.classList.add("deck-mode");
    renderDeck("aux", auxModel, auxEl);
  }
  if (activeView !== "hw") setViewMode(activeView);
}

function showToast(msg, warn = false) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.className = "toast" + (warn ? " warn" : "");
  t.style.display = "block";
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.style.display = "none"; }, 2400);
}

function updatePauseBtn(paused) {
  const b = document.getElementById("btn-pause");
  b.textContent = paused ? "Resume Virtual Pad" : "Pause Virtual Pad";
  b.classList.toggle("danger-text", paused);
}

function updateBridgeUI(running, paused, grabbed, mode) {
  const p = document.getElementById("bridge-pill");
  const btn = document.getElementById("btn-bridge");
  const m = mode === "hotas" ? "Virtual HOTAS" : (mode === "thrustmaster" ? "TM HOTAS" : "Xbox+KB");
  if (!running) {
    p.textContent = "Bridge: Stopped"; p.title = "Bridge stopped"; p.className = "pill bad"; btn.textContent = "Start Bridge";
  } else if (paused) {
    p.textContent = "Bridge: Paused"; p.title = "Virtual pad paused"; p.className = "pill warn"; btn.textContent = "Stop Bridge";
  } else {
    p.textContent = `Bridge: ${m}`;
    p.title = `Bridge running: ${m}${grabbed ? " (raw VKB grabbed)" : ""}`;
    p.className = "pill ok"; btn.textContent = "Stop Bridge";
  }
}

let activeProfileName = "";

function updateActiveProfilePill(name) {
  if (typeof name === "string") activeProfileName = name;
  const pill = document.getElementById("active-profile-pill");
  if (!pill) return;
  if (activeProfileName) {
    pill.textContent = `Profile: ${activeProfileName}`;
    pill.title = `Loaded profile: ${activeProfileName}`;
  } else {
    const g = (typeof GAMES !== "undefined" && GAMES[currentGameId()]) ? GAMES[currentGameId()].name : "Custom";
    pill.textContent = g;
    pill.title = `Active game preset: ${g}`;
  }
}

function syncBarStealthBtn() {
  const btn = document.getElementById("btn-bar-stealth");
  if (!btn) return;
  const stealth = Boolean(cfg.settings && cfg.settings.led_stealth_off);
  btn.classList.toggle("stealth-on", stealth);
  btn.textContent = stealth ? "LEDs: Off" : "LEDs";
  btn.title = stealth
    ? "Stealth Mode active (LEDs muted) — click to restore factory LEDs"
    : "1-click Stealth Mode: mute all VKB controller LEDs (RAM-only)";
}

function renderStecsGaugeMarkers() {
  const host = document.getElementById("stecs-gauge-markers");
  if (!host) return;
  host.textContent = "";
  const td = cfg.throttle_detents || {};
  const zones = Array.isArray(td.zones) ? td.zones : (Array.isArray(td.detents) ? td.detents : []);
  for (const z of zones) {
    const pos = Number(z && z.pos);
    if (!Number.isFinite(pos)) continue;
    const pct = Math.max(0, Math.min(100, pos * 100));
    const mk = document.createElement("div");
    mk.className = "stecs-gauge-marker";
    mk.style.left = `${pct.toFixed(1)}%`;
    mk.setAttribute("data-label", (z.name || "").slice(0, 10));
    mk.title = `${z.name || "Detent"} at ${Math.round(pct)}%`;
    host.appendChild(mk);
  }
}

function updateStecsMiniGauge(data) {
  const wrap = document.getElementById("stecs-mini-gauge");
  if (!wrap || wrap.style.display === "none") return;
  const rawThr = (data && data.axes_raw && data.axes_raw.throttle) || {};
  const keys = Object.keys(rawThr);
  let norm = 0;
  if (keys.length) {
    const vals = keys.map(k => {
      const info = rawThr[k];
      return (info && info.max > info.min) ? Math.max(0, Math.min(1, (info.val - info.min) / (info.max - info.min))) : 0;
    });
    const axKey = rawThr.ABS_Y ? "ABS_Y" : (rawThr.ABS_Z ? "ABS_Z" : keys[0]);
    const info = rawThr[axKey];
    norm = (info && info.max > info.min) ? Math.max(0, Math.min(1, (info.val - info.min) / (info.max - info.min))) : vals[0];
    if (cfg.settings && cfg.settings.invert_throttle) norm = 1 - norm;
  }
  const pct = Math.round(norm * 100);
  const fill = document.getElementById("stecs-gauge-fill");
  const pctEl = document.getElementById("stecs-gauge-pct");
  const detEl = document.getElementById("stecs-gauge-detent");
  if (fill) fill.style.width = `${pct}%`;
  if (pctEl) pctEl.textContent = `${pct}%`;
  if (detEl) {
    const activeNames = (data && Array.isArray(data.active_detents) && data.active_detents) || [];
    if (fill) fill.classList.toggle("detent-active", activeNames.length > 0);
    if (activeNames.length) {
      detEl.textContent = activeNames.join(", ");
      detEl.classList.add("active");
    } else if (pct <= 2) {
      detEl.textContent = "Idle";
      detEl.classList.remove("active");
    } else if (pct >= 98) {
      detEl.textContent = "Full";
      detEl.classList.remove("active");
    } else {
      detEl.textContent = "Cruise";
      detEl.classList.remove("active");
    }
  }
}

document.getElementById("btn-bar-stealth")?.addEventListener("click", async () => {
  cfg.settings ||= {};
  const nextStealth = !cfg.settings.led_stealth_off;
  cfg.settings.led_stealth_off = nextStealth;
  const stCb = document.getElementById("opt-led-stealth");
  if (stCb) stCb.checked = nextStealth;
  syncBarStealthBtn();
  setDirty(true);
  try {
    const payload = nextStealth
      ? { action: "off", led_ids: "0, 1, 2, 10, 11" }
      : { action: "factory_restore" };
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await res.json();
    showToast(nextStealth
      ? `Stealth ON — LEDs muted on ${d.devices_updated || 0} controller(s)`
      : `Stealth OFF — restored factory LEDs on ${d.devices_updated || 0} controller(s)`);
  } catch (e) {
    showToast("LED toggle failed: " + e.message, true);
  }
});

document.getElementById("btn-stecs-gauge-detents")?.addEventListener("click", () => {
  document.getElementById("btn-bar-detents")?.click();
});

async function refreshProfiles() {
  const res = await fetch("/api/profiles");
  const names = await res.json();
  cachedProfiles = names;
  const sel = document.getElementById("profile-select");
  sel.textContent = "";
  const first = document.createElement("option");
  first.value = ""; first.textContent = "Load Profile…";
  sel.appendChild(first);
  for (const n of names) {
    const o = document.createElement("option");
    o.value = n; o.textContent = n; sel.appendChild(o);
  }
  return names;
}

async function load() {
  const [cfgRes, diagRes] = await Promise.all([fetch("/api/config"), fetch("/api/diagrams")]);
  cfg = await cfgRes.json();
  if (diagRes.ok) diagramBoxes = await diagRes.json();
  setDirty(false);
  updateArmBanner();
  renderAll();
  const viewParam = new URLSearchParams(window.location.search).get("view");
  if (viewParam && ["stick", "throttle", "aux", "both", "hw"].includes(viewParam)) {
    setViewMode(viewParam);
  }
  refreshProfiles();
  const modalParam = new URLSearchParams(window.location.search).get("modal");
  if (modalParam === "tester") openTesterModal();
  else if (modalParam === "sim-export") openSimExportModal();
  else if (modalParam === "setup") openSetupModal();
  else if (modalParam === "share") openShareCodeModal();
  else if (modalParam === "led-palette") openLedPaletteModal();
  else if (modalParam === "diff") openProfileDiffModal();
  else if (modalParam === "axis-bands") openAxisBandsModal();
  else if (modalParam === "audio-cues") openAudioCuesModal();
  else if (modalParam === "wizard") openWizardModal();
  else if (modalParam === "library") openProfileLibraryModal();
  else if (modalParam === "matrix") openBindingMatrixModal();
  else if (modalParam === "external-import") openExternalImportModal();
  else if (modalParam === "snapshots") openSnapshotsModal();
  else if (modalParam === "audit") openAuditModal();
  else if (modalParam === "shortcuts") openShortcutsModal();
  else if (modalParam === "custom-labels") openCustomLabelsModal();
  else if (modalParam === "obs-hud") openObsHudModal();
  else if (modalParam === "about") openAboutModal();
  else if (modalParam === "kneeboard") {
    buildKneeboardDOM(document.getElementById("kneeboard-body"));
    setKneeboardViewMode("table");
    document.getElementById("kneeboard-dialog").showModal();
  } else if (modalParam === "kneeboard-diagram") {
    buildKneeboardDOM(document.getElementById("kneeboard-body"));
    setKneeboardViewMode("diagram");
    document.getElementById("kneeboard-dialog").showModal();
  }
  resetHistoryBaseline();
}

document.getElementById("opt-game").addEventListener("change", e => {
  cfg.settings.game = e.target.value;
  setDirty(true);
  renderAll();
});
document.getElementById("opt-mode").addEventListener("change", e => {
  cfg.settings.output_mode = e.target.value;
  setDirty(true);
  renderAll();
});
document.getElementById("btn-game-preset").addEventListener("click", async () => {
  const gid = currentGameId();
  const game = GAMES[gid];
  const recLabel = game.recommended_mode === "thrustmaster" ? "Thrustmaster T.Flight HOTAS" : "Xbox 360 + Keyboard";
  const ok = await showModal({
    title: `Load ${game.name} Preset`,
    message: `Apply starter bindings and switch Output Mode to ${recLabel}? Your physical button slot layout stays intact, and saved profiles are untouched until Save & Apply.`,
    okLabel: "Load Preset",
  });
  if (!ok) return;
  cfg.settings.game = gid;
  cfg.settings.output_mode = game.preset.output_mode;
  cfg.stick = JSON.parse(JSON.stringify(game.preset.stick));
  cfg.throttle = JSON.parse(JSON.stringify(game.preset.throttle));
  setDirty(true);
  renderAll();
  showToast(`Loaded ${game.name} preset (${recLabel})`);
});
document.getElementById("opt-stick-model").addEventListener("change", e => {
  cfg.settings.stick_model = e.target.value;
  setDirty(true);
  renderAll();
});
document.getElementById("opt-throttle-model").addEventListener("change", e => {
  cfg.settings.throttle_model = e.target.value;
  setDirty(true);
  renderAll();
});
document.getElementById("opt-aux-model").addEventListener("change", e => {
  cfg.settings.aux_model = e.target.value;
  setDirty(true);
  renderAll();
});
document.getElementById("opt-grab").addEventListener("change", e => { cfg.settings.grab = e.target.checked; setDirty(true); });
document.getElementById("opt-cutoff").addEventListener("change", e => { cfg.settings.throttle_idle_cutoff = e.target.checked; setDirty(true); });
document.getElementById("opt-smarthg").addEventListener("change", e => { cfg.settings.smart_high_g = e.target.checked; setDirty(true); });
document.getElementById("opt-invy").addEventListener("change", e => { cfg.settings.invert_y = e.target.checked; setDirty(true); });
document.getElementById("opt-invry").addEventListener("change", e => { cfg.settings.invert_ry = e.target.checked; setDirty(true); });
document.getElementById("opt-invthr").addEventListener("change", e => { cfg.settings.invert_throttle = e.target.checked; setDirty(true); });
document.getElementById("opt-invrud").addEventListener("change", e => { cfg.settings.invert_rudder = e.target.checked; setDirty(true); });
document.getElementById("opt-autoswitch").addEventListener("change", e => { cfg.settings.auto_switch = e.target.checked; setDirty(true); });
document.getElementById("opt-osd").addEventListener("change", e => { cfg.settings.osd_notifications = e.target.checked; setDirty(true); });
document.getElementById("opt-audio-cues").addEventListener("change", e => { cfg.settings.audio_cues = e.target.checked; setDirty(true); });
document.getElementById("opt-audio-theme").addEventListener("change", e => { cfg.settings.audio_theme = e.target.value; setDirty(true); });
const FLIGHT_CURVE_PRESETS = {
  linear: { deadzone: 0.02, expo: 1.0, neg_expo: null, saturation: 1.0 },
  aar: { deadzone: 0.03, expo: 1.85, neg_expo: 1.65, saturation: 0.90 },
  gunner: { deadzone: 0.02, expo: 1.60, neg_expo: null, saturation: 0.85 },
  arcade: { deadzone: 0.04, expo: 0.90, neg_expo: 1.15, saturation: 1.0 },
  heli: { deadzone: 0.01, expo: 1.45, neg_expo: null, saturation: 1.0 },
  hover: { deadzone: 0.05, expo: 2.10, neg_expo: null, saturation: 0.80 },
};
document.getElementById("opt-curve-preset").addEventListener("change", e => {
  const p = FLIGHT_CURVE_PRESETS[e.target.value];
  if (!p) return;
  const { role } = activeCurveParams();
  if (role === "global") {
    cfg.settings.deadzone = p.deadzone;
    cfg.settings.expo = p.expo;
  } else {
    cfg.axis_curves ||= {};
    cfg.axis_curves[role] = {
      deadzone: p.deadzone,
      expo: p.expo,
      saturation: p.saturation,
      ...(p.neg_expo !== null ? { neg_expo: p.neg_expo } : {}),
    };
  }
  e.target.value = "";
  setDirty(true);
  renderSettings();
  showToast("Applied flight curve preset!");
});
document.getElementById("opt-neg-expo").addEventListener("input", e => {
  const v = parseFloat(e.target.value);
  _writeActiveCurveField("neg_expo", v);
  document.getElementById("lbl-neg-expo").textContent = v.toFixed(2);
  setDirty(true);
  renderSettings();
});
document.getElementById("opt-reactive-leds").addEventListener("change", e => { cfg.settings.reactive_leds = e.target.checked; setDirty(true); });
document.getElementById("opt-led-stealth")?.addEventListener("change", async e => {
  const on = e.target.checked;
  cfg.settings.led_stealth_off = on;
  setDirty(true);
  try {
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(on ? { action: "off", led_ids: "0, 1, 2, 10, 11" } : { action: "restore", led_ids: cfg.settings.reactive_led_ids || "0, 10" }),
    });
    const d = await res.json();
    showToast(on ? `Stealth Mode ON — LEDs off (${d.devices_updated} device(s)). Save & Apply to persist.` : `Stealth Mode OFF — LEDs restored (${d.devices_updated} device(s)).`);
  } catch {}
});
document.getElementById("opt-reactive-led-ids")?.addEventListener("change", e => {
  const raw = e.target.value.trim() || "0, 10";
  cfg.settings.reactive_led_ids = raw;
  const firstNum = parseInt(raw.split(/[\s,;]+/)[0], 10);
  if (Number.isFinite(firstNum)) {
    cfg.settings.reactive_led_id = Math.max(0, Math.min(127, firstNum));
    const hid = document.getElementById("opt-reactive-led-id");
    if (hid) hid.value = String(cfg.settings.reactive_led_id);
  }
  setDirty(true);
});
document.getElementById("btn-leds-off-now")?.addEventListener("click", async () => {
  try {
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "off", led_ids: "0, 1, 2, 10, 11" }),
    });
    const d = await res.json();
    showToast(d.devices_updated > 0 ? `Turned off LEDs on ${d.devices_updated} controller(s)!` : "Sent RAM LED Off (0 controllers detected).");
  } catch (err) {
    showToast("All Off failed: " + err.message, true);
  }
});
document.getElementById("btn-leds-factory-now")?.addEventListener("click", async () => {
  try {
    const stCb = document.getElementById("opt-led-stealth");
    if (stCb && stCb.checked) {
      stCb.checked = false;
      cfg.settings.led_stealth_off = false;
      setDirty(true);
    }
    const res = await fetch("/api/leds/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "factory_restore" }),
    });
    const d = await res.json();
    showToast((d.devices_updated || 0) > 0 ? `Restored factory NVRAM LEDs on ${d.devices_updated} controller(s)!` : "Factory LED restore sent (0 controllers detected).");
  } catch (err) {
    showToast("Factory LED restore failed: " + err.message, true);
  }
});
document.getElementById("opt-opentrack").addEventListener("change", e => { cfg.settings.opentrack_enabled = e.target.checked; setDirty(true); });
document.getElementById("opt-opentrack-port").addEventListener("change", e => { cfg.settings.opentrack_port = Math.max(1024, Math.min(65535, Number(e.target.value) || 4242)); setDirty(true); });
document.getElementById("opt-opentrack-target").addEventListener("change", e => { cfg.settings.opentrack_target = e.target.value; setDirty(true); });
document.getElementById("opt-trim-step").addEventListener("change", e => { cfg.settings.trim_step = Math.max(0.005, Math.min(0.15, Number(e.target.value) || 0.025)); setDirty(true); });
document.getElementById("opt-sim-telemetry").addEventListener("change", e => { cfg.settings.sim_telemetry_enabled = e.target.checked; setDirty(true); });
document.getElementById("opt-sim-telemetry-port").addEventListener("change", e => { cfg.settings.sim_telemetry_port = Math.max(1024, Math.min(65535, Number(e.target.value) || 47895)); setDirty(true); });
document.getElementById("opt-elite-status-path").addEventListener("change", e => { cfg.settings.elite_status_path = e.target.value.trim(); setDirty(true); });
const _scLogEl = document.getElementById("opt-sc-log-path");
if (_scLogEl) {
  _scLogEl.addEventListener("change", e => { cfg.settings.sc_log_path = e.target.value.trim(); setDirty(true); });
}
document.getElementById("btn-dcs-export-lua").addEventListener("click", () => {
  const a = document.createElement("a");
  a.href = "/api/sim-telemetry/dcs-lua";
  a.download = "VKB-FlightDeck-Export.lua";
  a.click();
});
const _msfsBtn = document.getElementById("btn-msfs-bridge");
if (_msfsBtn) {
  _msfsBtn.addEventListener("click", () => {
    const a = document.createElement("a");
    a.href = "/api/sim-telemetry/msfs-bridge";
    a.download = "VKB-FlightDeck-MSFS-Bridge.py";
    a.click();
  });
}
document.getElementById("opt-split-mode").addEventListener("change", e => {
  cfg.settings.throttle_split_mode = e.target.value;
  document.getElementById("split-right-role-wrap").style.display = (e.target.value === "right_aux") ? "inline-flex" : "none";
  setDirty(true);
});
document.getElementById("opt-split-right-role").addEventListener("change", e => { cfg.settings.split_right_role = e.target.value; setDirty(true); });

document.getElementById("conflict-pill").addEventListener("click", () => {
  conflictPanelOpen = !conflictPanelOpen;
  renderConflicts();
});

document.getElementById("btn-detect-apply").addEventListener("click", () => {
  for (const [slot, settingKey] of [["stick", "stick_model"], ["throttle", "throttle_model"], ["aux", "aux_model"]]) {
    const det = detectedModels && detectedModels[slot];
    if (det && HARDWARE_MODELS[det]) cfg.settings[settingKey] = det;
  }
  setDirty(true);
  renderAll();
  showToast("Applied detected VKB hardware models — click Save & Apply to persist.");
});

document.getElementById("btn-detect-dismiss").addEventListener("click", () => {
  const banner = document.getElementById("detect-banner");
  dismissedDetect = (banner && banner.dataset.sig) || "";
  renderDetectBanner();
});

document.getElementById("btn-cal-start").addEventListener("click", () => {
  if (calActive) {
    calActive = false;
    calStats = {};
    updateCalUI();
    return;
  }
  calActive = true;
  calStats = {};
  updateCalUI();
  showToast("Calibration started — move axes to full min/max, then release to center.");
});

document.getElementById("btn-cal-center").addEventListener("click", () => {
  let n = 0;
  for (const rec of Object.values(calStats)) {
    if (typeof rec.cur === "number") {
      rec.center = rec.cur;
      n += 1;
    }
  }
  updateCalUI();
  showToast(`Captured ${n} center position${n === 1 ? "" : "s"} — click Apply Calibration.`);
});

document.getElementById("btn-cal-apply").addEventListener("click", () => {
  if (!cfg.axis_cal) cfg.axis_cal = {};
  let applied = 0;
  for (const rec of Object.values(calStats)) {
    if (rec.max > rec.min) {
      cfg.axis_cal[rec.side] ||= {};
      cfg.axis_cal[rec.side][rec.axis] = {
        min: rec.min,
        max: rec.max,
        center: typeof rec.center === "number" ? rec.center : rec.cur,
      };
      applied += 1;
    }
  }
  calActive = false;
  calStats = {};
  setDirty(true);
  updateCalUI();
  showToast(applied ? `Applied calibration for ${applied} axis${applied === 1 ? "" : "es"} — Save & Apply to bridge.` : "Move axes first to record min/max", !applied);
});

document.getElementById("btn-cal-clear").addEventListener("click", () => {
  cfg.axis_cal = {};
  calActive = false;
  calStats = {};
  setDirty(true);
  updateCalUI();
  showToast("Cleared custom axis calibration — Save & Apply to bridge.");
});

let autoTuneRunning = false;
async function runHandsOffAutoTune(triggerBtn) {
  if (autoTuneRunning) return;
  autoTuneRunning = true;
  const origLabel = triggerBtn ? triggerBtn.textContent : "";
  if (triggerBtn) triggerBtn.disabled = true;
  showToast("Hands off stick & throttle — sampling rest noise for 2.0s…");
  const buckets = {};
  const totalTicks = 20;
  try {
    for (let i = 0; i < totalTicks; i++) {
      if (triggerBtn) {
        const rem = ((totalTicks - i) * 0.1).toFixed(1);
        triggerBtn.textContent = `Sampling ${rem}s…`;
      }
      const res = await fetch("/api/last-input");
      if (res.ok) {
        const d = await res.json();
        const rawAxes = d.axes_raw || {};
        for (const side of ["stick", "throttle", "aux"]) {
          const axMap = rawAxes[side] || {};
          for (const [ax, info] of Object.entries(axMap)) {
            if (!info || typeof info.val !== "number" || info.max <= info.min) continue;
            const k = `${side}:${ax}`;
            const b = buckets[k] ||= { side, axis: ax, min: info.min, max: info.max, vals: [] };
            b.vals.push(info.val);
          }
        }
      }
      await new Promise(r => setTimeout(r, 100));
    }
    const entries = Object.values(buckets).filter(b => b.vals.length >= 4);
    if (!entries.length) {
      showToast("No live raw axes detected — connect your VKB hardware first.", true);
      return;
    }
    const centeredRoles = new Set(["LX", "LY", "TWIST_YAW", "RUDDER_YAW", "RX", "RY", "STRAFE_X", "STRAFE_Y", "STRAFE_Z"]);
    cfg.axis_curves ||= {};
    cfg.axis_cal ||= {};
    const summary = [];
    let maxStickDz = 0.02;
    for (const b of entries) {
      const role = ((cfg[b.side] && cfg[b.side].axes) || {})[b.axis];
      if (!role || role === "NONE") continue;
      const span = Math.max(1, b.max - b.min);
      const vmin = Math.min(...b.vals);
      const vmax = Math.max(...b.vals);
      const avg = b.vals.reduce((a, c) => a + c, 0) / b.vals.length;
      const p2pFrac = (vmax - vmin) / span;
      const isCentered = centeredRoles.has(role);
      const mid = (b.min + b.max) / 2;
      const driftFrac = isCentered ? Math.abs(avg - mid) / (span / 2) : 0;
      const dzRaw = p2pFrac * 2.5 + (driftFrac <= 0.05 ? driftFrac * 0.5 : 0);
      const recDz = Math.round(Math.max(0.02, Math.min(0.15, dzRaw)) * 100) / 100;
      const curCurve = cfg.axis_curves[role] ||= {
        deadzone: cfg.settings.deadzone ?? 0.04,
        expo: cfg.settings.expo ?? 1.25,
        saturation: 1.0,
      };
      curCurve.deadzone = recDz;
      if (role === "LX" || role === "LY") maxStickDz = Math.max(maxStickDz, recDz);
      if (isCentered && driftFrac > 0.01 && driftFrac <= 0.12) {
        cfg.axis_cal[b.side] ||= {};
        cfg.axis_cal[b.side][b.axis] = { min: b.min, max: b.max, center: Math.round(avg) };
      }
      summary.push(`${role}=${Math.round(recDz * 100)}%`);
    }
    cfg.settings ||= {};
    cfg.settings.deadzone = maxStickDz;
    setDirty(true);
    renderSettings();
    updateCalUI();
    showToast(summary.length ? `Auto-tuned ${summary.length} axis(es): ${summary.join(", ")} — click Save & Apply.` : "Sampled live axes (no mapped roles to update).");
  } catch (err) {
    showToast("Auto-tune failed: " + err.message, true);
  } finally {
    autoTuneRunning = false;
    if (triggerBtn) {
      triggerBtn.textContent = origLabel;
      triggerBtn.disabled = false;
    }
  }
}

document.getElementById("btn-auto-tune-dz")?.addEventListener("click", (e) => runHandsOffAutoTune(e.currentTarget));
document.getElementById("btn-mon-auto-tune-dz")?.addEventListener("click", (e) => runHandsOffAutoTune(e.currentTarget));
function _writeActiveCurveField(field, val) {
  const role = document.getElementById("opt-curve-axis").value;
  if (role === "global") {
    cfg.settings[field] = val;
  } else {
    cfg.axis_curves ||= {};
    const cur = cfg.axis_curves[role] ||= {
      deadzone: cfg.settings.deadzone ?? 0.04,
      expo: cfg.settings.expo ?? 1.25,
      saturation: 1.0,
    };
    cur[field] = val;
  }
}
document.getElementById("opt-curve-axis").addEventListener("change", () => renderSettings());
document.getElementById("btn-curve-reset").addEventListener("click", () => {
  const role = document.getElementById("opt-curve-axis").value;
  if (role !== "global" && cfg.axis_curves && cfg.axis_curves[role]) {
    delete cfg.axis_curves[role];
    setDirty(true);
    renderSettings();
    showToast(`Reset ${role} curve to Global Default`);
  }
});

let curveEditRole = "LX";
let curveEditPts = [];
const CE_PAD_L = 20, CE_PAD_T = 20, CE_W = 420, CE_H = 200;

function renderCurveEditor() {
  const pathEl = document.getElementById("curve-editor-path");
  const grp = document.getElementById("curve-editor-handles");
  const readout = document.getElementById("curve-editor-readout");
  const d = curveEditPts.map(([x, y], i) => {
    const px = (CE_PAD_L + x * CE_W).toFixed(1);
    const py = (CE_PAD_T + (1 - y) * CE_H).toFixed(1);
    return (i === 0 ? "M" : "L") + px + "," + py;
  }).join(" ");
  pathEl.setAttribute("d", d);
  grp.textContent = "";
  const ns = "http://www.w3.org/2000/svg";
  curveEditPts.forEach(([x, y], idx) => {
    const c = document.createElementNS(ns, "circle");
    c.setAttribute("cx", (CE_PAD_L + x * CE_W).toFixed(1));
    c.setAttribute("cy", (CE_PAD_T + (1 - y) * CE_H).toFixed(1));
    c.setAttribute("r", "7");
    c.setAttribute("fill", idx === 0 || idx === curveEditPts.length - 1 ? "#fbbf24" : "#38bdf8");
    c.setAttribute("stroke", "#0b1220");
    c.setAttribute("stroke-width", "2");
    c.style.cursor = "grab";
    c.addEventListener("pointerdown", (ev) => {
      c.setPointerCapture(ev.pointerId);
      c.style.cursor = "grabbing";
      const svg = document.getElementById("curve-editor-svg");
      const onMove = (me) => {
        const rect = svg.getBoundingClientRect();
        const sx = (me.clientX - rect.left) * (460 / Math.max(1, rect.width));
        const sy = (me.clientY - rect.top) * (240 / Math.max(1, rect.height));
        let nx = (sx - CE_PAD_L) / CE_W;
        let ny = 1 - ((sy - CE_PAD_T) / CE_H);
        if (idx === 0) nx = 0;
        else if (idx === curveEditPts.length - 1) nx = 1;
        else {
          const minX = curveEditPts[idx - 1][0] + 0.04;
          const maxX = curveEditPts[idx + 1][0] - 0.04;
          nx = Math.max(minX, Math.min(maxX, nx));
        }
        ny = Math.max(0, Math.min(1, ny));
        curveEditPts[idx] = [Math.round(nx * 100) / 100, Math.round(ny * 100) / 100];
        renderCurveEditor();
      };
      const onUp = () => {
        c.removeEventListener("pointermove", onMove);
        c.removeEventListener("pointerup", onUp);
        c.removeEventListener("pointercancel", onUp);
      };
      c.addEventListener("pointermove", onMove);
      c.addEventListener("pointerup", onUp);
      c.addEventListener("pointercancel", onUp);
    });
    grp.appendChild(c);
  });
  readout.textContent = "Points: " + curveEditPts.map(([x, y]) => `(${Math.round(x * 100)}%, ${Math.round(y * 100)}%)`).join(" → ");
}

document.getElementById("btn-curve-points").addEventListener("click", () => {
  const axisSel = document.getElementById("opt-curve-axis");
  if (axisSel.value === "global") {
    axisSel.value = "LX";
    renderSettings();
  }
  curveEditRole = axisSel.value;
  document.getElementById("curve-editor-axis-lbl").textContent = `Editing ${curveEditRole} response curve — drag any node to adjust.`;
  const cur = activeCurveParams();
  if (cur.points && cur.points.length >= 2) {
    curveEditPts = cur.points.map(p => [Number(p[0]), Number(p[1])]);
  } else {
    curveEditPts = [0, 0.25, 0.5, 0.75, 1.0].map(x => [x, Math.round(Math.pow(x, cur.expo) * 100) / 100]);
  }
  renderCurveEditor();
  document.getElementById("curve-editor-dialog").showModal();
});
document.getElementById("btn-cp-linear").addEventListener("click", () => {
  curveEditPts = [[0, 0], [0.25, 0.25], [0.5, 0.5], [0.75, 0.75], [1, 1]]; renderCurveEditor();
});
document.getElementById("btn-cp-soft").addEventListener("click", () => {
  curveEditPts = [[0, 0], [0.25, 0.1], [0.5, 0.28], [0.75, 0.58], [1, 1]]; renderCurveEditor();
});
document.getElementById("btn-cp-scurve").addEventListener("click", () => {
  curveEditPts = [[0, 0], [0.25, 0.12], [0.5, 0.5], [0.75, 0.88], [1, 1]]; renderCurveEditor();
});
document.getElementById("btn-cp-aggr").addEventListener("click", () => {
  curveEditPts = [[0, 0], [0.25, 0.42], [0.5, 0.72], [0.75, 0.9], [1, 1]]; renderCurveEditor();
});
document.getElementById("btn-cp-clear").addEventListener("click", () => {
  if (cfg.axis_curves && cfg.axis_curves[curveEditRole]) {
    delete cfg.axis_curves[curveEditRole].points;
    setDirty(true);
    renderSettings();
  }
  document.getElementById("curve-editor-dialog").close();
  showToast(`Cleared custom points for ${curveEditRole}`);
});
document.getElementById("curve-editor-cancel").addEventListener("click", () => {
  document.getElementById("curve-editor-dialog").close();
});
document.getElementById("curve-editor-apply").addEventListener("click", () => {
  cfg.axis_curves ||= {};
  const entry = cfg.axis_curves[curveEditRole] ||= {
    deadzone: cfg.settings.deadzone ?? 0.04,
    expo: cfg.settings.expo ?? 1.25,
    saturation: 1.0,
  };
  entry.points = curveEditPts.map(p => [p[0], p[1]]);
  setDirty(true);
  document.getElementById("curve-editor-dialog").close();
  renderSettings();
  showToast(`Saved ${curveEditPts.length}-point custom curve for ${curveEditRole}`);
});
document.getElementById("opt-dz").addEventListener("input", e => {
  const v = parseFloat(e.target.value);
  _writeActiveCurveField("deadzone", v);
  document.getElementById("lbl-dz").textContent = Math.round(v * 100) + "%";
  setDirty(true);
  renderSettings();
});
document.getElementById("opt-expo").addEventListener("input", e => {
  const v = parseFloat(e.target.value);
  _writeActiveCurveField("expo", v);
  document.getElementById("lbl-expo").textContent = v.toFixed(2);
  setDirty(true);
  renderSettings();
});
document.getElementById("opt-sat").addEventListener("input", e => {
  const v = parseFloat(e.target.value);
  _writeActiveCurveField("saturation", v);
  document.getElementById("lbl-sat").textContent = Math.round(v * 100) + "%";
  setDirty(true);
  renderSettings();
});
document.getElementById("opt-smooth").addEventListener("input", e => {
  const v = parseFloat(e.target.value);
  const { role } = activeCurveParams();
  if (role === "global") {
    cfg.settings ||= {};
    cfg.settings.axis_smoothing = v;
  } else {
    _writeActiveCurveField("smoothing", v);
  }
  document.getElementById("lbl-smooth").textContent = v > 0 ? Math.round(v * 100) + "%" : "off";
  setDirty(true);
  renderSettings();
});
document.getElementById("opt-twist").addEventListener("input", e => {
  cfg.settings.twist_threshold = parseFloat(e.target.value);
  document.getElementById("lbl-twist").textContent = Math.round(cfg.settings.twist_threshold * 100) + "%";
  setDirty(true);
});
document.getElementById("opt-tcenter").addEventListener("input", e => {
  cfg.settings.throttle_center = parseFloat(e.target.value);
  document.getElementById("lbl-tcenter").textContent = Math.round(cfg.settings.throttle_center * 100) + "%";
  setDirty(true);
});
document.getElementById("opt-tdb").addEventListener("input", e => {
  cfg.settings.throttle_deadband = parseFloat(e.target.value);
  document.getElementById("lbl-tdb").textContent = Math.round(cfg.settings.throttle_deadband * 100) + "%";
  setDirty(true);
});

const VIEW_TABS = [
  ["tab-stick", "stick"],
  ["tab-throttle", "throttle"],
  ["tab-aux", "aux"],
  ["tab-both", "both"],
  ["tab-hw", "hw"],
];
function updateUnconfirmedBanner() {
  const banner = document.getElementById("unconfirmed-banner");
  if (!banner) return;
  if (activeView === "hw") {
    banner.style.display = "none";
    return;
  }
  const s = cfg.settings || {};
  const stickId = HARDWARE_MODELS[s.stick_model] ? s.stick_model : "gladiator_scg_rh";
  const throttleId = HARDWARE_MODELS[s.throttle_model] ? s.throttle_model : "stecs_mini";
  const auxId = HARDWARE_MODELS[s.aux_model] ? s.aux_model : "none";
  let visible = [];
  if (activeView === "stick") visible = [stickId];
  else if (activeView === "throttle") visible = [throttleId];
  else if (activeView === "aux") visible = [auxId];
  else if (activeView === "both") visible = [stickId, throttleId];
  const unconfirmed = visible.map(id => HARDWARE_MODELS[id]).filter(m => m && m.unconfirmed);
  if (!unconfirmed.length) {
    banner.style.display = "none";
    return;
  }
  const names = unconfirmed.map(m => m.name.replace(/\s*\[Unconfirmed\]$/, ""));
  banner.textContent = `Unconfirmed hardware (${names.join(" + ")}): default button numbers and axes are best-effort estimates not yet tested on physical hardware — click any B# badge and press a physical button to re-link.`;
  banner.style.display = "flex";
}

function applySideBySideOrder() {
  const wrap = document.getElementById("sheet-wrap");
  const btn = document.getElementById("btn-swap-sides");
  wrap.classList.toggle("swapped", swapSides);
  if (btn) {
    btn.style.display = activeView === "both" ? "inline-flex" : "none";
    btn.textContent = "Swap L/R";
    btn.title = swapSides ? "Throttle Left / Stick Right — click to swap" : "Stick Left / Throttle Right — click to swap";
  }
}

function setViewMode(mode, focusTab = false) {
  activeView = mode;
  const wrap = document.getElementById("sheet-wrap");
  const st = document.getElementById("sheet-stick");
  const th = document.getElementById("sheet-throttle");
  const ext = document.getElementById("stecs-ext-deck");
  const aux = document.getElementById("sheet-aux");
  const hwWrap = document.getElementById("hw-bench-wrap");
  const axisMon = document.getElementById("axis-monitor");
  const tuningPanel = document.getElementById("tuning-panel");
  const shiftBanner = document.getElementById("shift-banner");
  const armBanner = document.getElementById("arm-banner");

  for (const [id, m] of VIEW_TABS) {
    const el = document.getElementById(id);
    const on = m === mode;
    el.setAttribute("aria-selected", on ? "true" : "false");
    el.tabIndex = on ? 0 : -1;
    if (on && focusTab) el.focus();
  }

  const isHw = mode === "hw";
  document.querySelectorAll(".hotas-only").forEach(el => {
    el.style.display = isHw ? "none" : "";
  });
  wrap.style.display = isHw ? "none" : "";
  hwWrap.style.display = isHw ? "block" : "none";
  if (isHw) {
    axisMon.style.display = "none";
    tuningPanel.style.display = "none";
    shiftBanner.style.display = "none";
    armBanner.style.display = "none";
    const ub = document.getElementById("unconfirmed-banner");
    if (ub) ub.style.display = "none";
    const db = document.getElementById("detect-banner");
    if (db) db.style.display = "none";
    const cp = document.getElementById("conflict-panel");
    if (cp) cp.style.display = "none";
    const frame = document.getElementById("hw-bench-frame");
    if (!frame.getAttribute("src")) {
      frame.setAttribute("src", frame.dataset.src);
    }
    return;
  }
  tuningPanel.style.display = document.getElementById("btn-tuning").classList.contains("active") ? "grid" : "none";
  axisMon.style.display = document.getElementById("btn-axes-mon").classList.contains("active") ? "flex" : "none";
  shiftBanner.style.display = editLayer === "shift" ? "flex" : "none";
  updateArmBanner();
  updateUnconfirmedBanner();
  renderDetectBanner();
  renderConflicts();
  wrap.classList.toggle("both", mode === "both");
  applySideBySideOrder();
  const showStick = (mode === "stick" || mode === "both");
  const showThrottle = (mode === "throttle" || mode === "both");
  const stecsGauge = document.getElementById("stecs-mini-gauge");
  if (stecsGauge) {
    stecsGauge.style.display = showThrottle ? "flex" : "none";
    if (showThrottle) renderStecsGaugeMarkers();
  }
  const hasExt = Boolean(cfg.settings && HARDWARE_MODELS[cfg.settings.throttle_model] && HARDWARE_MODELS[cfg.settings.throttle_model].extDiagrams);
  st.style.display = showStick ? "block" : "none";
  th.style.display = showThrottle ? "block" : "none";
  ext.style.display = (showThrottle && hasExt) ? "block" : "none";
  aux.style.display = (mode === "aux") ? "block" : "none";
}

VIEW_TABS.forEach(([id, mode], idx) => {
  const el = document.getElementById(id);
  el.addEventListener("click", () => setViewMode(mode));
  el.addEventListener("keydown", (e) => {
    let next = null;
    if (e.key === "ArrowRight") next = VIEW_TABS[(idx + 1) % VIEW_TABS.length][1];
    else if (e.key === "ArrowLeft") next = VIEW_TABS[(idx - 1 + VIEW_TABS.length) % VIEW_TABS.length][1];
    else if (e.key === "Home") next = VIEW_TABS[0][1];
    else if (e.key === "End") next = VIEW_TABS[VIEW_TABS.length - 1][1];
    if (next) { e.preventDefault(); setViewMode(next, true); }
  });
});

document.getElementById("btn-swap-sides").addEventListener("click", () => {
  swapSides = !swapSides;
  localStorage.setItem("vkb_flightdeck_swap_sides", swapSides ? "1" : "0");
  applySideBySideOrder();
});
document.getElementById("btn-layer").addEventListener("click", () => {
  editLayer = editLayer === "normal" ? "shift" : "normal";
  const b = document.getElementById("btn-layer");
  b.textContent = editLayer === "shift" ? "SHIFT" : "Normal";
  b.classList.toggle("layer-shift", editLayer === "shift");
  document.getElementById("shift-banner").style.display = (editLayer === "shift" && activeView !== "hw") ? "flex" : "none";
  renderAll();
});
document.getElementById("btn-tuning").addEventListener("click", () => {
  const btn = document.getElementById("btn-tuning");
  const show = !btn.classList.contains("active");
  btn.classList.toggle("active", show);
  document.getElementById("tuning-panel").style.display = show ? "grid" : "none";
});
document.getElementById("btn-axes-mon").addEventListener("click", () => {
  const btn = document.getElementById("btn-axes-mon");
  const show = !btn.classList.contains("active");
  btn.classList.toggle("active", show);
  document.getElementById("axis-monitor").style.display = show ? "flex" : "none";
});
document.getElementById("btn-disarm").addEventListener("click", () => {
  armedSlot = null;
  document.querySelectorAll(".btn-badge.armed").forEach(b => b.classList.remove("armed"));
  updateArmBanner();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && armedSlot) {
    armedSlot = null;
    document.querySelectorAll(".btn-badge.armed").forEach(b => b.classList.remove("armed"));
    updateArmBanner();
  } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
    e.preventDefault();
    document.getElementById("btn-save").click();
  } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    openBindingMatrixModal();
  } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !["INPUT", "TEXTAREA", "SELECT"].includes((document.activeElement || {}).tagName)) {
    e.preventDefault();
    if (e.shiftKey) performRedo();
    else performUndo();
  } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y" && !["INPUT", "TEXTAREA", "SELECT"].includes((document.activeElement || {}).tagName)) {
    e.preventDefault();
    performRedo();
  }
});
document.getElementById("btn-undo").addEventListener("click", performUndo);
document.getElementById("btn-redo").addEventListener("click", performRedo);

const MENU_POPOVERS = [
  ["btn-file", "file-menu"],
  ["btn-tools", "tools-menu"],
  ["btn-help", "help-menu"],
].map(([btnId, popId]) => ({
  btn: document.getElementById(btnId),
  pop: document.getElementById(popId),
})).filter(x => x.btn && x.pop);

const supportsAnchorPos = typeof CSS !== "undefined" && typeof CSS.supports === "function" && CSS.supports("position-area", "block-end");

function positionMenuPopover(btn, pop) {
  if (!btn || !pop || supportsAnchorPos) return;
  if (!pop.matches(":popover-open")) return;
  const rect = btn.getBoundingClientRect();
  const menuRect = pop.getBoundingClientRect();
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const gap = 6;
  let left = rect.right - menuRect.width;
  left = Math.max(8, Math.min(left, vw - menuRect.width - 8));
  let top = rect.bottom + gap;
  if (top + menuRect.height > vh - 8 && rect.top - gap - menuRect.height >= 8) {
    top = rect.top - gap - menuRect.height;
  } else {
    top = Math.max(8, Math.min(top, vh - menuRect.height - 8));
  }
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
}

function positionOpenMenuPopovers() {
  for (const { btn, pop } of MENU_POPOVERS) {
    if (pop.matches(":popover-open")) positionMenuPopover(btn, pop);
  }
}

function closeToolsPopover() {
  for (const { pop } of MENU_POPOVERS) {
    if (pop.matches(":popover-open")) pop.hidePopover();
  }
}

function getMenuItems(pop) {
  if (!pop) return [];
  return [...pop.querySelectorAll(".menu-item")].filter(el => !el.disabled && el.offsetParent !== null);
}

for (const { btn, pop } of MENU_POPOVERS) {
  pop.addEventListener("toggle", (e) => {
    const isOpen = e.newState === "open";
    btn.setAttribute("aria-expanded", isOpen ? "true" : "false");
    if (isOpen) {
      positionMenuPopover(btn, pop);
      if (!supportsAnchorPos) {
        window.addEventListener("resize", positionOpenMenuPopovers, { passive: true });
        window.addEventListener("scroll", positionOpenMenuPopovers, { passive: true });
      }
    } else if (!supportsAnchorPos && !MENU_POPOVERS.some(x => x.pop.matches(":popover-open"))) {
      window.removeEventListener("resize", positionOpenMenuPopovers);
      window.removeEventListener("scroll", positionOpenMenuPopovers);
    }
  });
  btn.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (!pop.matches(":popover-open")) pop.showPopover();
      const items = getMenuItems(pop);
      if (items.length) items[0].focus({ preventScroll: true });
    }
  });
  pop.addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      closeToolsPopover();
      return;
    }
    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key)) return;
    const items = getMenuItems(pop);
    if (!items.length) return;
    e.preventDefault();
    const idx = items.indexOf(document.activeElement);
    let next = 0;
    if (e.key === "Home") next = 0;
    else if (e.key === "End") next = items.length - 1;
    else if (e.key === "ArrowDown") next = idx < 0 ? 0 : (idx + 1) % items.length;
    else if (e.key === "ArrowUp") next = idx < 0 ? items.length - 1 : (idx - 1 + items.length) % items.length;
    items[next].focus({ preventScroll: true });
  });
}

if (!("closedBy" in HTMLDialogElement.prototype)) {
  document.querySelectorAll("dialog").forEach((dlg) => {
    dlg.addEventListener("click", (event) => {
      if (event.target !== dlg) return;
      const rect = dlg.getBoundingClientRect();
      const inside = (
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width
      );
      if (!inside) dlg.close();
    });
  });
}

async function saveCurrentConfig() {
  await fetch("/api/config", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(cfg) });
  setDirty(false);
  showToast("Saved & Applied!");
}
document.getElementById("btn-save").addEventListener("click", saveCurrentConfig);
document.getElementById("btn-bridge").addEventListener("click", async () => {
  const res = await fetch("/api/bridge/toggle", { method: "POST" });
  const d = await res.json();
  updateBridgeUI(d.running, false, false, cfg.settings.output_mode);
  showToast(d.running ? "Bridge Started" : "Bridge Stopped");
});
