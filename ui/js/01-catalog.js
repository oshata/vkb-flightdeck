(function () {
  const m = document.getElementById("fd-js-errors");
  if (!m) return;
  const errs = [];
  const rec = (msg) => {
    errs.push(String(msg || "error"));
    m.content = errs.slice(0, 5).join(" | ");
  };
  window.addEventListener("error", (e) => rec(e.message || e.error));
  window.addEventListener("unhandledrejection", (e) => rec(e.reason));
})();

const TM_BTN_NUMS = {
  A: 1, B: 2, X: 3, Y: 4, LB: 5, RB: 6,
  BACK: 7, START: 8, L3: 9, R3: 10, FLARES: 11, HIGH_G: 12,
};
const XBOX_ONLY_ACTIONS = new Set(["LT", "RT"]);
const XBOX_ONLY_AXES = new Set(["RX", "RY"]);

const ACTION_ORDER = [
  "A", "B", "X", "Y", "LB", "RB", "HIGH_G", "FLARES",
  "LT", "RT", "R3", "L3", "BACK", "START",
  "DPAD_UP", "DPAD_DOWN", "DPAD_LEFT", "DPAD_RIGHT",
];

const XBOX_HINTS = {
  A: "Xbox A", B: "Xbox B", X: "Xbox X", Y: "Xbox Y",
  LB: "Xbox LB", RB: "Xbox RB", HIGH_G: "LT + RT", FLARES: "L3 + R3",
  LT: "Xbox LT", RT: "Xbox RT", R3: "Xbox R3", L3: "Xbox L3",
  BACK: "Xbox Back", START: "Xbox Start",
  DPAD_UP: "D-Pad Up", DPAD_DOWN: "D-Pad Down", DPAD_LEFT: "D-Pad Left", DPAD_RIGHT: "D-Pad Right",
};

const KB_ACTIONS = [
  ["MOUSE_LEFT", "Mouse Left Click (Cockpit Switch)"],
  ["MOUSE_RIGHT", "Mouse Right Click (Cockpit Switch)"],
  ["MOUSE_MIDDLE", "Mouse Middle Click (Cockpit Look)"],
  ["WHEEL_UP", "Mouse Wheel Up (Zoom / Speed Limiter)"],
  ["WHEEL_DOWN", "Mouse Wheel Down (Zoom / Speed Limiter)"],
  ["KB_ENTER", "Key: Enter (Menu OK)"],
  ["KB_ESC", "Key: Esc (Menu Back)"],
  ["KB_SPACE", "Key: Space (Strafe Up)"],
  ["KB_UP", "Key: Arrow Up"],
  ["KB_DOWN", "Key: Arrow Down"],
  ["KB_LEFT", "Key: Arrow Left"],
  ["KB_RIGHT", "Key: Arrow Right"],
  ["KB_TAB", "Key: Tab (Target Cycle)"],
  ["KB_F12", "Key: F12 (Screenshot)"],
  ["KB_M", "Key: M (Map)"],
  ["KB_F", "Key: F (Flaps)"],
  ["KB_C", "Key: C (Countermeasures / Cam)"],
  ["KB_G", "Key: G (Landing Gear)"],
  ["KB_T", "Key: T (Target)"],
  ["KB_Z", "Key: Z"],
  ["KB_X", "Key: X"],
  ["KB_A", "Key: A (Strafe L)"],
  ["KB_D", "Key: D (Strafe R)"],
  ["KB_W", "Key: W (Strafe Fwd)"],
  ["KB_S", "Key: S (Strafe Back)"],
  ["KB_LCTRL", "Key: LCtrl (Strafe Dn)"],
  ["KB_Q", "Key: Q (Roll L)"],
  ["KB_E", "Key: E (Roll R)"],
  ["KB_R", "Key: R"],
  ["KB_LSHIFT", "Key: LShift (Boost)"],
  ["KB_PLUS", "Key: = / + (Zoom In)"],
  ["KB_MINUS", "Key: - (Zoom Out)"],
  ["KB_KP_PLUS", "Key: Numpad + (FOV Zoom In)"],
  ["KB_KP_MINUS", "Key: Numpad - (FOV Zoom Out)"],
  ["KB_LBRACE", "Key: [ (Radar / Flaps Dec)"],
  ["KB_RBRACE", "Key: ] (Radar / Flaps Inc)"],
  ["KB_PGUP", "Key: Page Up (Trim / Next)"],
  ["KB_PGDN", "Key: Page Down (Trim / Prev)"],
  ["KB_COMMA", "Key: , (Prev)"],
  ["KB_DOT", "Key: . (Next)"],
  ["KB_1", "Key: 1"],
  ["KB_2", "Key: 2"],
  ["KB_3", "Key: 3"],
  ["KB_4", "Key: 4"],
  ["TRIM_PITCH_UP", "Software Trim: Pitch Up"],
  ["TRIM_PITCH_DOWN", "Software Trim: Pitch Down"],
  ["TRIM_ROLL_LEFT", "Software Trim: Roll Left"],
  ["TRIM_ROLL_RIGHT", "Software Trim: Roll Right"],
  ["TRIM_YAW_LEFT", "Software Trim: Yaw Left"],
  ["TRIM_YAW_RIGHT", "Software Trim: Yaw Right"],
  ["TRIM_RESET", "Software Trim: Reset All"],
  ["RAMP_1_INC", "Ramp 1: Increase Axis (Hold)"],
  ["RAMP_1_DEC", "Ramp 1: Decrease Axis (Hold)"],
  ["RAMP_1_RESET", "Ramp 1: Reset Axis"],
  ["RAMP_2_INC", "Ramp 2: Increase Axis (Hold)"],
  ["RAMP_2_DEC", "Ramp 2: Decrease Axis (Hold)"],
  ["RAMP_2_RESET", "Ramp 2: Reset Axis"],
];

