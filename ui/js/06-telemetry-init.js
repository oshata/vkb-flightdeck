let pendingBundle = null;
document.getElementById("btn-bundle-export").addEventListener("click", async () => {
  closeToolsPopover();
  try {
    const res = await fetch("/api/bundle/export");
    if (!res.ok) throw new Error("Export failed");
    const bundle = await res.json();
    const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "vkb-flightdeck-bundle.json"; a.click();
    URL.revokeObjectURL(a.href);
    showToast(`Exported bundle (${Object.keys(bundle.profiles || {}).length} profile(s))`);
  } catch (err) {
    showToast("Could not export bundle: " + err.message, true);
  }
});
document.getElementById("btn-bundle-import").addEventListener("click", () => {
  closeToolsPopover();
  document.getElementById("bundle-import-file").click();
});
document.getElementById("bundle-import-file").addEventListener("change", async (e) => {
  const file = e.target.files && e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    const parsed = JSON.parse(await file.text());
    if (!parsed || parsed.format !== "vkb-flightdeck-bundle") {
      throw new Error("Not a valid vkb-flightdeck-bundle JSON file");
    }
    pendingBundle = parsed;
    const profNames = Object.keys(parsed.profiles || {});
    document.getElementById("bundle-import-summary").textContent =
      `Bundle v${parsed.schema_version || 1} (${parsed.exported_at || "unknown date"}): ` +
      `${profNames.length} profile(s)${profNames.length ? " [" + profNames.join(", ") + "]" : ""}` +
      `${parsed.active_config ? " + active configuration" : ""}.`;
    document.getElementById("bundle-import-dialog").showModal();
  } catch (err) {
    showToast("Invalid bundle: " + err.message, true);
  }
});
document.getElementById("bundle-import-cancel").addEventListener("click", () => {
  pendingBundle = null;
  document.getElementById("bundle-import-dialog").close();
});
document.getElementById("bundle-import-confirm").addEventListener("click", async () => {
  if (!pendingBundle) return;
  const applyActive = document.getElementById("bundle-opt-active").checked;
  const overwriteProfiles = document.getElementById("bundle-opt-overwrite").checked;
  try {
    const res = await fetch("/api/bundle/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        bundle: pendingBundle,
        apply_active: applyActive,
        overwrite_profiles: overwriteProfiles,
      }),
    });
    const out = await res.json();
    if (!res.ok) throw new Error(out.error || "Import failed");
    pendingBundle = null;
    document.getElementById("bundle-import-dialog").close();
    if (out.applied_active && out.config) { cfg = out.config; setDirty(false); }
    await refreshProfiles();
    renderAll();
    showToast(`Imported ${out.imported_profiles.length} profile(s)` + (out.skipped_profiles.length ? `, skipped ${out.skipped_profiles.length}` : ""));
  } catch (err) {
    showToast("Import error: " + err.message, true);
  }
});
document.getElementById("profile-select").addEventListener("change", async e => {
  const name = e.target.value;
  if (!name) return;
  const res = await fetch("/api/profiles/load", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ name }) });
  if (res.ok) { cfg = await res.json(); setDirty(false); if (typeof updateActiveProfilePill === "function") updateActiveProfilePill(name); renderAll(); showToast(`Loaded "${name}"`); }
  e.target.value = "";
});
document.getElementById("btn-export").addEventListener("click", () => {
  closeToolsPopover();
  const blob = new Blob([JSON.stringify(cfg, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "ac8-vkb-bindings.json"; a.click();
  URL.revokeObjectURL(a.href);
});
document.getElementById("btn-import").addEventListener("click", () => {
  closeToolsPopover();
  document.getElementById("import-file").click();
});
document.getElementById("import-file").addEventListener("change", async e => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    const parsed = JSON.parse(await file.text());
    if (!parsed.stick || !parsed.throttle) throw new Error("Missing stick/throttle keys");
    cfg = parsed;
    await fetch("/api/config", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(cfg) });
    setDirty(false);
    renderAll(); showToast("Imported & Applied!");
  } catch (err) { showToast("Invalid config file: " + err.message, true); }
  e.target.value = "";
});
document.getElementById("btn-print").addEventListener("click", () => { closeToolsPopover(); window.print(); });
document.getElementById("btn-steam").addEventListener("click", async () => {
  closeToolsPopover();
  let cmd = '"/home/lrose/Dev/VKB FlightDeck/vkb-ac8-launch.sh" %command%';
  try {
    const res = await fetch("/api/meta");
    if (res.ok) {
      const meta = await res.json();
      if (meta.launch_cmd) cmd = meta.launch_cmd;
    }
  } catch {}
  try { await navigator.clipboard.writeText(cmd); showToast("Copied Steam Launch Option!"); }
  catch {
    await showModal({ title: "Steam Launch Option", message: "Copy this into Steam Launch Options:", okLabel: "Done", inputDefault: cmd });
  }
});
document.getElementById("btn-clear").addEventListener("click", async () => {
  closeToolsPopover();
  const ok = await showModal({
    title: "Clear All Bindings",
    message: "Clear all button and axis assignments? Your saved config stays untouched until you click Save & Apply.",
    okLabel: "Clear All",
    danger: true,
  });
  if (!ok) return;
  cfg.stick.buttons = {}; cfg.stick.axes = {}; cfg.stick.hat = "NONE";
  cfg.throttle.buttons = {}; cfg.throttle.axes = {}; cfg.throttle.hat = "NONE";
  if (cfg.aux) { cfg.aux.buttons = {}; cfg.aux.axes = {}; cfg.aux.hat = "NONE"; }
  setDirty(true);
  renderAll();
});
document.getElementById("btn-reset").addEventListener("click", async () => {
  closeToolsPopover();
  const ok = await showModal({
    title: "Reset Defaults",
    message: "Reset all bindings to defaults? Your current config is automatically backed up as 'last-before-reset'.",
    okLabel: "Reset Defaults",
    danger: true,
  });
  if (!ok) return;
  const res = await fetch("/api/reset", { method: "POST" });
  cfg = await res.json(); setDirty(false); renderAll(); refreshProfiles();
  showToast("Reset to defaults (backup saved)");
});
document.getElementById("btn-quit").addEventListener("click", async () => {
  closeToolsPopover();
  try {
    await fetch("/api/quit", { method: "POST" });
    showToast("FlightDeck stopped — you can close this window.");
    setTimeout(() => window.close(), 250);
  } catch {
    showToast("Could not stop server", true);
  }
});

