let cfg = {};
let diagramBoxes = {};
let armedSlot = null;
let lastTs = 0;
let editLayer = "normal";
let activeView = "stick";
let swapSides = localStorage.getItem("vkb_flightdeck_swap_sides") !== "0";
let isDirty = false;
let toastTimer = null;
let connectedDevices = { stick: "", throttle: "", aux: "" };
let detectedModels = { stick: null, throttle: null, aux: null };
let dismissedDetect = "";
let conflictPanelOpen = false;
let calActive = false;
let calStats = {};
let lastAutoProfile = null;
let cachedProfiles = [];
let watcherDraft = {};

let historyUndo = [];
let historyRedo = [];
let historyLastJson = "";
let historyRestoring = false;

function _updateUndoRedoButtons() {
  const u = document.getElementById("btn-undo");
  const r = document.getElementById("btn-redo");
  if (u) u.disabled = historyUndo.length === 0;
  if (r) r.disabled = historyRedo.length === 0;
}

function resetHistoryBaseline() {
  historyUndo = [];
  historyRedo = [];
  historyLastJson = cfg ? JSON.stringify(cfg) : "";
  _updateUndoRedoButtons();
}

function setDirty(dirty) {
  isDirty = dirty;
  document.getElementById("btn-save").classList.toggle("dirty", dirty);
  if (dirty && !historyRestoring && cfg) {
    const snap = JSON.stringify(cfg);
    if (historyLastJson && snap !== historyLastJson) {
      historyUndo.push(historyLastJson);
      if (historyUndo.length > 40) historyUndo.shift();
      historyRedo = [];
    }
    historyLastJson = snap;
    _updateUndoRedoButtons();
  } else if (!dirty && cfg) {
    historyLastJson = JSON.stringify(cfg);
  }
}

function performUndo() {
  if (!historyUndo.length) return;
  historyRedo.push(JSON.stringify(cfg));
  const prev = historyUndo.pop();
  historyRestoring = true;
  try {
    cfg = JSON.parse(prev);
    historyLastJson = prev;
    isDirty = true;
    document.getElementById("btn-save").classList.toggle("dirty", true);
    renderAll();
    showToast("Undid last change");
  } finally {
    historyRestoring = false;
    _updateUndoRedoButtons();
  }
}

function performRedo() {
  if (!historyRedo.length) return;
  historyUndo.push(JSON.stringify(cfg));
  const next = historyRedo.pop();
  historyRestoring = true;
  try {
    cfg = JSON.parse(next);
    historyLastJson = next;
    isDirty = true;
    document.getElementById("btn-save").classList.toggle("dirty", true);
    renderAll();
    showToast("Redid change");
  } finally {
    historyRestoring = false;
    _updateUndoRedoButtons();
  }
}

function updateArmBanner() {
  const b = document.getElementById("arm-banner");
  if (!armedSlot) { b.style.display = "none"; return; }
  document.getElementById("arm-text").textContent =
    `Armed ${armedSlot.side.toUpperCase()} slot "${armedSlot.slotId}" — press the physical button on your device to link it.`;
  b.style.display = "flex";
}

function showModal({ title, message, okLabel = "Confirm", danger = false, inputDefault = null, selectOptions = null }) {
  const dlg = document.getElementById("modal-dialog");
  const inp = document.getElementById("modal-input");
  const sel = document.getElementById("modal-select");
  const okBtn = document.getElementById("modal-ok");
  document.getElementById("modal-title").textContent = title;
  document.getElementById("modal-message").textContent = message;
  okBtn.textContent = okLabel;
  okBtn.className = danger ? "danger" : "primary";

  inp.hidden = inputDefault === null;
  if (inputDefault !== null) inp.value = inputDefault;

  sel.hidden = !selectOptions;
  sel.textContent = "";
  if (selectOptions) {
    for (const optVal of selectOptions) {
      const o = document.createElement("option");
      o.value = optVal; o.textContent = optVal;
      sel.appendChild(o);
    }
  }

  return new Promise((resolve) => {
    dlg.addEventListener("close", () => {
      const rv = dlg.returnValue;
      dlg.returnValue = "";
      if (rv !== "ok") { resolve(null); return; }
      if (inputDefault !== null) resolve(inp.value.trim() || null);
      else if (selectOptions) resolve(sel.value || null);
      else resolve(true);
    }, { once: true });
    dlg.showModal();
    if (inputDefault !== null) inp.focus();
  });
}