const GAMES = {
  ac8: {
    name: "Ace Combat 7 / 8",
    recommended_mode: "xbox",
    labels: {
      A: "Machine Gun", B: "Fire Missile / Sp.Wpn", X: "Switch Sp.Wpn", Y: "Switch Target",
      LB: "Yaw Left", RB: "Yaw Right", HIGH_G: "High-G Turn", FLARES: "Flares",
      LT: "Airbrake", RT: "Accelerate", R3: "Change View", L3: "Left Stick Click",
      BACK: "Map / Radar", START: "Pause Menu",
      DPAD_UP: "Wingman / Radio Up", DPAD_DOWN: "Wingman / Radio Down",
      DPAD_LEFT: "Wingman / Radio Left", DPAD_RIGHT: "Wingman / Radio Right",
    },
    checklist: [
      ["Gun", ["A"]], ["Missile", ["B"]], ["Sp.Wpn", ["X"]], ["Target", ["Y"]],
      ["Yaw", ["LB", "RB", "TWIST_YAW", "RUDDER_YAW"]], ["High-G", ["HIGH_G"]],
      ["Flares", ["FLARES"]], ["D-Pad", ["DPAD"]],
    ],
    preset: {
      output_mode: "xbox",
      stick: {
        buttons: { "1": "A", "3": "B", "4": "X", "5": "Y", "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START", "13": "HIGH_G", "14": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "B", "2": "X", "3": "Y", "4": "LB", "5": "RB", "6": "R3", "7": "BACK", "8": "START", "9": "A", "10": "B", "11": "HIGH_G", "12": "HIGH_G", "13": "FLARES", "14": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE", "ABS_RX": "RX", "ABS_RY": "RY" },
        hat: "DPAD",
      },
    },
  },
  acz: {
    name: "Ace Combat Zero: The Belkan War (Steam)",
    recommended_mode: "xbox",
    labels: {
      A: "Machine Gun", B: "Fire Missile / Sp.Wpn", X: "Switch Sp.Wpn", Y: "Switch Target (Hold: Cam)",
      LB: "Yaw Left", RB: "Yaw Right", HIGH_G: "Autopilot / Level Flight", FLARES: "Unused in AC Zero",
      LT: "Airbrake / Decelerate", RT: "Accelerate / Afterburner", R3: "Change View", L3: "Left Stick Click",
      BACK: "Radar / Map Zoom", START: "Pause Menu",
      DPAD_UP: "Wingman: Attack", DPAD_DOWN: "Wingman: Cover",
      DPAD_LEFT: "Wingman: Disperse", DPAD_RIGHT: "Wingman: Sp.Wpn Allow",
    },
    checklist: [
      ["Gun", ["A"]], ["Missile", ["B"]], ["Sp.Wpn", ["X"]], ["Target", ["Y"]],
      ["Yaw", ["LB", "RB", "TWIST_YAW", "RUDDER_YAW"]], ["Autopilot", ["HIGH_G"]],
      ["Wingman", ["DPAD"]], ["Throttle", ["THROTTLE"]],
    ],
    preset: {
      output_mode: "xbox",
      stick: {
        buttons: { "1": "A", "3": "B", "4": "X", "5": "Y", "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START", "13": "HIGH_G", "14": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "B", "2": "X", "3": "Y", "4": "LB", "5": "RB", "6": "R3", "7": "BACK", "8": "START", "9": "A", "10": "B", "11": "HIGH_G", "12": "HIGH_G" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE", "ABS_RX": "RX", "ABS_RY": "RY" },
        hat: "DPAD",
      },
    },
  },
  pw: {
    name: "Project Wingman",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Primary Gun", B: "Fire Weapon", X: "Cycle Weapon", Y: "Target Nearest / Next",
      LB: "Yaw Left", RB: "Yaw Right", HIGH_G: "AOA Limiter / Drift", FLARES: "Countermeasures",
      LT: "Decelerate (Xbox)", RT: "Afterburner (Xbox)", R3: "Change Camera", L3: "Cockpit / Look",
      BACK: "Tactical Map", START: "Pause Menu",
      DPAD_UP: "Hat Up", DPAD_DOWN: "Hat Down", DPAD_LEFT: "Hat Left", DPAD_RIGHT: "Hat Right",
    },
    checklist: [
      ["Gun", ["A"]], ["Weapon", ["B"]], ["Cycle", ["X"]], ["Target", ["Y"]],
      ["Yaw", ["LB", "RB", "TWIST_YAW", "RUDDER_YAW"]], ["AOA", ["HIGH_G"]],
      ["Flares", ["FLARES"]], ["Throttle", ["THROTTLE"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "3": "B", "4": "X", "5": "Y", "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "START", "2": "BACK", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE" },
        hat: "DPAD",
      },
    },
  },
  sws: {
    name: "Star Wars: Squadrons",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Primary Lasers", B: "Left Auxiliary", X: "Right Auxiliary", Y: "Cycle Targets",
      LB: "Shields / Shunt Left", RB: "Shields / Shunt Right", HIGH_G: "Drift / Boost", FLARES: "Countermeasures",
      LT: "Throttle Down (Xbox)", RT: "Throttle Up (Xbox)", R3: "Target Ahead", L3: "Free Look",
      BACK: "Ping / Comms", START: "Pause Menu",
      DPAD_UP: "Power: Engines", DPAD_DOWN: "Power: Balance", DPAD_LEFT: "Power: Lasers", DPAD_RIGHT: "Power: Shields",
    },
    checklist: [
      ["Lasers", ["A"]], ["Aux L", ["B"]], ["Aux R", ["X"]], ["Target", ["Y"]],
      ["Boost/Drift", ["HIGH_G"]], ["Counter", ["FLARES"]],
      ["Power Hat", ["DPAD"]], ["Throttle", ["THROTTLE"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "3": "B", "4": "X", "5": "Y", "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "START", "2": "BACK", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE" },
        hat: "DPAD",
      },
    },
  },
  dcs: {
    name: "DCS World",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Trigger Stage 1 / Cannon", B: "Weapon Release", X: "Master Mode / Select", Y: "Target Designate / Lock",
      LB: "Wheel Brake / NWS", RB: "Speedbrake / Airbrake", HIGH_G: "Paddle Switch / G-Override", FLARES: "Countermeasures Program",
      LT: "Brake Down (Xbox)", RT: "Throttle Up (Xbox)", R3: "Center VR / TrackIR", L3: "Zoom View",
      BACK: "Kneeboard / Map", START: "Pause / Briefing",
      DPAD_UP: "Trim Nose Down", DPAD_DOWN: "Trim Nose Up", DPAD_LEFT: "Trim Roll Left", DPAD_RIGHT: "Trim Roll Right",
    },
    checklist: [
      ["Cannon", ["A"]], ["Release", ["B"]], ["Pitch/Roll", ["LX", "LY"]],
      ["Rudder", ["TWIST_YAW", "RUDDER_YAW"]], ["Throttle", ["THROTTLE"]], ["Trim Hat", ["DPAD"]],
      ["CMDS", ["FLARES"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y", "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START", "13": "HIGH_G" },
        shift_buttons: { "1": "KB_SPACE", "3": "KB_F12" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "START", "2": "BACK", "4": "LB", "5": "RB", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE" },
        hat: "DPAD",
      },
    },
  },
  elite: {
    name: "Elite Dangerous",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Primary Fire", B: "Secondary Fire", X: "Cycle Fire Group", Y: "Target Ahead",
      LB: "Thrust Down / Reverse", RB: "Boost", HIGH_G: "Flight Assist Toggle", FLARES: "Chaff / Heatsink",
      LT: "Reverse Thrust (Xbox)", RT: "Forward Thrust (Xbox)", R3: "Free Look / Headlook", L3: "Cargo Scoop / Gear",
      BACK: "System Map / Nav", START: "Game Menu",
      DPAD_UP: "Pips: Engines", DPAD_DOWN: "Pips: Reset", DPAD_LEFT: "Pips: Systems", DPAD_RIGHT: "Pips: Weapons",
    },
    checklist: [
      ["Primary", ["A"]], ["Secondary", ["B"]], ["Boost", ["RB"]], ["FA-Off", ["HIGH_G"]],
      ["Roll/Pitch", ["LX", "LY"]], ["Yaw", ["TWIST_YAW", "RUDDER_YAW"]], ["Pips Hat", ["DPAD"]],
      ["Throttle", ["THROTTLE"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y", "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "START", "2": "BACK", "4": "LB", "5": "RB", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE" },
        hat: "DPAD",
      },
    },
  },
  msfs: {
    name: "Microsoft Flight Simulator 2024",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Brakes (Hold)", B: "Landing Gear Toggle", X: "Flaps Extend", Y: "Flaps Retract",
      LB: "Speedbrakes Toggle", RB: "Autopilot Toggle", HIGH_G: "TO/GA / AP Override", FLARES: "Parking Brake",
      LT: "Left Brake (Xbox)", RT: "Right Brake (Xbox)", R3: "Cockpit / External View", L3: "Smart Cam Reset",
      BACK: "EFB / VFR Map", START: "Pause Menu",
      DPAD_UP: "Elevator Trim Down", DPAD_DOWN: "Elevator Trim Up", DPAD_LEFT: "Aileron Trim Left", DPAD_RIGHT: "Aileron Trim Right",
    },
    checklist: [
      ["Brakes", ["A"]], ["Gear", ["B"]], ["Flaps", ["X", "Y"]], ["Aileron/Elev", ["LX", "LY"]],
      ["Rudder", ["TWIST_YAW", "RUDDER_YAW"]], ["Throttle", ["THROTTLE"]], ["Trim", ["DPAD"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "3": "B", "4": "X", "5": "Y", "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "START", "2": "BACK", "4": "LB", "5": "RB", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE" },
        hat: "DPAD",
      },
    },
  },
  wt: {
    name: "War Thunder",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Small-Caliber Guns", B: "Cannons / Missiles", X: "Fire Secondary / Bombs", Y: "Lock Target / Radar",
      LB: "Airbrake Toggle", RB: "WEP / Combat Flaps", HIGH_G: "Gear / Flaps Toggle", FLARES: "Flares & Chaff",
      LT: "Throttle Down (Xbox)", RT: "Throttle Up (Xbox)", R3: "Toggle View", L3: "Zoom / Track",
      BACK: "Tactical Map", START: "Menu / Scoreboard",
      DPAD_UP: "Look Up", DPAD_DOWN: "Look Down", DPAD_LEFT: "Look Left", DPAD_RIGHT: "Look Right",
    },
    checklist: [
      ["Guns", ["A"]], ["Cannons", ["B"]], ["Ordnance", ["X"]], ["Lock", ["Y"]],
      ["Roll/Pitch", ["LX", "LY"]], ["Rudder", ["TWIST_YAW", "RUDDER_YAW"]], ["Throttle", ["THROTTLE"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "3": "B", "4": "X", "5": "Y", "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "START", "2": "BACK", "4": "LB", "5": "RB", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE" },
        hat: "DPAD",
      },
    },
  },
  il2: {
    name: "IL-2 Sturmovik: Great Battles",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Machine Guns (Group 1)", B: "Cannons (Group 2)", X: "Drop Bombs / Rockets", Y: "Bail Out / Canopy",
      LB: "Wheel Brakes", RB: "Boost / WEP", HIGH_G: "Landing Gear", FLARES: "Signal Flare / Bail",
      LT: "Left Brake (Xbox)", RT: "Right Brake (Xbox)", R3: "Reset / Center View", L3: "Gunsight Zoom",
      BACK: "Map Overlay", START: "Pause / Mission Menu",
      DPAD_UP: "Stabilizer Nose Down", DPAD_DOWN: "Stabilizer Nose Up", DPAD_LEFT: "Radiator / Mixture -", DPAD_RIGHT: "Radiator / Mixture +",
    },
    checklist: [
      ["MG", ["A"]], ["Cannon", ["B"]], ["Bombs", ["X"]], ["Aileron/Elev", ["LX", "LY"]],
      ["Rudder", ["TWIST_YAW", "RUDDER_YAW"]], ["Throttle", ["THROTTLE"]], ["Trim", ["DPAD"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "3": "B", "4": "X", "5": "Y", "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "START", "2": "BACK", "4": "LB", "5": "RB", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE" },
        hat: "DPAD",
      },
    },
  },
  sc: {
    name: "Star Citizen (6DoF HOSAS)",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Fire Group 1", B: "Fire Group 2", X: "Missile Lock / Launch", Y: "Target Under Reticle",
      LB: "Spacebrake", RB: "Boost / Afterburner", HIGH_G: "Decoupled Mode Toggle", FLARES: "Decoy / Noise",
      LT: "Strafe Back (Xbox)", RT: "Strafe Fwd (Xbox)", R3: "Quantum Drive", L3: "ESP / Gimbal Mode",
      BACK: "Starmap", START: "Game Menu",
      DPAD_UP: "Shields: Front / Power", DPAD_DOWN: "Shields: Reset", DPAD_LEFT: "Limiter Down", DPAD_RIGHT: "Limiter Up",
    },
    checklist: [
      ["Weapon 1", ["A"]], ["Weapon 2", ["B"]], ["Pitch/Yaw/Roll", ["LX", "LY", "TWIST_YAW"]],
      ["Strafe 6DoF", ["STRAFE_X", "STRAFE_Y", "STRAFE_Z"]], ["Boost", ["RB"]], ["Decoy", ["FLARES"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y", "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START", "13": "FLARES" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "HIGH_G", "2": "BACK", "4": "LB", "5": "RB", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "STRAFE_X", "ABS_Y": "STRAFE_Z", "ABS_RZ": "STRAFE_Y" },
        hat: "DPAD",
      },
    },
  },
  elite_hosas: {
    name: "Elite Dangerous (6DoF HOSAS)",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Primary Fire", B: "Secondary Fire", X: "Cycle Fire Group", Y: "Target Ahead",
      LB: "Vertical Down / Reverse", RB: "Boost", HIGH_G: "Flight Assist Off", FLARES: "Chaff / Heatsink",
      LT: "Strafe Back (Xbox)", RT: "Strafe Fwd (Xbox)", R3: "Supercruise / FSD", L3: "Cargo / Landing Gear",
      BACK: "Galaxy / System Map", START: "Pause Menu",
      DPAD_UP: "Pips: Engines", DPAD_DOWN: "Pips: Reset", DPAD_LEFT: "Pips: Systems", DPAD_RIGHT: "Pips: Weapons",
    },
    checklist: [
      ["Primary", ["A"]], ["Secondary", ["B"]], ["FA-Off", ["HIGH_G"]],
      ["Strafe 6DoF", ["STRAFE_X", "STRAFE_Y", "STRAFE_Z"]], ["Pips Hat", ["DPAD"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y", "6": "R3", "9": "BACK", "10": "START", "13": "FLARES" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "HIGH_G", "2": "BACK", "4": "LB", "5": "RB", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "STRAFE_X", "ABS_Y": "STRAFE_Z", "ABS_RZ": "STRAFE_Y" },
        hat: "DPAD",
      },
    },
  },
  generic: {
    name: "Generic Flight Sim (Custom)",
    recommended_mode: "thrustmaster",
    labels: {
      A: "Trigger 1 / Fire Primary", B: "Trigger 2 / Fire Secondary", X: "Action 3", Y: "Action 4",
      LB: "Button 5 / Left", RB: "Button 6 / Right", HIGH_G: "Boost / Special", FLARES: "Countermeasures",
      LT: "Brake (Xbox LT)", RT: "Thrust (Xbox RT)", R3: "View / Reset", L3: "Modifier / Look",
      BACK: "Map / UI Back", START: "Menu / Pause",
      DPAD_UP: "Hat Up", DPAD_DOWN: "Hat Down", DPAD_LEFT: "Hat Left", DPAD_RIGHT: "Hat Right",
    },
    checklist: [
      ["Trigger", ["A"]], ["Sec", ["B"]], ["Roll/Pitch", ["LX", "LY"]],
      ["Yaw", ["TWIST_YAW", "RUDDER_YAW", "LB", "RB"]], ["Throttle", ["THROTTLE"]], ["Hat", ["DPAD"]],
    ],
    preset: {
      output_mode: "thrustmaster",
      stick: {
        buttons: { "1": "A", "3": "B", "4": "X", "5": "Y", "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G" },
        axes: { "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW" },
        hat: "DPAD",
      },
      throttle: {
        buttons: { "1": "START", "2": "BACK", "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES" },
        axes: { "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE" },
        hat: "DPAD",
      },
    },
  },
};

