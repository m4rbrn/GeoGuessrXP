import json, os, sys, time, random
import cv2, mss, numpy as np, pyautogui

if sys.platform == "win32":
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

pyautogui.FAILSAFE = True      # slam the mouse into a screen corner to abort
pyautogui.PAUSE = 0.05

MONITOR_INDEX = 1              # 1 = primary display
THRESH = 0.80
CAL_FILE = "calibration.json"

sct = mss.mss()
mon = sct.monitors[MONITOR_INDEX]
W, H = mon["width"], mon["height"]
REGIONS = {
    "left":  {"left": mon["left"],         "top": mon["top"], "width": W // 2, "height": H},
    "right": {"left": mon["left"] + W // 2, "top": mon["top"], "width": W // 2, "height": H},
}

# ---------- templates ----------
def load_template(name, side):
    for path in (f"templates/{name}_{side}.png", f"templates/{name}.png"):
        if os.path.exists(path):
            return cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    return None

TEMPLATES = {}
for side in ("left", "right"):
    for name in ("guess_active", "continue"):
        TEMPLATES[(name, side)] = load_template(name, side)
TEMPLATES[("play", "left")] = load_template("play", "left")

# ---------- vision ----------
def grab(region):
    img = np.array(sct.grab(region))
    return cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)

def find(side, name, thresh=THRESH):
    tpl = TEMPLATES.get((name, side))
    if tpl is None:
        raise RuntimeError(f"Missing template: {name} ({side})")
    region = REGIONS[side]
    res = cv2.matchTemplate(grab(region), tpl, cv2.TM_CCOEFF_NORMED)
    _, score, _, loc = cv2.minMaxLoc(res)
    if score < thresh:
        return None
    h, w = tpl.shape
    return region["left"] + loc[0] + w // 2, region["top"] + loc[1] + h // 2

def wait_for(side, name, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        pos = find(side, name)
        if pos:
            return pos
        time.sleep(0.3)
    return None

# ---------- input ----------
def click(x, y):
    pyautogui.moveTo(x + random.randint(-3, 3), y + random.randint(-3, 3),
                     duration=random.uniform(0.15, 0.4))
    pyautogui.click()

def rel(side, frac):
    r = REGIONS[side]
    return r["left"] + int(r["width"] * frac[0]), r["top"] + int(r["height"] * frac[1])

# ---------- calibration ----------
CAL_ITEMS = [
    ("map_hover", "the corner of the guess map (where hovering expands it)"),
    ("guess",     None),  # prompt text depends on side
]
GUESS_PROMPT = {
    "left":  "a spot INSIDE your target region (host should score)",
    "right": "a spot FAR from the target region, e.g. open ocean (guest should score 0)",
}

def record(side, key, desc, countdown=5):
    print(f"\n[{side.upper()}] Hover over {desc}")
    for i in range(countdown, 0, -1):
        print(f"  recording in {i}...", end="\r")
        time.sleep(1)
    x, y = pyautogui.position()
    r = REGIONS[side]
    frac = [round((x - r["left"]) / r["width"], 3), round((y - r["top"]) / r["height"], 3)]
    print(f"  saved {key} = {frac}          ")
    return frac

def calibrate():
    cfg = {}
    print("Make sure each window is on its IN-ROUND screen with the guess map visible.")
    input("Press Enter to begin...")
    for side in ("left", "right"):
        cfg[side] = {}
        for key, desc in CAL_ITEMS:
            desc = desc or GUESS_PROMPT[side]
            cfg[side][key] = record(side, key, desc)
    with open(CAL_FILE, "w") as f:
        json.dump(cfg, f, indent=2)
    print(f"\nSaved to {CAL_FILE}")

def load_cfg():
    with open(CAL_FILE) as f:
        return json.load(f)

def test():
    """Move the cursor to each calibrated point without clicking."""
    cfg = load_cfg()
    for side in ("left", "right"):
        for key in ("map_hover", "guess"):
            print(f"{side} {key}")
            pyautogui.moveTo(*rel(side, cfg[side][key]), duration=0.6)
            time.sleep(1.2)
    for side, name in [("left", "play"), ("left", "guess_active"), ("right", "guess_active"),
                       ("left", "continue"), ("right", "continue")]:
        print(f"template {name} ({side}):", "found" if find(side, name) else "not on screen right now")

# ---------- game loop ----------
def make_guess(side, cfg):
    # Expand the map
    pyautogui.moveTo(*rel(side, cfg[side]["map_hover"]), duration=0.3)
    time.sleep(0.8)
    # Click the target spot: drops the pin and focuses this window
    click(*rel(side, cfg[side]["guess"]))
    time.sleep(0.7)                 # let the pin and Guess button settle
    pyautogui.press("space")        # submits the guess in the focused window
    time.sleep(0.8)
    return True

def play_game(cfg):
    pos = wait_for("left", "play", timeout=120)
    if not pos:
        raise RuntimeError("Play button not found")
    click(*pos)
    time.sleep(random.uniform(4, 7))            # loading / countdown

    if not make_guess("left", cfg):
        raise RuntimeError("Left guess failed")
    if not make_guess("right", cfg):
        raise RuntimeError("Right guess failed")

    for side in ("left", "right"):
        pos = wait_for(side, "continue", timeout=60)
        if not pos:
            raise RuntimeError(f"Continue not found ({side})")
        click(*pos)
        time.sleep(random.uniform(0.5, 1.5))

def run():
    cfg = load_cfg()
    while True:
        try:
            play_game(cfg)
        except Exception as e:
            print("Round failed:", e)
            time.sleep(5)
        time.sleep(random.uniform(2, 5))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    {"calibrate": calibrate, "test": test, "run": run}[cmd]()