function updateProfilerUI(data) {
  const prof = (data && data.profiler) || {};
  const hz = Number(prof.hz || 0);
  let maxJit = 0;
  let recDz = 0.02;
  let recent = [];
  for (const st of Object.values(prof.axes || {})) {
    if (Number(st.jitter_pct || 0) >= maxJit) {
      maxJit = Number(st.jitter_pct || 0);
      recDz = Number(st.recommended_deadzone || 0.02);
      if (Array.isArray(st.recent) && st.recent.length >= 2) recent = st.recent;
    }
  }
  const hzEl = document.getElementById("profiler-hz");
  if (hzEl) hzEl.textContent = hz.toFixed(1) + " Hz";
  const jitEl = document.getElementById("profiler-jitter");
  if (jitEl) jitEl.textContent = maxJit.toFixed(2) + "%";
  const dzEl = document.getElementById("profiler-rec-dz");
  if (dzEl) dzEl.textContent = (recDz * 100).toFixed(1) + "%";
  window.lastRecommendedDz = recDz;
  const line = document.getElementById("profiler-spark-line");
  if (line && recent.length >= 2) {
    const pts = recent.map((v, i) => `${((i / (recent.length - 1)) * 180).toFixed(1)},${(26 - Math.max(0, Math.min(1, v)) * 24).toFixed(1)}`);
    line.setAttribute("points", pts.join(" "));
  }
  const tl = document.getElementById("tester-profiler-line");
  if (tl) tl.textContent = `Polling: ${hz.toFixed(1)} Hz | Peak Jitter: ${maxJit.toFixed(2)}% | Suggested DZ: ${(recDz * 100).toFixed(1)}%`;
}

// ---------------------------------------------------------------------------
// First-Launch 3-Step Guided Setup Wizard
// ---------------------------------------------------------------------------
let wizStep = 1;