function currentGameId() {
  const g = cfg.settings && cfg.settings.game;
  return (g && GAMES[g]) ? g : "ac8";
}

function currentOutputMode() {
  return (cfg.settings && cfg.settings.output_mode) || "xbox";
}

function getEffectiveGameLabels() {
  const base = (GAMES[currentGameId()] && GAMES[currentGameId()].labels) || {};
  const custom = (typeof cfg !== "undefined" && cfg && cfg.custom_labels) || {};
  return { ...base, ...custom };
}

function getButtonActions() {
  const labels = getEffectiveGameLabels();
  const mode = currentOutputMode();
  const isTm = mode === "thrustmaster";
  const isHotas = mode === "hotas";
  const out = [
    ["NONE", "— Unassigned —", false],
    ["SHIFT", "★ Shift Layer Modifier (Hold)", false],
    ["SHIFT_TOGGLE", "★ Shift Layer Modifier (Toggle / Sticky)", false],
    ["TOGGLE_A1_MODE", "★ Toggle A1 Ministick (Analog ↔ Hat ↔ Mouse)", false],
  ];
  for (const key of ACTION_ORDER) {
    const label = labels[key] || key;
    if (isHotas) {
      out.push([key, `${label} (HOTAS)`, false]);
    } else if (isTm) {
      if (XBOX_ONLY_ACTIONS.has(key)) {
        out.push([key, `${label} (Xbox-only)`, true]);
      } else if (TM_BTN_NUMS[key]) {
        out.push([key, `${label} (T.Flight B${TM_BTN_NUMS[key]})`, false]);
      } else {
        out.push([key, `${label} (T.Flight Hat)`, false]);
      }
    } else {
      out.push([key, `${label} (${XBOX_HINTS[key]})`, false]);
    }
  }
  if (isHotas) {
    for (let i = 15; i <= 32; i++) {
      out.push([`JOY_${i}`, `HOTAS Button ${i}`, false]);
    }
  }
  for (const [k, lbl] of KB_ACTIONS) {
    out.push([k, lbl, false]);
  }
  for (const mname of Object.keys((cfg && cfg.macros) || {})) {
    out.push(["MACRO:" + mname, "⚡ Macro: " + mname, false]);
  }
  return out;
}