function getSlotMeta(side, slotId) {
  return (cfg.pdf_slots && cfg.pdf_slots[side] && cfg.pdf_slots[side][slotId]) || null;
}

function getBtnMap(side) {
  if (editLayer === "shift") {
    if (!cfg[side].shift_buttons) cfg[side].shift_buttons = {};
    return cfg[side].shift_buttons;
  }
  if (!cfg[side].buttons) cfg[side].buttons = {};
  return cfg[side].buttons;
}

function getSlotValue(side, slotId) {
  const meta = getSlotMeta(side, slotId);
  if (!meta) return "NONE";
  if (meta.type === "pending") return meta.pending_action || "NONE";
  if (meta.type === "btn") return getBtnMap(side)[meta.btn] || "NONE";
  if (meta.type === "axis") return (cfg[side].axes && cfg[side].axes[meta.axis]) || "NONE";
  if (meta.type === "hat_dir") return cfg[side].hat === "DPAD" ? "DPAD_" + meta.dir : "NONE";
  return "NONE";
}

function setSlotValue(side, slotId, val) {
  let meta = getSlotMeta(side, slotId);
  if (!meta) {
    if (!cfg.pdf_slots) cfg.pdf_slots = { stick: {}, throttle: {}, aux: {} };
    if (!cfg.pdf_slots.aux) cfg.pdf_slots.aux = {};
    if (!cfg.pdf_slots[side]) cfg.pdf_slots[side] = {};
    cfg.pdf_slots[side][slotId] = { type: "pending", pending_action: val };
    armedSlot = { side, slotId };
    updateArmBanner();
    setDirty(true);
    showToast(`Now press the physical button on your ${side} to link it!`);
    renderAll();
    return;
  }
  if (meta.type === "pending") { meta.pending_action = val; setDirty(true); return; }
  if (meta.type === "btn") {
    const bmap = getBtnMap(side);
    if (val === "NONE") delete bmap[meta.btn];
    else bmap[meta.btn] = val;
  } else if (meta.type === "axis") {
    if (val === "NONE") delete cfg[side].axes[meta.axis];
    else cfg[side].axes[meta.axis] = val;
  } else if (meta.type === "hat_dir") {
    cfg[side].hat = val.startsWith("DPAD") ? "DPAD" : "NONE";
  }
  setDirty(true);
  renderChecklist();
}

function styleSelect(sel, val) {
  const isTm = currentOutputMode() === "thrustmaster";
  const inactive = isTm && (XBOX_ONLY_ACTIONS.has(val) || XBOX_ONLY_AXES.has(val));
  sel.className = "pdf-select"
    + ((val.startsWith("KB_") || val.startsWith("MACRO:")) ? " kb" : (val !== "NONE" ? " assigned" : ""))
    + (inactive ? " inactive-mode" : "");
  sel.title = inactive ? "Xbox-only binding (not mapped in T.Flight Hotas 4 mode)" : "";
}

function ensureDiagramSlots(side, diagramKey) {
  const defaults = DIAGRAM_SLOT_DEFAULTS[diagramKey];
  if (!defaults) return;
  if (!cfg.pdf_slots) cfg.pdf_slots = { stick: {}, throttle: {}, aux: {} };
  if (!cfg.pdf_slots[side]) cfg.pdf_slots[side] = {};
  for (const [sid, meta] of Object.entries(defaults)) {
    if (!cfg.pdf_slots[side][sid]) {
      cfg.pdf_slots[side][sid] = { ...meta };
    }
  }
}