function _copyOptions(srcId, dstId, curVal) {
  const src = document.getElementById(srcId);
  const dst = document.getElementById(dstId);
  if (!src || !dst) return;
  dst.textContent = "";
  for (const o of src.options) {
    const c = document.createElement("option");
    c.value = o.value;
    c.textContent = o.textContent;
    dst.appendChild(c);
  }
  dst.value = curVal || dst.options[0]?.value || "";
}

function setWizardStep(step) {
  wizStep = Math.max(1, Math.min(3, step));
  const titles = [
    "Step 1 of 3 — Hardware",
    "Step 2 of 3 — Game & Output Mode",
    "Step 3 of 3 — Linux & Steam Readiness",
  ];
  document.getElementById("wiz-step-lbl").textContent = titles[wizStep - 1];
  document.getElementById("wiz-step-1").style.display = wizStep === 1 ? "grid" : "none";
  document.getElementById("wiz-step-2").style.display = wizStep === 2 ? "grid" : "none";
  document.getElementById("wiz-step-3").style.display = wizStep === 3 ? "grid" : "none";
  document.getElementById("btn-wiz-back").style.display = wizStep > 1 ? "" : "none";
  document.getElementById("btn-wiz-next").style.display = wizStep < 3 ? "" : "none";
  document.getElementById("btn-wiz-finish").style.display = wizStep === 3 ? "" : "none";
  if (wizStep === 3) {
    fetch("/api/diagnostics").then(r => r.json()).then(d => {
      const s = d.summary || {};
      document.getElementById("wiz-diag-summary").textContent =
        `Diagnostics: ${s.pass || 0} PASS, ${s.warn || 0} WARN, ${s.fail || 0} FAIL`;
    }).catch(() => {});
    fetch("/api/meta").then(r => r.json()).then(m => {
      document.getElementById("wiz-steam-cmd").value = m.launch_cmd || "";
    }).catch(() => {});
  }
}

function openWizardModal() {
  closeToolsPopover();
  const s = cfg.settings || {};
  _copyOptions("opt-stick-model", "wiz-stick", s.stick_model);
  _copyOptions("opt-throttle-model", "wiz-throttle", s.throttle_model);
  _copyOptions("opt-aux-model", "wiz-aux", s.aux_model);
  _copyOptions("opt-game", "wiz-game", currentGameId());
  document.getElementById("wiz-mode").value = s.output_mode || "xbox";
  setWizardStep(1);
  document.getElementById("wizard-dialog").showModal();
}

document.getElementById("btn-wizard").addEventListener("click", openWizardModal);
document.getElementById("btn-wizard-pill").addEventListener("click", openWizardModal);
document.getElementById("btn-wiz-back").addEventListener("click", () => setWizardStep(wizStep - 1));
document.getElementById("btn-wiz-next").addEventListener("click", () => setWizardStep(wizStep + 1));
document.getElementById("btn-wiz-skip").addEventListener("click", () => {
  document.getElementById("wizard-dialog").close();
});
document.getElementById("btn-wiz-copy-steam").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("wiz-steam-cmd").value || "");
    showToast("Copied Steam Launch Option!");
  } catch {
    showToast("Copy failed — select text manually.", true);
  }
});
document.getElementById("btn-wiz-finish").addEventListener("click", async () => {
  cfg.settings ||= {};
  cfg.settings.stick_model = document.getElementById("wiz-stick").value;
  cfg.settings.throttle_model = document.getElementById("wiz-throttle").value;
  cfg.settings.aux_model = document.getElementById("wiz-aux").value;
  cfg.settings.game = document.getElementById("wiz-game").value;
  cfg.settings.output_mode = document.getElementById("wiz-mode").value;
  cfg.settings.onboarding_done = true;
  if (document.getElementById("wiz-apply-preset").checked) {
    const gp = GAMES[cfg.settings.game] && GAMES[cfg.settings.game].preset;
    if (gp) {
      cfg.stick = JSON.parse(JSON.stringify(gp.stick));
      cfg.throttle = JSON.parse(JSON.stringify(gp.throttle));
    }
  }
  await fetch("/api/config", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cfg) });
  setDirty(false);
  renderAll();
  document.getElementById("wizard-dialog").close();
  showToast("Setup Wizard complete — config saved!");
});