function getAxisOptions() {
  const mode = currentOutputMode();
  const isTm = mode === "thrustmaster";
  const isHotas = mode === "hotas";
  if (isHotas) {
    return [
      ["NONE", "— Unassigned —", false],
      ["LX", "Roll (HOTAS X)", false],
      ["LY", "Pitch (HOTAS Y)", false],
      ["TWIST_YAW", "Yaw Twist (HOTAS Rz Analog)", false],
      ["RUDDER_YAW", "Rudder Pedals (HOTAS Rz Analog)", false],
      ["THROTTLE", "Throttle (Coupled / Split Z+Thr)", false],
      ["THROTTLE_L", "Throttle Left Engine (HOTAS Z)", false],
      ["THROTTLE_R", "Throttle Right Engine (HOTAS Thr)", false],
      ["AUX_SLIDER", "Aux Slider / Wheel (HOTAS Rudder)", false],
      ["STRAFE_X", "Strafe Left / Right (6DoF A/D)", false],
      ["STRAFE_Y", "Strafe Up / Down (6DoF Space/Ctrl)", false],
      ["STRAFE_Z", "Strafe Fwd / Back (6DoF W/S)", false],
      ["STEP_WHEEL", "Thumb Roller → Mouse Wheel Up/Down", false],
      ["STEP_ZOOM", "Thumb Roller → Zoom (Numpad +/-)", false],
      ["STEP_RADAR", "Thumb Roller → Radar / Flaps ([ / ])", false],
      ["STEP_TRIM", "Thumb Roller → Trim / Page (PgUp / PgDn)", false],
      ["STEP_CUSTOM", "Thumb Roller → Custom Step Actions", false],
      ["RX", "Camera X (HOTAS RX)", false],
      ["RY", "Camera Y (HOTAS RY)", false],
      ["MOUSE_X", "Cockpit Mouse Cursor X (REL_X)", false],
      ["MOUSE_Y", "Cockpit Mouse Cursor Y (REL_Y)", false],
    ];
  }
  if (isTm) {
    return [
      ["NONE", "— Unassigned —", false],
      ["LX", "Roll (T.Flight X)", false],
      ["LY", "Pitch (T.Flight Y)", false],
      ["TWIST_YAW", "Yaw Twist (T.Flight Rz Analog)", false],
      ["RUDDER_YAW", "Rudder Pedals (T.Flight Rz Analog)", false],
      ["THROTTLE", "Throttle (T.Flight 0–100%)", false],
      ["STRAFE_X", "Strafe Left / Right (6DoF A/D)", false],
      ["STRAFE_Y", "Strafe Up / Down (6DoF Space/Ctrl)", false],
      ["STRAFE_Z", "Strafe Fwd / Back (6DoF W/S)", false],
      ["STEP_WHEEL", "Thumb Roller → Mouse Wheel Up/Down", false],
      ["STEP_ZOOM", "Thumb Roller → Zoom (Numpad +/-)", false],
      ["STEP_RADAR", "Thumb Roller → Radar / Flaps ([ / ])", false],
      ["STEP_TRIM", "Thumb Roller → Trim / Page (PgUp / PgDn)", false],
      ["STEP_CUSTOM", "Thumb Roller → Custom Step Actions", false],
      ["RX", "Camera X (Xbox-only)", true],
      ["RY", "Camera Y (Xbox-only)", true],
      ["MOUSE_X", "Cockpit Mouse Cursor X (REL_X)", false],
      ["MOUSE_Y", "Cockpit Mouse Cursor Y (REL_Y)", false],
    ];
  }
  return [
    ["NONE", "— Unassigned —", false],
    ["LX", "Roll (Xbox LX)", false],
    ["LY", "Pitch (Xbox LY)", false],
    ["TWIST_YAW", "Yaw Twist (LB / RB)", false],
    ["RUDDER_YAW", "Rudder Pedals (LB / RB Yaw)", false],
    ["THROTTLE", "Throttle (LT / RT Split)", false],
    ["STRAFE_X", "Strafe Left / Right (6DoF A/D)", false],
    ["STRAFE_Y", "Strafe Up / Down (6DoF Space/Ctrl)", false],
    ["STRAFE_Z", "Strafe Fwd / Back (6DoF W/S)", false],
    ["STEP_WHEEL", "Thumb Roller → Mouse Wheel Up/Down", false],
    ["STEP_ZOOM", "Thumb Roller → Zoom (Numpad +/-)", false],
    ["STEP_RADAR", "Thumb Roller → Radar / Flaps ([ / ])", false],
    ["STEP_TRIM", "Thumb Roller → Trim / Page (PgUp / PgDn)", false],
    ["STEP_CUSTOM", "Thumb Roller → Custom Step Actions", false],
    ["RX", "Camera X (Xbox RX)", false],
    ["RY", "Camera Y (Xbox RY)", false],
    ["MOUSE_X", "Cockpit Mouse Cursor X (REL_X)", false],
    ["MOUSE_Y", "Cockpit Mouse Cursor Y (REL_Y)", false],
  ];
}

const SCG_DIAGRAM_SLOTS = {
  MT_A: { type: "btn", btn: "1" }, MT_B: { type: "btn", btn: "2" },
  A2_A: { type: "btn", btn: "3" }, B1_A: { type: "btn", btn: "4" },
  D1_A: { type: "btn", btn: "5" },
  A3_B: { type: "btn", btn: "6" }, A3_E: { type: "btn", btn: "7" },
  A3_C: { type: "btn", btn: "8" }, A3_D: { type: "btn", btn: "9" }, A3_A: { type: "btn", btn: "10" },
  A4_B: { type: "btn", btn: "11" }, A4_E: { type: "btn", btn: "12" },
  A4_C: { type: "btn", btn: "13" }, A4_D: { type: "btn", btn: "14" }, A4_A: { type: "btn", btn: "15" },
  C1_B: { type: "btn", btn: "16" }, C1_E: { type: "btn", btn: "17" },
  C1_C: { type: "btn", btn: "18" }, C1_D: { type: "btn", btn: "19" }, C1_A: { type: "btn", btn: "20" },
  RFT_B: { type: "btn", btn: "21" }, RFT_A: { type: "btn", btn: "22" },
  EN1_A: { type: "btn", btn: "23" }, EN1_B: { type: "btn", btn: "24" },
  SW1_A: { type: "btn", btn: "25" }, SW1_B: { type: "btn", btn: "26" },
  BASE_B: { type: "btn", btn: "27" }, BASE_A: { type: "btn", btn: "28" }, BASE_C: { type: "btn", btn: "29" },
  A1_A: { type: "btn", btn: "30" },
  A1_B: { type: "hat_dir", dir: "UP" }, A1_C: { type: "hat_dir", dir: "DOWN" },
  A1_D: { type: "hat_dir", dir: "LEFT" }, A1_E: { type: "hat_dir", dir: "RIGHT" },
  AX_X: { type: "axis", axis: "ABS_X" }, AX_Y: { type: "axis", axis: "ABS_Y" },
  AX_TWIST: { type: "axis", axis: "ABS_RZ" }, AX_THROTTLE: { type: "axis", axis: "ABS_Z" },
  A1_X: { type: "axis", axis: "ABS_RX" }, A1_Y: { type: "axis", axis: "ABS_RY" },
};