function renderSheet(side, boxes, container, diagramKey = null) {
  container.textContent = "";
  if (diagramKey) {
    ensureDiagramSlots(side, diagramKey);
    container.style.setProperty("--sheet-dark", `url('/img/${diagramKey}-dark.png')`);
    container.style.setProperty("--sheet-light", `url('/img/${diagramKey}.png')`);
  }
  const btnActions = getButtonActions();
  const axisOpts = getAxisOptions();
  for (const [slotId, x, y, w, h, bx, bw] of boxes) {
    const meta = getSlotMeta(side, slotId);
    const isAxis = (bx === null) || slotId.startsWith("AX_") || slotId.startsWith("Ax_") || slotId === "A1_X" || slotId === "A1_Y";
    const opts = isAxis ? axisOpts : btnActions;
    const curVal = getSlotValue(side, slotId);

    const sel = document.createElement("select");
    styleSelect(sel, curVal);
    sel.style.left = x + "%"; sel.style.top = y + "%";
    sel.style.width = w + "%"; sel.style.height = h + "%";
    sel.dataset.side = side; sel.dataset.slot = slotId;

    if (isAxis && !meta) {
      sel.addEventListener("mousedown", () => {
        if (!getSlotMeta(side, slotId)) {
          const guessAxis = slotId.replace("AX_", "ABS_").replace("Ax_", "ABS_");
          if (!cfg.pdf_slots[side]) cfg.pdf_slots[side] = {};
          cfg.pdf_slots[side][slotId] = { type: "axis", axis: guessAxis };
        }
      });
    }

    for (const [ov, ot, disabledForMode] of opts) {
      const o = document.createElement("option");
      o.value = ov; o.textContent = ot;
      if (ov === curVal) o.selected = true;
      else if (disabledForMode) o.disabled = true;
      sel.appendChild(o);
    }
    sel.addEventListener("change", () => {
      setSlotValue(side, slotId, sel.value);
      styleSelect(sel, sel.value);
    });
    container.appendChild(sel);

    if (bx !== null) {
      const badge = document.createElement("div");
      const isArmed = armedSlot && armedSlot.side === side && armedSlot.slotId === slotId;
      badge.className = "btn-badge" + (isArmed ? " armed" : "");
      badge.style.left = bx + "%"; badge.style.top = y + "%";
      badge.style.width = bw + "%"; badge.style.height = h + "%";
      badge.dataset.side = side; badge.dataset.slot = slotId;
      if (meta && meta.type === "btn") badge.textContent = "B" + meta.btn;
      else if (meta && meta.type === "pending") badge.textContent = "…";
      else if (meta && meta.type === "hat_dir") badge.textContent = "HAT";
      else badge.textContent = "—";
      badge.addEventListener("click", () => {
        document.querySelectorAll(".btn-badge.armed").forEach(b => b.classList.remove("armed"));
        armedSlot = { side, slotId };
        badge.classList.add("armed");
        updateArmBanner();
        showToast(`Armed ${slotId} — press physical button on ${side}`);
      });
      container.appendChild(badge);
    }
  }
}

function ensureDeckSlots(side, modelDef) {
  if (!modelDef || !modelDef.groups) return;
  if (!cfg.pdf_slots) cfg.pdf_slots = { stick: {}, throttle: {}, aux: {} };
  if (!cfg.pdf_slots[side]) cfg.pdf_slots[side] = {};
  for (const g of modelDef.groups) {
    for (const item of g.items) {
      if (!cfg.pdf_slots[side][item.id]) {
        cfg.pdf_slots[side][item.id] = { ...item.meta };
      }
    }
  }
}

