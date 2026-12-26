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

function getButtonActions() {
  const game = GAMES[currentGameId()];
  const mode = currentOutputMode();
  const isTm = mode === "thrustmaster";
  const isHotas = mode === "hotas";
  const out = [
    ["NONE", "— Unassigned —", false],
    ["SHIFT", "★ Shift Layer Modifier (Hold)", false],
    ["TOGGLE_A1_MODE", "★ Toggle A1 Ministick (Analog ↔ Hat ↔ Mouse)", false],
  ];
  for (const key of ACTION_ORDER) {
    const label = game.labels[key] || key;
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
  document.getElementById("opt-reactive-led-id").value = String(Number.isFinite(Number(s.reactive_led_id)) ? Number(s.reactive_led_id) : 10);
  document.getElementById("opt-opentrack").checked = !!s.opentrack_enabled;
  document.getElementById("opt-opentrack-port").value = String(Number(s.opentrack_port) || 4242);
  document.getElementById("opt-opentrack-target").value = s.opentrack_target || "camera";
  document.getElementById("opt-trim-step").value = String(Number(s.trim_step) || 0.025);
  document.getElementById("opt-sim-telemetry").checked = !!s.sim_telemetry_enabled;
  document.getElementById("opt-sim-telemetry-port").value = String(Number(s.sim_telemetry_port) || 47895);
  document.getElementById("opt-elite-status-path").value = s.elite_status_path || "";
  const wp = document.getElementById("btn-wizard-pill");
  if (wp) wp.style.display = s.onboarding_done ? "none" : "inline-flex";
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

function renderAll() {
  if (!cfg.aux) cfg.aux = { buttons: {}, shift_buttons: {}, axes: {}, hat: "DPAD" };
  renderSettings();
  renderChecklist();
  renderConflicts();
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
  const m = mode === "thrustmaster" ? "TM HOTAS" : "Xbox+KB";
  if (!running) {
    p.textContent = "Bridge: Stopped"; p.className = "pill bad"; btn.textContent = "Start Bridge";
  } else if (paused) {
    p.textContent = "Bridge: Paused"; p.className = "pill warn"; btn.textContent = "Stop Bridge";
  } else {
    p.textContent = `Bridge: ${m}${grabbed ? " (Grabbed)" : ""}`;
    p.className = "pill ok"; btn.textContent = "Stop Bridge";
  }
}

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
  else if (modalParam === "kneeboard") {
    buildKneeboardDOM(document.getElementById("kneeboard-body"));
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
document.getElementById("opt-reactive-led-id").addEventListener("change", e => { cfg.settings.reactive_led_id = Math.max(0, Math.min(127, Number(e.target.value) || 0)); setDirty(true); });
document.getElementById("opt-opentrack").addEventListener("change", e => { cfg.settings.opentrack_enabled = e.target.checked; setDirty(true); });
document.getElementById("opt-opentrack-port").addEventListener("change", e => { cfg.settings.opentrack_port = Math.max(1024, Math.min(65535, Number(e.target.value) || 4242)); setDirty(true); });
document.getElementById("opt-opentrack-target").addEventListener("change", e => { cfg.settings.opentrack_target = e.target.value; setDirty(true); });
document.getElementById("opt-trim-step").addEventListener("change", e => { cfg.settings.trim_step = Math.max(0.005, Math.min(0.15, Number(e.target.value) || 0.025)); setDirty(true); });
document.getElementById("opt-sim-telemetry").addEventListener("change", e => { cfg.settings.sim_telemetry_enabled = e.target.checked; setDirty(true); });
document.getElementById("opt-sim-telemetry-port").addEventListener("change", e => { cfg.settings.sim_telemetry_port = Math.max(1024, Math.min(65535, Number(e.target.value) || 47895)); setDirty(true); });
document.getElementById("opt-elite-status-path").addEventListener("change", e => { cfg.settings.elite_status_path = e.target.value.trim(); setDirty(true); });
document.getElementById("btn-dcs-export-lua").addEventListener("click", () => {
  const a = document.createElement("a");
  a.href = "/api/sim-telemetry/dcs-lua";
  a.download = "VKB-FlightDeck-Export.lua";
  a.click();
});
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
    btn.textContent = swapSides ? "⇄ Throttle Left · Stick Right" : "⇄ Stick Left · Throttle Right";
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
  b.textContent = editLayer === "shift" ? "Layer: SHIFT" : "Layer: Normal";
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

const toolsBtn = document.getElementById("btn-tools");
const toolsPop = document.getElementById("tools-menu");
const supportsAnchorPos = typeof CSS !== "undefined" && typeof CSS.supports === "function" && CSS.supports("position-area", "block-end");

function positionToolsPopover() {
  if (!toolsBtn || !toolsPop || supportsAnchorPos) return;
  if (!toolsPop.matches(":popover-open")) return;
  const rect = toolsBtn.getBoundingClientRect();
  const menuRect = toolsPop.getBoundingClientRect();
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
  toolsPop.style.left = `${Math.round(left)}px`;
  toolsPop.style.top = `${Math.round(top)}px`;
}

function closeToolsPopover() {
  if (toolsPop && toolsPop.matches(":popover-open")) toolsPop.hidePopover();
}

function getToolsMenuItems() {
  if (!toolsPop) return [];
  return [...toolsPop.querySelectorAll(".menu-item")].filter(el => !el.disabled && el.offsetParent !== null);
}

if (toolsBtn && toolsPop) {
  toolsPop.addEventListener("toggle", (e) => {
    const isOpen = e.newState === "open";
    toolsBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
    if (isOpen) {
      positionToolsPopover();
      if (!supportsAnchorPos) {
        window.addEventListener("resize", positionToolsPopover, { passive: true });
        window.addEventListener("scroll", positionToolsPopover, { passive: true });
      }
    } else if (!supportsAnchorPos) {
      window.removeEventListener("resize", positionToolsPopover);
      window.removeEventListener("scroll", positionToolsPopover);
    }
  });
  toolsBtn.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (!toolsPop.matches(":popover-open")) toolsPop.showPopover();
      const items = getToolsMenuItems();
      if (items.length) items[0].focus({ preventScroll: true });
    }
  });
  toolsPop.addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      closeToolsPopover();
      return;
    }
    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key)) return;
    const items = getToolsMenuItems();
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
function renderWatchersList() {
  const list = document.getElementById("watchers-list");
  list.textContent = "";
  const entries = Object.entries(watcherDraft || {});
  for (const [pat, prof] of entries) {
    const row = document.createElement("div");
    row.className = "watcher-row";
    const patInp = document.createElement("input");
    patInp.className = "dlg-input";
    patInp.value = pat;
    patInp.readOnly = true;
    const sel = document.createElement("select");
    sel.className = "dlg-select";
    const off = document.createElement("option");
    off.value = ""; off.textContent = "(Disabled)";
    sel.appendChild(off);
    const opts = [...new Set([...(cachedProfiles || []), ...(prof ? [prof] : [])])];
    for (const p of opts) {
      const o = document.createElement("option");
      o.value = p; o.textContent = p;
      sel.appendChild(o);
    }
    sel.value = prof || "";
    sel.addEventListener("change", () => { watcherDraft[pat] = sel.value; });
    const del = document.createElement("button");
    del.type = "button";
    del.className = "small danger-text";
    del.textContent = "×";
    del.title = `Remove ${pat}`;
    del.addEventListener("click", () => { delete watcherDraft[pat]; renderWatchersList(); });
    row.append(patInp, sel, del);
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

function updateTesterUI(data) {
  initTesterDOM();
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
document.getElementById("btn-tester-open-hud").addEventListener("click", () => {
  window.open("/hud", "_blank");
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
  const modeLbl = currentOutputMode() === "thrustmaster" ? "Thrustmaster T.Flight HOTAS" : "Xbox 360 + Keyboard";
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

  const macroRows = Object.entries(cfg.macros || {}).map(([n, spec]) => {
    const steps = (spec && spec.steps) ? spec.steps.map(x => typeof x === "string" ? x : x.action) : (Array.isArray(spec) ? spec : []);
    return [n, steps.join(" → ")];
  });
  if (macroRows.length) makeTable("Defined Macros", ["Macro", "Sequence"], macroRows);
  target.appendChild(grid);
}

document.getElementById("btn-kneeboard").addEventListener("click", () => {
  closeToolsPopover();
  buildKneeboardDOM(document.getElementById("kneeboard-body"));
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
  try {
    const res = await fetch("/api/kneeboard.svg");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const svg = await res.text();
    const blob = new Blob([svg], { type: "image/svg+xml" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = `kneeboard-${currentGameId()}.svg`; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1500);
  } catch (e) {
    showToast("SVG export failed: " + e.message, true);
  }
});
document.getElementById("btn-kneeboard-png").addEventListener("click", async () => {
  try {
    const res = await fetch("/api/kneeboard.svg");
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
      a.href = URL.createObjectURL(blob); a.download = `kneeboard-${currentGameId()}.png`; a.click();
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
  if (!dot) return;
  const { role, dz, expo, sat, points } = activeCurveParams();
  const xOut = data.xbox || {};
  let mag = 0;
  if (role === "LY") mag = Math.abs(Number(xOut.ly || 0)) / 32767;
  else if (role === "LX" || role === "global") mag = Math.max(Math.abs(Number(xOut.lx || 0)), Math.abs(Number(xOut.ly || 0))) / 32767;
  else if (role === "RX") mag = Math.abs(Number(xOut.rx || 0)) / 32767;
  else if (role === "RY") mag = Math.abs(Number(xOut.ry || 0)) / 32767;
  else if (role === "THROTTLE") mag = Number(data.throttle_norm || 0);
  else if (role === "TWIST_YAW" || role === "RUDDER_YAW") mag = Math.abs(Number(xOut.rx || 0)) / 32767;
  mag = Math.max(0, Math.min(1, mag));
  if (mag < 0.005) {
    dot.style.display = "none";
    return;
  }
  let y = 0;
  if (mag >= dz) {
    const m = Math.min(1, (mag - dz) / Math.max(1e-6, 1 - dz));
    y = (points ? evalCurvePoints(m, points) : Math.pow(m, expo)) * sat;
  }
  dot.setAttribute("cx", (mag * 140).toFixed(1));
  dot.setAttribute("cy", (84 - y * 84).toFixed(1));
  dot.style.display = "";
}

// ---------------------------------------------------------------------------
// Community Profile Share Codes (VKB1:...)
// ---------------------------------------------------------------------------
async function generateShareCode() {
  const out = document.getElementById("share-code-out");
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
    meta.textContent = `${(d.code || "").length} chars — ready to paste into Discord, Reddit, or GitHub.`;
  } catch (e) {
    meta.textContent = "Encode failed: " + e.message;
  }
}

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

function rgb3ToCss(rgb) {
  const c = v => Math.round((Math.max(0, Math.min(7, Number(v || 0))) / 7) * 255);
  return `rgb(${c(rgb[0])}, ${c(rgb[1])}, ${c(rgb[2])})`;
}

function renderLedPaletteModal() {
  const host = document.getElementById("led-palette-rows");
  host.textContent = "";
  for (const [key, def] of Object.entries(DEFAULT_LED_PALETTE)) {
    const cur = ledPaletteDraft[key] || { rgb: [...def.rgb], mode: def.mode };
    ledPaletteDraft[key] = { rgb: [...(cur.rgb || def.rgb)], mode: cur.mode || def.mode };
    const row = document.createElement("div");
    row.style.cssText = "display:grid;grid-template-columns:28px 150px 56px 56px 56px 128px auto;gap:6px;align-items:center;padding:5px 8px;border:1px solid var(--border);border-radius:6px;background:var(--panel);";
    const sw = document.createElement("div");
    sw.style.cssText = `width:22px;height:22px;border-radius:5px;border:1px solid var(--border-strong);background:${rgb3ToCss(ledPaletteDraft[key].rgb)};`;
    const lbl = document.createElement("span");
    lbl.style.cssText = "font-size:12px;font-weight:600;color:var(--text);";
    lbl.textContent = def.label;
    const chInputs = [0, 1, 2].map(ci => {
      const inp = document.createElement("input");
      inp.type = "number"; inp.min = "0"; inp.max = "7";
      inp.className = "dlg-input"; inp.style.marginBottom = "0";
      inp.title = ["Red (0-7)", "Green (0-7)", "Blue (0-7)"][ci];
      inp.value = String(ledPaletteDraft[key].rgb[ci]);
      inp.addEventListener("input", () => {
        ledPaletteDraft[key].rgb[ci] = Math.max(0, Math.min(7, Number(inp.value) || 0));
        sw.style.background = rgb3ToCss(ledPaletteDraft[key].rgb);
      });
      return inp;
    });
    const mSel = document.createElement("select");
    mSel.className = "dlg-select"; mSel.style.marginBottom = "0";
    for (const mv of ["off", "constant", "slow_blink", "fast_blink", "ultra_fast"]) {
      const o = document.createElement("option"); o.value = mv; o.textContent = mv;
      mSel.appendChild(o);
    }
    mSel.value = ledPaletteDraft[key].mode;
    mSel.addEventListener("change", () => { ledPaletteDraft[key].mode = mSel.value; });
    const testBtn = document.createElement("button");
    testBtn.type = "button"; testBtn.className = "small"; testBtn.textContent = "Test";
    testBtn.addEventListener("click", async () => {
      const st = document.getElementById("led-palette-preview-out");
      const [r1, g1, b1] = ledPaletteDraft[key].rgb;
      const ledId = Number((cfg.settings && cfg.settings.reactive_led_id) ?? 10);
      try {
        const res = await fetch("/api/hw/led/preview", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ led_id: ledId, r1, g1, b1, led_mode: ledPaletteDraft[key].mode }),
        });
        const d = await res.json();
        st.textContent = `[DRY RUN · ${def.label}] CRC=${d.crc_hex} | ${d.frame_hex}`;
      } catch (e) {
        st.textContent = "Preview failed: " + e.message;
      }
    });
    row.append(sw, lbl, chInputs[0], chInputs[1], chInputs[2], mSel, testBtn);
    host.appendChild(row);
  }
}

function openLedPaletteModal() {
  closeToolsPopover();
  ledPaletteDraft = JSON.parse(JSON.stringify(cfg.reactive_led_palette || {}));
  renderLedPaletteModal();
  document.getElementById("led-palette-dialog").showModal();
}

document.getElementById("btn-menu-led-palette").addEventListener("click", openLedPaletteModal);
document.getElementById("btn-led-palette").addEventListener("click", openLedPaletteModal);
document.getElementById("led-palette-reset").addEventListener("click", () => {
  ledPaletteDraft = {};
  renderLedPaletteModal();
});
document.getElementById("led-palette-cancel").addEventListener("click", () => {
  document.getElementById("led-palette-dialog").close();
});
document.getElementById("led-palette-save").addEventListener("click", () => {
  cfg.reactive_led_palette = JSON.parse(JSON.stringify(ledPaletteDraft));
  setDirty(true);
  document.getElementById("led-palette-dialog").close();
  showToast("Applied Reactive LED Palette — Save & Apply to activate.");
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
// 1-Click Bazzite / SteamOS Setup & Self-Updater
// ---------------------------------------------------------------------------
async function refreshSetupStatus() {
  const list = document.getElementById("setup-status-list");
  list.textContent = "Checking local setup…";
  try {
    const res = await fetch("/api/setup/status");
    const d = await res.json();
    document.getElementById("setup-version-badge").textContent = `v${d.version} (build ${d.build_id})`;
    document.getElementById("setup-udev-cmd").value = d.udev_command || "";
    const rows = [
      ["Desktop Launcher", d.desktop_installed, d.desktop_path],
      ["KDE Tray Autostart", d.tray_autostart_installed, d.autostart_path],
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
  if (res.ok) { cfg = await res.json(); setDirty(false); renderAll(); showToast(`Loaded "${name}"`); }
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
      for (const side of ["stick", "throttle", "aux"]) {
        for (const [ax, info] of Object.entries(data.axes_raw[side] || {})) {
          count += 1;
          const pct = Math.max(0, Math.min(100, Math.round(((info.val - info.min) / Math.max(1, info.max - info.min)) * 100)));
          const card = document.createElement("div");
          card.className = "axis-card";
          const top = document.createElement("div");
          top.className = "axis-card-top";
          const nameEl = document.createElement("strong");
          nameEl.textContent = `${side.toUpperCase()} ${ax}`;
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