const DIAGRAM_SLOT_DEFAULTS = {
  "gladiator-lh": SCG_DIAGRAM_SLOTS,
  "ota-lh": SCG_DIAGRAM_SLOTS,
  "gunfighter-mcg": {
    AX_X: { type: "axis", axis: "ABS_X" }, AX_Y: { type: "axis", axis: "ABS_Y" },
    AX_TWIST: { type: "axis", axis: "ABS_RZ" }, AX_BRAKE: { type: "axis", axis: "ABS_Z" },
    AX_FLIP: { type: "axis", axis: "ABS_THROTTLE" },
    GC_X: { type: "axis", axis: "ABS_RX" }, GC_Y: { type: "axis", axis: "ABS_RY" },
    MM_X: { type: "axis", axis: "ABS_RX" }, MM_Y: { type: "axis", axis: "ABS_RY" },
    MT_A: { type: "btn", btn: "1" }, MT_B: { type: "btn", btn: "2" },
    GUN_A: { type: "btn", btn: "3" }, AP_A: { type: "btn", btn: "4" },
    LVL_A: { type: "btn", btn: "5" }, RF_A: { type: "btn", btn: "6" },
    BRAKE_A: { type: "btn", btn: "7" }, BRAKE_B: { type: "btn", btn: "8" }, BRAKE_C: { type: "btn", btn: "9" },
    GC_A: { type: "btn", btn: "10" }, GC_B: { type: "btn", btn: "11" }, GC_C: { type: "btn", btn: "12" },
    GC_D: { type: "btn", btn: "13" }, GC_E: { type: "btn", btn: "14" },
    MM_A: { type: "btn", btn: "15" }, MM_B: { type: "btn", btn: "16" }, MM_C: { type: "btn", btn: "17" },
    MM_D: { type: "btn", btn: "18" }, MM_E: { type: "btn", btn: "19" },
    RESET_A: { type: "btn", btn: "20" }, RESET_B: { type: "btn", btn: "21" }, RESET_C: { type: "btn", btn: "22" },
    RESET_D: { type: "btn", btn: "23" }, RESET_E: { type: "btn", btn: "24" },
    DC_A: { type: "btn", btn: "25" }, DC_B: { type: "btn", btn: "26" }, DC_C: { type: "btn", btn: "27" },
    DC_D: { type: "btn", btn: "28" }, DC_E: { type: "btn", btn: "29" },
    MANVR_A: { type: "btn", btn: "30" }, MANVR_B: { type: "btn", btn: "31" }, MANVR_C: { type: "btn", btn: "32" },
    MANVR_D: { type: "btn", btn: "33" }, MANVR_E: { type: "btn", btn: "34" },
    FT_A: { type: "btn", btn: "35" }, FT_B: { type: "btn", btn: "36" }, FT_C: { type: "btn", btn: "37" },
    FT_D: { type: "btn", btn: "38" }, FT_E: { type: "btn", btn: "39" },
  },
  "stecs-stem": {
    AX_lever: { type: "axis", axis: "ABS_Z" },
    LDG_UP: { type: "btn", btn: "33" }, LDG_NEU: { type: "btn", btn: "34" }, LDG_DN: { type: "btn", btn: "35" },
    RFT_A: { type: "btn", btn: "36" }, RFT_B: { type: "btn", btn: "37" },
    A1: { type: "btn", btn: "38" }, A2: { type: "btn", btn: "39" },
    B1: { type: "btn", btn: "40" }, B2: { type: "btn", btn: "41" }, B3: { type: "btn", btn: "42" },
    B4: { type: "btn", btn: "43" }, B5: { type: "btn", btn: "44" }, C1: { type: "btn", btn: "45" },
    SW1_UP: { type: "btn", btn: "46" }, SW1_BUT: { type: "btn", btn: "47" }, SW1_DN: { type: "btn", btn: "48" },
    SW2_UP: { type: "btn", btn: "49" }, SW2_BUT: { type: "btn", btn: "50" }, SW2_DN: { type: "btn", btn: "51" },
    EN1_CW: { type: "btn", btn: "52" }, EN1_CCW: { type: "btn", btn: "53" }, EN1_PUSH: { type: "btn", btn: "54" },
    EN2_CW: { type: "btn", btn: "55" }, EN2_CCW: { type: "btn", btn: "56" }, EN2_PUSH: { type: "btn", btn: "57" },
  },
  "stecs-atem": {
    Armed: { type: "btn", btn: "58" }, Safe: { type: "btn", btn: "59" },
    Number_1: { type: "btn", btn: "60" }, Number_2: { type: "btn", btn: "61" },
    Number_3: { type: "btn", btn: "62" }, Number_4: { type: "btn", btn: "63" },
    Multistick_Push: { type: "btn", btn: "64" }, Multistick_Up: { type: "btn", btn: "65" },
    Multistick_Right: { type: "btn", btn: "66" }, Multistick_Down: { type: "btn", btn: "67" },
    Multistick_Left: { type: "btn", btn: "68" }, Multistick_CW: { type: "btn", btn: "69" },
    Multistick_CCW: { type: "btn", btn: "70" },
  },
  "gnx-thq": {
    AX_L: { type: "axis", axis: "ABS_X" }, AX_C: { type: "axis", axis: "ABS_Y" }, AX_R: { type: "axis", axis: "ABS_Z" },
    ABUT_A1: { type: "btn", btn: "1" }, ABUT_A2: { type: "btn", btn: "2" },
    ABUT_A3: { type: "btn", btn: "3" }, ABUT_A4: { type: "btn", btn: "4" },
    BBUT_B1: { type: "btn", btn: "5" }, BBUT_B2: { type: "btn", btn: "6" },
    CBUT_C1: { type: "btn", btn: "7" }, CBUT_C2: { type: "btn", btn: "8" },
  },
  "gnx-sem": {
    AX_Flaps: { type: "axis", axis: "ABS_Z" }, AX_Gear: { type: "axis", axis: "ABS_RZ" },
    START: { type: "btn", btn: "1" }, A_A1: { type: "btn", btn: "2" }, A_A2: { type: "btn", btn: "3" },
    B1: { type: "btn", btn: "4" }, B2: { type: "btn", btn: "5" }, B3: { type: "btn", btn: "6" }, C1_A: { type: "btn", btn: "7" },
    LDG_UP: { type: "btn", btn: "8" }, LDG_NEU: { type: "btn", btn: "9" }, LDG_DN: { type: "btn", btn: "10" },
    FLAPS_1: { type: "btn", btn: "11" }, FLAPS_2: { type: "btn", btn: "12" }, FLAPS_3: { type: "btn", btn: "13" }, FLAPS_4: { type: "btn", btn: "14" },
    SW1_UP: { type: "btn", btn: "15" }, SW1_BUT: { type: "btn", btn: "16" }, SW1_DN: { type: "btn", btn: "17" },
    SW2_UP: { type: "btn", btn: "18" }, SW2_BUT: { type: "btn", btn: "19" }, SW2_DN: { type: "btn", btn: "20" },
    MODE_1: { type: "btn", btn: "21" }, MODE_2: { type: "btn", btn: "22" }, MODE_3: { type: "btn", btn: "23" }, MODE_4: { type: "btn", btn: "24" },
  },
  "gnx-fsm-ga": {
    HDG: { type: "btn", btn: "1" }, TRK: { type: "btn", btn: "2" }, NAV: { type: "btn", btn: "3" }, APR: { type: "btn", btn: "4" },
    AP: { type: "btn", btn: "5" }, FD: { type: "btn", btn: "6" }, YD: { type: "btn", btn: "7" }, VS: { type: "btn", btn: "8" },
    ALT: { type: "btn", btn: "9" }, LVL: { type: "btn", btn: "10" }, VNAV: { type: "btn", btn: "11" }, IAS: { type: "btn", btn: "12" },
    AVI: { type: "btn", btn: "13" }, LDGLHT: { type: "btn", btn: "14" }, STROBE: { type: "btn", btn: "15" }, NAVLHT: { type: "btn", btn: "16" },
    HDG_TRK_PUSH: { type: "btn", btn: "17" }, HDG_TRK_R: { type: "btn", btn: "18" }, HDG_TRK_L: { type: "btn", btn: "19" },
    ALT_SEL_PUSH: { type: "btn", btn: "20" }, ALT_SEL_R: { type: "btn", btn: "21" }, ALT_SEL_L: { type: "btn", btn: "22" },
    VS_ENC_UP: { type: "btn", btn: "23" }, VS_ENC_DN: { type: "btn", btn: "24" },
  },
  "gnx-thq-ww2": {
    AX_L: { type: "axis", axis: "ABS_X" }, AX_C: { type: "axis", axis: "ABS_Y" }, AX_R: { type: "axis", axis: "ABS_Z" },
    ABUT_A1: { type: "btn", btn: "1" }, ABUT_A2: { type: "btn", btn: "2" },
    ABUT_A3: { type: "btn", btn: "3" }, ABUT_A4: { type: "btn", btn: "4" },
    BBUT_B1: { type: "btn", btn: "5" }, BBUT_B2: { type: "btn", btn: "6" },
    CBUT_C1: { type: "btn", btn: "7" }, CBUT_C2: { type: "btn", btn: "8" },
    WW2_ButRed: { type: "btn", btn: "9" }, WW2_ButBlack: { type: "btn", btn: "10" },
    WW2_Rocker_Up: { type: "btn", btn: "11" }, WW2_Rocker_Down: { type: "btn", btn: "12" },
    WW2_Front_Left: { type: "btn", btn: "13" }, WW2_Front_Right: { type: "btn", btn: "14" },
  },
  "gunfighter-f14": {
    AX_X: { type: "axis", axis: "ABS_X" }, AX_Y: { type: "axis", axis: "ABS_Y" },
    AX_TWIST: { type: "axis", axis: "ABS_RZ" }, AX_DLC: { type: "axis", axis: "ABS_RX" },
    MT_A: { type: "btn", btn: "1" }, MT_B: { type: "btn", btn: "2" },
    WPN_OFF: { type: "btn", btn: "3" }, WPN_GUN: { type: "btn", btn: "4" },
    WPN_SW: { type: "btn", btn: "5" }, WPN_SP: { type: "btn", btn: "6" }, WPN_PUSH: { type: "btn", btn: "7" },
    WPN_REL: { type: "btn", btn: "8" }, DLC_PUSH: { type: "btn", btn: "9" },
    PADDLE: { type: "btn", btn: "10" }, NWS: { type: "btn", btn: "11" }, STEP: { type: "btn", btn: "12" },
    A1_A: { type: "btn", btn: "13" },
    A1_B: { type: "hat_dir", dir: "UP" }, A1_C: { type: "hat_dir", dir: "DOWN" },
    A1_D: { type: "hat_dir", dir: "LEFT" }, A1_E: { type: "hat_dir", dir: "RIGHT" },
  },
  "gladiator-f14": {
    AX_X: { type: "axis", axis: "ABS_X" }, AX_Y: { type: "axis", axis: "ABS_Y" },
    AX_TWIST: { type: "axis", axis: "ABS_RZ" }, AX_DLC: { type: "axis", axis: "ABS_RX" },
    AX_THROTTLE: { type: "axis", axis: "ABS_Z" },
    MT_A: { type: "btn", btn: "1" }, MT_B: { type: "btn", btn: "2" },
    WPN_OFF: { type: "btn", btn: "3" }, WPN_GUN: { type: "btn", btn: "4" },
    WPN_SW: { type: "btn", btn: "5" }, WPN_SP: { type: "btn", btn: "6" }, WPN_PUSH: { type: "btn", btn: "7" },
    WPN_REL: { type: "btn", btn: "8" }, DLC_PUSH: { type: "btn", btn: "9" },
    PADDLE: { type: "btn", btn: "10" }, NWS: { type: "btn", btn: "11" }, STEP: { type: "btn", btn: "12" },
    A1_A: { type: "btn", btn: "13" },
    A1_B: { type: "hat_dir", dir: "UP" }, A1_C: { type: "hat_dir", dir: "DOWN" },
    A1_D: { type: "hat_dir", dir: "LEFT" }, A1_E: { type: "hat_dir", dir: "RIGHT" },
    EN1_A: { type: "btn", btn: "23" }, EN1_B: { type: "btn", btn: "24" },
    SW1_A: { type: "btn", btn: "25" }, SW1_B: { type: "btn", btn: "26" },
    BASE_B: { type: "btn", btn: "27" }, BASE_A: { type: "btn", btn: "28" }, BASE_C: { type: "btn", btn: "29" },
  },
  "gunfighter-kg12": {
    AX_X: { type: "axis", axis: "ABS_X" }, AX_Y: { type: "axis", axis: "ABS_Y" },
    AX_TWIST: { type: "axis", axis: "ABS_RZ" },
    KG_TRIG: { type: "btn", btn: "1" }, KG_SAFE: { type: "btn", btn: "2" },
    KG_BOMB: { type: "btn", btn: "3" }, KG_SIDE: { type: "btn", btn: "4" }, KG_PINKY: { type: "btn", btn: "5" },
    A1_A: { type: "btn", btn: "6" },
    A1_B: { type: "hat_dir", dir: "UP" }, A1_C: { type: "hat_dir", dir: "DOWN" },
    A1_D: { type: "hat_dir", dir: "LEFT" }, A1_E: { type: "hat_dir", dir: "RIGHT" },
  },
  "gladiator-kg12": {
    AX_X: { type: "axis", axis: "ABS_X" }, AX_Y: { type: "axis", axis: "ABS_Y" },
    AX_TWIST: { type: "axis", axis: "ABS_RZ" }, AX_THROTTLE: { type: "axis", axis: "ABS_Z" },
    KG_TRIG: { type: "btn", btn: "1" }, KG_SAFE: { type: "btn", btn: "2" },
    KG_BOMB: { type: "btn", btn: "3" }, KG_SIDE: { type: "btn", btn: "4" }, KG_PINKY: { type: "btn", btn: "5" },
    A1_A: { type: "btn", btn: "6" },
    A1_B: { type: "hat_dir", dir: "UP" }, A1_C: { type: "hat_dir", dir: "DOWN" },
    A1_D: { type: "hat_dir", dir: "LEFT" }, A1_E: { type: "hat_dir", dir: "RIGHT" },
    EN1_A: { type: "btn", btn: "23" }, EN1_B: { type: "btn", btn: "24" },
    SW1_A: { type: "btn", btn: "25" }, SW1_B: { type: "btn", btn: "26" },
    BASE_B: { type: "btn", btn: "27" }, BASE_A: { type: "btn", btn: "28" }, BASE_C: { type: "btn", btn: "29" },
  },
  "stecs-stg-lh": {
    Ax_Throttle: { type: "axis", axis: "ABS_X" },
    Ax_STG_x: { type: "axis", axis: "ABS_RX" },
    Ax_STG_y: { type: "axis", axis: "ABS_RY" },
    Ax_Brake: { type: "axis", axis: "ABS_Z" },
    Ax_Laser: { type: "axis", axis: "ABS_RZ" },
    Base_7: { type: "btn", btn: "1" }, Base_6: { type: "btn", btn: "2" },
    Base_1: { type: "btn", btn: "3" }, Base_2: { type: "btn", btn: "4" },
    Base_3: { type: "btn", btn: "5" }, Base_4: { type: "btn", btn: "6" },
    Base_5: { type: "btn", btn: "7" },
    TRIG_1: { type: "btn", btn: "8" }, B1_1: { type: "btn", btn: "9" }, B2_1: { type: "btn", btn: "10" },
    H1_1: { type: "btn", btn: "11" }, H1_2: { type: "btn", btn: "12" }, H1_3: { type: "btn", btn: "13" },
    H2_1: { type: "btn", btn: "14" }, H2_2: { type: "btn", btn: "15" }, H2_3: { type: "btn", btn: "16" },
    Lim_1: { type: "btn", btn: "17" }, Lim_2: { type: "btn", btn: "18" }, Lim_3: { type: "btn", btn: "19" },
    Point_1: { type: "btn", btn: "20" }, Point_2: { type: "btn", btn: "21" },
    Point_3: { type: "btn", btn: "22" }, Point_4: { type: "btn", btn: "23" }, Point_5: { type: "btn", btn: "24" },
    HAT1_1: { type: "btn", btn: "25" },
    HAT1_2: { type: "hat_dir", dir: "UP" }, HAT1_3: { type: "hat_dir", dir: "DOWN" },
    HAT1_4: { type: "hat_dir", dir: "LEFT" }, HAT1_5: { type: "hat_dir", dir: "RIGHT" },
  },
};