function renderDeck(side, modelId, container, { embedded = false } = {}) {
  const modelDef = HARDWARE_MODELS[modelId];
  container.textContent = "";
  if (!modelDef) return;
  ensureDeckSlots(side, modelDef);

  const hdr = document.createElement("div");
  hdr.className = "deck-header";
  const left = document.createElement("div");
  const titleEl = document.createElement("div");
  titleEl.className = "deck-title";
  titleEl.textContent = embedded ? `${modelDef.name} — Extension Modules` : modelDef.name;
  left.appendChild(titleEl);
  if (modelDef.subtitle) {
    const subEl = document.createElement("div");
    subEl.className = "deck-sub";
    subEl.textContent = modelDef.subtitle;
    left.appendChild(subEl);
  }
  const pill = document.createElement("span");
  const hwName = connectedDevices[side] || "";
  pill.className = "pill " + (hwName ? "ok" : "warn");
  pill.textContent = hwName ? `USB: ${hwName}` : `${side.toUpperCase()} Standby`;
  hdr.append(left, pill);
  container.appendChild(hdr);

  if (!modelDef.groups || !modelDef.groups.length) {
    const empty = document.createElement("div");
    empty.className = "deck-empty";
    empty.textContent = "No device model selected for this Aux/Pedal slot. Choose T-Rudder Pedals, GNX SEM, GNX THQ, or GNX FSM-GA above.";
    container.appendChild(empty);
    return;
  }

  const btnActions = getButtonActions();
  const axisOpts = getAxisOptions();
  const grid = document.createElement("div");
  grid.className = "deck-grid";

  for (const grp of modelDef.groups) {
    const card = document.createElement("div");
    card.className = "deck-group";
    const gtitle = document.createElement("div");
    gtitle.className = "deck-group-title";
    gtitle.textContent = grp.title;
    card.appendChild(gtitle);

    const rows = document.createElement("div");
    rows.className = "deck-rows";
    for (const item of grp.items) {
      const slotId = item.id;
      const meta = getSlotMeta(side, slotId);
      const isAxis = item.kind === "axis" || (meta && meta.type === "axis");
      const opts = isAxis ? axisOpts : btnActions;
      const curVal = getSlotValue(side, slotId);

      const row = document.createElement("div");
      row.className = "deck-row" + (isAxis ? " no-badge" : "");

      const lbl = document.createElement("span");
      lbl.className = "deck-label";
      lbl.textContent = item.label;
      lbl.title = item.label;
      row.appendChild(lbl);

      const sel = document.createElement("select");
      styleSelect(sel, curVal);
      sel.dataset.side = side;
      sel.dataset.slot = slotId;
      for (const [ov, ot, disabledForMode] of opts) {
        const o = document.createElement("option");
        o.value = ov; o.textContent = ot;
        if (ov === curVal) o.selected = true;
        else if (disabledForMode) o.disabled = true;
        sel.appendChild(o);
      }
      sel.addEventListener("change", () => {
        setSlotValue(side, slotId, sel.value);
        styleSelect(sel, sel.value);
      });
      row.appendChild(sel);

      if (!isAxis) {
        const badge = document.createElement("div");
        const isArmed = armedSlot && armedSlot.side === side && armedSlot.slotId === slotId;
        badge.className = "btn-badge" + (isArmed ? " armed" : "");
        badge.dataset.side = side;
        badge.dataset.slot = slotId;
        if (meta && meta.type === "btn") badge.textContent = "B" + meta.btn;
        else if (meta && meta.type === "pending") badge.textContent = "…";
        else if (meta && meta.type === "hat_dir") badge.textContent = "HAT";
        else badge.textContent = "—";
        badge.addEventListener("click", () => {
          document.querySelectorAll(".btn-badge.armed").forEach(b => b.classList.remove("armed"));
          armedSlot = { side, slotId };
          badge.classList.add("armed");
          updateArmBanner();
          showToast(`Armed ${slotId} — press physical button on ${side}`);
        });
        row.appendChild(badge);
      }
      rows.appendChild(row);
    }
    card.appendChild(rows);
    grid.appendChild(card);
  }
  container.appendChild(grid);
}

function renderChecklist() {
  const allVals = new Set([
    ...Object.values((cfg.stick && cfg.stick.buttons) || {}),
    ...Object.values((cfg.stick && cfg.stick.shift_buttons) || {}),
    ...Object.values((cfg.throttle && cfg.throttle.buttons) || {}),
    ...Object.values((cfg.throttle && cfg.throttle.shift_buttons) || {}),
    ...Object.values((cfg.aux && cfg.aux.buttons) || {}),
    ...Object.values((cfg.aux && cfg.aux.shift_buttons) || {}),
    ...Object.values((cfg.stick && cfg.stick.axes) || {}),
    ...Object.values((cfg.throttle && cfg.throttle.axes) || {}),
    ...Object.values((cfg.aux && cfg.aux.axes) || {}),
    (cfg.stick && cfg.stick.hat) || "",
    (cfg.throttle && cfg.throttle.hat) || "",
    (cfg.aux && cfg.aux.hat) || "",
  ]);
  const el = document.getElementById("checklist");
  el.textContent = "";
  const list = GAMES[currentGameId()].checklist;
  for (const [label, keys] of list) {
    const ok = keys.some(k => allVals.has(k));
    const span = document.createElement("span");
    span.className = "chk-item" + (ok ? " bound" : "");
    span.textContent = (ok ? "✓ " : "○ ") + label;
    el.appendChild(span);
  }
}