setInterval(async () => {
  try {
    const res = await fetch("/api/last-input");
    const data = await res.json();
    updateBridgeUI(data.bridge_running, data.paused, data.grabbed, data.output_mode);
    updatePauseBtn(data.paused);

    if (data.xbox) {
      const x = data.xbox;
      const pct = v => Math.round((v / 32767) * 100);
      const tpct = v => Math.round((v / 255) * 100);
      const btns = (x.buttons && x.buttons.length) ? x.buttons.join("+") : "none";
      const ro = document.getElementById("xbox-readout");
      ro.textContent = "";
      const addPart = (lbl, val) => {
        ro.append(lbl);
        const s = document.createElement("strong");
        s.textContent = val;
        ro.appendChild(s);
      };
      if (data.output_mode === "hotas") {
        addPart("HOTAS: ", `X:${pct(x.lx)}% Y:${pct(x.ly)}% Rz:${pct(x.rx)}%`);
        addPart(" | ", `Z:${tpct(x.rt)}% Thr:${tpct(x.lt)}%`);
        addPart(" | Btns: ", btns);
      } else if (data.output_mode === "thrustmaster") {
        addPart("T.Flight: ", `X:${pct(x.lx)}% Y:${pct(x.ly)}%`);
        addPart(" | ", `Rz:${pct(x.rx)}% Thr:${tpct(x.rt)}%`);
        addPart(" | Btns: ", btns);
      } else {
        addPart("Xbox: ", `LX:${pct(x.lx)}% LY:${pct(x.ly)}%`);
        addPart(" | ", `LT:${tpct(x.lt)}% RT:${tpct(x.rt)}%`);
        addPart(" | Btns: ", btns);
      }
    }

    if (data.devices) {
      const changedDev = ["stick", "throttle", "aux"].some(s => (data.devices[s] || "") !== (connectedDevices[s] || ""));
      connectedDevices = data.devices;
      if (changedDev) renderAll();
    }
    if (data.detected_models) {
      const changedDet = ["stick", "throttle", "aux"].some(s => (data.detected_models[s] || null) !== (detectedModels[s] || null));
      detectedModels = data.detected_models;
      if (changedDet) renderDetectBanner();
    }
    if (Object.prototype.hasOwnProperty.call(data, "active_auto_profile")) {
      const nxt = data.active_auto_profile || null;
      if (nxt !== lastAutoProfile) {
        lastAutoProfile = nxt;
        if (nxt) {
          showToast(`Auto-switched profile: ${nxt}`);
          if (!isDirty) {
            fetch("/api/config").then(r => r.json()).then(nc => { cfg = nc; renderAll(); }).catch(() => {});
          }
        }
      }
    }

    document.querySelectorAll(".pdf-select.held, .btn-badge.held").forEach(e => e.classList.remove("held"));
    const activeLabels = [];
    for (const side of ["stick", "throttle", "aux"]) {
      const heldBtns = (data.held && data.held[side]) || [];
      const heldHats = (data.hat && data.hat[side]) || [];
      const activeAxes = (data.axes_active && data.axes_active[side]) || {};
      for (const b of heldBtns) activeLabels.push(`${side.toUpperCase()} Btn ${b}`);
      for (const h of heldHats) activeLabels.push(`${side.toUpperCase()} HAT ${h}`);
      for (const [ax, pct] of Object.entries(activeAxes)) activeLabels.push(`${side.toUpperCase()} ${ax} (${pct}%)`);
      const slots = (cfg.pdf_slots && cfg.pdf_slots[side]) || {};
      for (const [sid, meta] of Object.entries(slots)) {
        const isBtnHeld = meta && meta.type === "btn" && heldBtns.includes(String(meta.btn));
        const isHatHeld = meta && meta.type === "hat_dir" && heldHats.includes(meta.dir);
        const isAxisHeld = meta && meta.type === "axis" && Object.prototype.hasOwnProperty.call(activeAxes, meta.axis);
        if (isBtnHeld || isHatHeld || isAxisHeld) {
          const selEl = document.querySelector(`.pdf-select[data-side="${side}"][data-slot="${sid}"]`);
          const badEl = document.querySelector(`.btn-badge[data-side="${side}"][data-slot="${sid}"]`);
          if (selEl) selEl.classList.add("held");
          if (badEl) badEl.classList.add("held");
        }
      }
    }
    const pill = document.getElementById("live-pill");
    if (activeLabels.length > 0) {
      pill.textContent = "PRESSED: " + activeLabels.join(" + ");
      pill.classList.add("active");
    } else {
      pill.classList.remove("active");
      if (data.device && data.button) pill.textContent = `Last: ${data.device.toUpperCase()} — Btn ${data.button}`;
    }

    if (data.axes_raw) {
      lastAxesRaw = data.axes_raw;
      if (document.getElementById("detents-dialog").open) renderDetentGauge();
      if (typeof updateStecsMiniGauge === "function") updateStecsMiniGauge(data);
    }
    if (data.held) {
      lastHeldBtns = data.held;
      updateDetentAndDialBarButtons();
      if (document.getElementById("mode-dial-dialog").open) updateModeDialLiveHighlight();
    }
    if (document.getElementById("tester-dialog").open) updateTesterUI(data);
    updateCurveLiveDot(data);
    updateProfilerUI(data);
    if (Object.prototype.hasOwnProperty.call(data, "active_mode_dial")) {
      const mdNext = data.active_mode_dial || "";
      if (mdNext && mdNext !== lastModeDialStatus) {
        lastModeDialStatus = mdNext;
        showToast(`Mode Dial → ${mdNext}`);
        if (!isDirty) {
          fetch("/api/config").then(r => r.json()).then(nc => { cfg = nc; renderAll(); }).catch(() => {});
        }
      }
    }

    if (data.axes_raw && calActive) {
      for (const side of ["stick", "throttle", "aux"]) {
        for (const [ax, info] of Object.entries(data.axes_raw[side] || {})) {
          const k = `${side}:${ax}`;
          const prev = calStats[k];
          if (!prev) {
            calStats[k] = { side, axis: ax, min: info.val, max: info.val, center: info.val, cur: info.val };
          } else {
            prev.min = Math.min(prev.min, info.val);
            prev.max = Math.max(prev.max, info.val);
            prev.cur = info.val;
          }
        }
      }
      updateCalUI();
    }

    if (data.axes_raw && document.getElementById("axis-monitor").style.display !== "none") {
      const grid = document.getElementById("axis-monitor-grid");
      grid.textContent = "";
      let count = 0;
      const centeredRoles = new Set(["LX", "LY", "TWIST_YAW", "RUDDER_YAW", "RX", "RY", "STRAFE_X", "STRAFE_Y", "STRAFE_Z"]);
      const globalDz = Number((cfg.settings && cfg.settings.deadzone) ?? 0.04);
      for (const side of ["stick", "throttle", "aux"]) {
        for (const [ax, info] of Object.entries(data.axes_raw[side] || {})) {
          count += 1;
          const span = Math.max(1, info.max - info.min);
          const pct = Math.max(0, Math.min(100, Math.round(((info.val - info.min) / span) * 100)));
          const role = ((cfg[side] && cfg[side].axes) || {})[ax] || "";
          const roleCurve = (role && cfg.axis_curves && cfg.axis_curves[role]) || null;
          const dz = Math.max(0, Math.min(0.4, Number((roleCurve && roleCurve.deadzone != null) ? roleCurve.deadzone : globalDz)));
          const isCentered = role ? centeredRoles.has(role) : (side === "stick");
          const card = document.createElement("div");
          card.className = "axis-card";
          const top = document.createElement("div");
          top.className = "axis-card-top";
          const nameEl = document.createElement("strong");
          nameEl.textContent = role && role !== "NONE" ? `${side.toUpperCase()} ${ax} · ${role} (DZ ${Math.round(dz * 100)}%)` : `${side.toUpperCase()} ${ax}`;
          const valEl = document.createElement("span");
          valEl.style.color = "var(--muted)";
          const savedCal = cfg.axis_cal && cfg.axis_cal[side] && cfg.axis_cal[side][ax];
          const liveRec = calActive && calStats[`${side}:${ax}`];
          const calTag = liveRec ? ` [CAL ${liveRec.min}..${liveRec.max}]` : (savedCal ? ` [cal ${savedCal.min}..${savedCal.max}]` : "");
          valEl.textContent = `${info.val} (${pct}%)${calTag}`;
          top.append(nameEl, valEl);
          const meter = document.createElement("div");
          meter.className = "axis-meter";
          const fill = document.createElement("div");
          fill.className = "axis-meter-fill";
          fill.style.width = `${pct}%`;
          const mid = document.createElement("div");
          mid.className = "axis-meter-mid";
          meter.append(fill, mid);
          if (dz > 0) {
            const dzBand = document.createElement("div");
            dzBand.className = "axis-meter-dz";
            const dzW = Math.max(1, Math.min(80, dz * 100));
            const ctrPct = (savedCal && typeof savedCal.center === "number")
              ? Math.max(0, Math.min(100, ((savedCal.center - info.min) / span) * 100))
              : 50;
            if (isCentered) {
              dzBand.style.left = `${Math.max(0, ctrPct - dzW / 2).toFixed(1)}%`;
              dzBand.style.width = `${dzW.toFixed(1)}%`;
            } else {
              dzBand.style.left = "0%";
              dzBand.style.width = `${(dzW / 2).toFixed(1)}%`;
            }
            dzBand.title = `Deadzone: ${Math.round(dz * 100)}%`;
            meter.appendChild(dzBand);
          }
          if (savedCal && typeof savedCal.center === "number") {
            const cPct = Math.max(0, Math.min(100, ((savedCal.center - info.min) / span) * 100));
            const cTick = document.createElement("div");
            cTick.className = "axis-meter-cal-center";
            cTick.style.left = `${cPct.toFixed(1)}%`;
            cTick.title = `Calibrated center: ${savedCal.center} (${Math.round(cPct)}%)`;
            meter.appendChild(cTick);
          }
          card.append(top, meter);
          grid.appendChild(card);
        }
      }
      if (!count) {
        const empty = document.createElement("span");
        empty.style.color = "var(--muted)";
        empty.textContent = "No axes detected yet";
        grid.appendChild(empty);
      }
    }

    if (data.ts && data.ts !== lastTs) {
      lastTs = data.ts;
      if (macroRecording && document.getElementById("tempo-macros-dialog").open && data.device && data.button) {
        const mname = ensureActiveMacroName();
        if (mname) {
          const nowMs = Date.now();
          const gap = Math.max(40, Math.min(2000, nowMs - (macroRecordLastMs || nowMs)));
          macroRecordLastMs = nowMs;
          const mapped = (getBtnMap(data.device) || {})[String(data.button)] || `B${data.button}`;
          if (mapped && !String(mapped).startsWith("MACRO:")) {
            macrosDraft[mname].steps.push({ kind: "tap", action: mapped, hold_ms: 50, delay_ms: gap });
            renderTempoMacrosModal();
          }
        }
      }
      if (armedSlot && armedSlot.side === data.device) {
        if (!cfg.pdf_slots) cfg.pdf_slots = { stick: {}, throttle: {}, aux: {} };
    if (!cfg.pdf_slots.aux) cfg.pdf_slots.aux = {};
        const prev = cfg.pdf_slots[armedSlot.side][armedSlot.slotId];
        const pendingAction = prev && prev.type === "pending" ? prev.pending_action : null;
        cfg.pdf_slots[armedSlot.side][armedSlot.slotId] = { type: "btn", btn: String(data.button) };
        if (pendingAction && pendingAction !== "NONE") getBtnMap(armedSlot.side)[String(data.button)] = pendingAction;
        const justArmed = armedSlot; armedSlot = null;
        updateArmBanner();
        setDirty(true);
        showToast(`Linked Btn ${data.button} to ${justArmed.slotId}`);
        renderAll();
      } else if (!armedSlot && activeView !== "both" && activeView !== "hw") {
        if (data.device === "stick") setViewMode("stick");
        else if (data.device === "throttle") setViewMode("throttle");
        else if (data.device === "aux") setViewMode("aux");
      }
    }
  } catch {}
}, 100);

load();