const HARDWARE_MODELS = {
  gladiator_scg_rh: {
    slot: "stick", mode: "diagram", diagram: "gladiator",
    name: "Gladiator EVO (SCG Right)", tabLabel: "Gladiator EVO R",
  },
  gladiator_scg_lh: {
    slot: "stick", mode: "diagram", diagram: "gladiator-lh", unconfirmed: true,
    name: "Gladiator EVO (SCG Left) [Unconfirmed]", tabLabel: "Gladiator EVO L*",
  },
  ota_left_stick: {
    slot: "stick", mode: "diagram", diagram: "ota-lh", unconfirmed: true,
    name: "Gladiator EVO Omni Throttle (SCG Left) [Unconfirmed]", tabLabel: "Omni Throttle L*",
  },
  gunfighter_mcg: {
    slot: "stick", mode: "diagram", diagram: "gunfighter-mcg", unconfirmed: true,
    name: "Gunfighter Mk.III/IV (MCG Ultimate / Pro) [Unconfirmed]", tabLabel: "Gunfighter MCG*",
  },
  gladiator_f14: {
    slot: "stick", mode: "diagram", diagram: "gladiator-f14", unconfirmed: true,
    name: "Gladiator EVO (F-14 Combat Edition) [Unconfirmed]", tabLabel: "Gladiator F-14*",
  },
  gunfighter_f14: {
    slot: "stick", mode: "diagram", diagram: "gunfighter-f14", unconfirmed: true,
    name: "Gunfighter Mk.III/IV (F-14 Combat Edition) [Unconfirmed]", tabLabel: "Gunfighter F-14*",
  },
  gladiator_kg12: {
    slot: "stick", mode: "diagram", diagram: "gladiator-kg12", unconfirmed: true,
    name: "Gladiator EVO (WWII Combat / KG12) [Unconfirmed]", tabLabel: "Gladiator WWII*",
  },
  gunfighter_kg12: {
    slot: "stick", mode: "diagram", diagram: "gunfighter-kg12", unconfirmed: true,
    name: "Gunfighter Mk.III/IV (WWII Combat / KG12) [Unconfirmed]", tabLabel: "Gunfighter WWII*",
  },
  stecs_mini: {
    slot: "throttle", mode: "diagram", diagram: "stecs",
    name: "STECS Mini / Mini Plus", tabLabel: "STECS Mini",
  },
  stecs_max: {
    slot: "throttle", mode: "diagram_ext", diagram: "stecs", unconfirmed: true,
    extDiagrams: [["stecs-stem", "STEM Extension Module [Unconfirmed]"], ["stecs-atem", "ATEM Caution Panel [Unconfirmed]"]],
    name: "STECS Standard / Max (+ STEM & ATEM) [Unconfirmed]", tabLabel: "STECS + STEM/ATEM*",
  },
  stecs_stg_lh: {
    slot: "throttle", mode: "diagram", diagram: "stecs-stg-lh", unconfirmed: true,
    name: "STECS Space Throttle Grip (STG Left) [Unconfirmed]", tabLabel: "STECS Space L*",
  },
  stecs_stg_lh_max: {
    slot: "throttle", mode: "diagram_ext", diagram: "stecs-stg-lh", unconfirmed: true,
    extDiagrams: [["stecs-stem", "STEM Extension Module [Unconfirmed]"], ["stecs-atem", "ATEM Caution Panel [Unconfirmed]"]],
    name: "STECS Space Max (STG L + STEM & ATEM) [Unconfirmed]", tabLabel: "STECS Space Max*",
  },
  ota_left: {
    slot: "throttle", mode: "diagram", diagram: "ota-lh", unconfirmed: true,
    name: "Gladiator EVO Omni Throttle (SCG Left HOSAS) [Unconfirmed]", tabLabel: "Omni Throttle L*",
  },
  gnx_thq: {
    slot: "throttle", mode: "diagram", diagram: "gnx-thq", unconfirmed: true,
    name: "GNX THQ (Throttle Quadrant) [Unconfirmed]", tabLabel: "GNX THQ*",
  },
  gnx_thq_ww2: {
    slot: "throttle", mode: "diagram", diagram: "gnx-thq-ww2", unconfirmed: true,
    name: "GNX THQ WWII (Throttle Quadrant) [Unconfirmed]", tabLabel: "GNX THQ WWII*",
  },
  gnx_sem: {
    slot: "throttle", mode: "diagram", diagram: "gnx-sem", unconfirmed: true,
    name: "GNX SEM (Side Extension Module) [Unconfirmed]", tabLabel: "GNX SEM*",
  },
  none: {
    slot: "aux", mode: "deck",
    name: "None / Not Connected", tabLabel: "Pedals / Aux",
    subtitle: "Use the Pedals / Aux selector above to configure VKB T-Rudder Pedals or a 3rd USB extension module (GNX SEM, THQ, FSM-GA).",
    groups: [],
  },
  trudder: {
    slot: "aux", mode: "deck", unconfirmed: true,
    name: "VKB T-Rudder Pedals Mk.IV / Mk.V [Unconfirmed]", tabLabel: "T-Rudder Pedals*",
    subtitle: "Unconfirmed on physical hardware — bind your detected axis to RUDDER_YAW (analog Rz in T.Flight mode, or LB/RB yaw in Xbox mode).",
    groups: [
      {
        title: "Rudder Axis",
        items: [
          { id: "TR_Z", label: "Pedals Axis (ABS_Z / BlackBox)", kind: "axis", meta: { type: "axis", axis: "ABS_Z" } },
          { id: "TR_X", label: "Pedals Axis Alt (ABS_X)", kind: "axis", meta: { type: "axis", axis: "ABS_X" } },
          { id: "TR_RZ", label: "Pedals Axis Alt (ABS_RZ)", kind: "axis", meta: { type: "axis", axis: "ABS_RZ" } },
        ],
      },
    ],
  },
  gnx_sem_aux: {
    slot: "aux", mode: "diagram", diagram: "gnx-sem", unconfirmed: true,
    name: "GNX SEM (Aux Module) [Unconfirmed]", tabLabel: "GNX SEM*",
  },
  gnx_thq_aux: {
    slot: "aux", mode: "diagram", diagram: "gnx-thq", unconfirmed: true,
    name: "GNX THQ (Aux Module) [Unconfirmed]", tabLabel: "GNX THQ*",
  },
  gnx_thq_ww2_aux: {
    slot: "aux", mode: "diagram", diagram: "gnx-thq-ww2", unconfirmed: true,
    name: "GNX THQ WWII (Aux Module) [Unconfirmed]", tabLabel: "GNX THQ WWII*",
  },
  gnx_fsm_ga: {
    slot: "aux", mode: "diagram", diagram: "gnx-fsm-ga", unconfirmed: true,
    name: "GNX FSM-GA (Autopilot Panel) [Unconfirmed]", tabLabel: "GNX FSM-GA*",
  },
};

const GLADIATOR_BOXES = [
  ["A1_A", 10.45, 14.86, 22.30, 2.57, 7.58, 2.75],
  ["A1_B", 10.45, 17.59, 22.30, 2.57, 7.58, 2.75],
  ["A1_C", 10.45, 20.33, 22.30, 2.57, 7.58, 2.75],
  ["A1_D", 10.45, 23.06, 22.30, 2.57, 7.58, 2.75],
  ["A1_E", 10.45, 25.80, 22.30, 2.57, 7.58, 2.75],
  ["A2_A", 10.45, 33.57, 22.30, 2.81, 7.58, 2.75],
  ["RFT_A", 10.45, 41.58, 22.30, 2.57, 7.58, 2.75],
  ["RFT_B", 10.45, 44.32, 22.30, 2.57, 7.58, 2.75],
  ["MT_A", 10.38, 52.09, 22.30, 2.57, 7.50, 2.75],
  ["MT_B", 10.38, 54.82, 22.30, 2.57, 7.50, 2.75],
  ["C1_A", 10.38, 62.99, 22.30, 2.57, 7.50, 2.75],
  ["C1_B", 10.38, 65.72, 22.30, 2.57, 7.50, 2.75],
  ["C1_C", 10.38, 68.46, 22.30, 2.57, 7.50, 2.75],
  ["C1_D", 10.38, 71.19, 22.30, 2.57, 7.50, 2.75],
  ["C1_E", 10.38, 73.92, 22.30, 2.57, 7.50, 2.75],
  ["D1_A", 10.45, 81.25, 22.30, 2.81, 7.58, 2.75],
  ["SW1_A", 10.45, 88.81, 22.30, 2.57, 7.58, 2.75],
  ["SW1_B", 10.45, 91.54, 22.30, 2.57, 7.58, 2.75],
  ["B1_A", 73.03, 20.73, 22.30, 2.81, 70.15, 2.75],
  ["A4_A", 73.03, 28.22, 22.30, 2.57, 70.15, 2.75],
  ["A4_B", 73.03, 30.95, 22.30, 2.57, 70.15, 2.75],
  ["A4_C", 73.03, 33.69, 22.30, 2.57, 70.15, 2.75],
  ["A4_D", 73.03, 36.42, 22.30, 2.57, 70.15, 2.75],
  ["A4_E", 73.03, 39.16, 22.30, 2.57, 70.15, 2.75],
  ["A3_A", 73.03, 46.41, 22.30, 2.57, 70.15, 2.75],
  ["A3_B", 73.03, 49.15, 22.30, 2.57, 70.15, 2.75],
  ["A3_C", 73.03, 51.88, 22.30, 2.57, 70.15, 2.75],
  ["A3_D", 73.03, 54.62, 22.30, 2.57, 70.15, 2.75],
  ["A3_E", 73.03, 57.35, 22.30, 2.57, 70.15, 2.75],
  ["BASE_A", 73.03, 64.61, 22.30, 2.57, 70.15, 2.75],
  ["BASE_B", 73.03, 67.34, 22.30, 2.57, 70.15, 2.75],
  ["BASE_C", 73.03, 70.08, 22.30, 2.57, 70.15, 2.75],
  ["EN1_A", 73.03, 78.00, 22.30, 2.57, 70.15, 2.75],
  ["EN1_B", 73.03, 80.73, 22.30, 2.57, 70.15, 2.75],
  ["AX_X", 41.96, 83.18, 22.31, 2.57, null, 0],
  ["AX_Y", 41.96, 85.91, 22.31, 2.57, null, 0],
  ["AX_TWIST", 41.96, 88.65, 22.31, 2.57, null, 0],
  ["AX_THROTTLE", 41.96, 91.38, 22.31, 2.57, null, 0],
  ["A1_X", 73.02, 88.65, 22.31, 2.57, null, 0],
  ["A1_Y", 73.02, 91.38, 22.31, 2.57, null, 0],
];

const STECS_BOXES = [
  ["AFT_L", 10.45, 14.89, 22.30, 2.57, 7.58, 2.75],
  ["AFT_R", 10.45, 17.63, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_1", 10.45, 23.75, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_2", 10.45, 26.48, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_3", 10.45, 29.22, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_4", 10.45, 31.95, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_5", 10.45, 34.69, 22.30, 2.57, 7.58, 2.75],
  ["BRK_1", 10.45, 40.89, 22.30, 2.57, 7.58, 2.75],
  ["BRK_2", 10.45, 43.62, 22.30, 2.57, 7.58, 2.75],
  ["BRK_3", 10.45, 46.36, 22.30, 2.57, 7.58, 2.75],
  ["BRK_4", 10.45, 49.09, 22.30, 2.57, 7.58, 2.75],
  ["BRK_5", 10.45, 51.83, 22.30, 2.57, 7.58, 2.75],
  ["OP_1", 10.45, 57.93, 22.30, 2.57, 7.58, 2.75],
  ["OP_2", 10.45, 60.67, 22.30, 2.57, 7.58, 2.75],
  ["OP_3", 10.45, 63.40, 22.30, 2.57, 7.58, 2.75],
  ["OP_4", 10.45, 66.13, 22.30, 2.57, 7.58, 2.75],
  ["OP_5", 10.45, 68.87, 22.30, 2.57, 7.58, 2.75],
  ["Base_1", 12.03, 74.97, 20.72, 2.57, 9.15, 2.75],
  ["Base_2", 12.03, 77.71, 20.72, 2.57, 9.15, 2.75],
  ["Base_3", 12.03, 80.44, 20.72, 2.57, 9.15, 2.75],
  ["Base_4", 12.03, 83.17, 20.72, 2.57, 9.15, 2.75],
  ["Base_5", 12.03, 85.91, 20.72, 2.57, 9.15, 2.75],
  ["Base_6", 12.03, 88.64, 20.72, 2.57, 9.15, 2.75],
  ["Base_7", 12.03, 91.37, 20.72, 2.57, 9.15, 2.75],
  ["OTS_1", 41.74, 18.59, 22.30, 2.57, 38.86, 2.75],
  ["OTS_2", 41.74, 21.32, 22.30, 2.57, 38.86, 2.75],
  ["OTS_3", 41.74, 24.06, 22.30, 2.57, 38.86, 2.75],
  ["OTS_4", 41.74, 26.79, 22.30, 2.57, 38.86, 2.75],
  ["OTS_5", 41.74, 29.52, 22.30, 2.57, 38.86, 2.75],
  ["SIDE_ENCODE_1", 73.03, 24.98, 22.30, 2.57, 70.15, 2.75],
  ["SIDE_ENCODE_2", 73.03, 27.71, 22.30, 2.57, 70.15, 2.75],
  ["RST", 74.31, 34.02, 21.02, 2.57, 71.43, 2.75],
  ["ENT", 74.31, 36.75, 21.02, 2.57, 71.43, 2.75],
  ["WEP", 74.31, 39.49, 21.02, 2.57, 71.43, 2.75],
  ["RING_ENCODE_1", 73.03, 45.67, 22.30, 2.57, 70.15, 2.75],
  ["RING_ENCODE_2", 73.03, 48.40, 22.30, 2.57, 70.15, 2.75],
  ["FWD_TRIG_1", 73.03, 54.53, 22.30, 2.57, 70.15, 2.75],
  ["FWD_TRIG_2", 73.03, 57.26, 22.30, 2.57, 70.15, 2.75],
  ["MB2_1", 73.03, 63.39, 22.30, 2.57, 70.15, 2.75],
  ["MB2_2", 73.03, 66.12, 22.30, 2.57, 70.15, 2.75],
  ["MB2_3", 73.03, 68.86, 22.30, 2.57, 70.15, 2.75],
  ["MB2_4", 73.03, 71.59, 22.30, 2.57, 70.15, 2.75],
  ["MB2_5", 73.03, 74.33, 22.30, 2.57, 70.15, 2.75],
  ["MB1_1", 73.03, 80.44, 22.30, 2.57, 70.15, 2.75],
  ["MB1_2", 73.03, 83.18, 22.30, 2.57, 70.15, 2.75],
  ["MB1_3", 73.03, 85.91, 22.30, 2.57, 70.15, 2.75],
  ["MB1_4", 73.03, 88.65, 22.30, 2.57, 70.15, 2.75],
  ["MB1_5", 73.03, 91.38, 22.30, 2.57, 70.15, 2.75],
  ["Ax_MTG_L", 42.53, 74.97, 21.51, 2.57, null, 0],
  ["Ax_MTG_R", 42.53, 77.71, 21.51, 2.57, null, 0],
  ["Ax_Thumb", 42.53, 80.44, 21.51, 2.57, null, 0],
  ["Ax_OTS_x", 42.53, 83.18, 21.51, 2.57, null, 0],
  ["Ax_OTS_y", 42.53, 85.91, 21.51, 2.57, null, 0],
  ["Ax_MB1_x", 42.53, 88.65, 21.51, 2.57, null, 0],
  ["Ax_MB1_y", 42.53, 91.38, 21.51, 2.57, null, 0],
];

