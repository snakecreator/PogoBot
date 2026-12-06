"""
Pokémon GO Auto Battle Bot
Automatically battles Candela in the Great League using the team [any 1st Pokémon, Vaporeon, any 3rd Pokémon]. 
Checks if Vaporeon is in the appropriate slot before starting the battle.
Switches to the 2nd slot at the start of the battle.

HOW TO RUN:
python bot.py                     # battle indefinitely
python bot.py --fights 50         # stop after 50 battles
python bot.py --minutes 120       # stop after 2 hours
python bot.py --help              # shows usage 
"""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime

import cv2
from ultralytics import YOLO

# ── Configuration ─────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "pogo_yolo.pt")
SCREENSHOT_PATH = os.path.join(os.path.dirname(__file__), "pogo_screen.png")
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

with open(CONFIG_PATH, "r", encoding="utf-8") as file:
    CONFIG = json.load(file)

# Maximum wait time for an interface element (seconds)
TIMEOUT = CONFIG["timeout_seconds"]

# Time interval between repeated attack taps (seconds)
CLICK_INTERVAL = CONFIG["click_interval_seconds"]

# Assumed maximum duration of a single battle (seconds)
BATTLE_DURATION = CONFIG["battle_duration_seconds"]

# YOLO detection confidence threshold (0.0 - 1.0)
CONFIDENCE = CONFIG.get("yolo_confidence", 0.60)

# Relative tap coordinates on the screen (X%, Y%)
RATIO_ATTACK = tuple(CONFIG["ratio_attack"])               # Bottom-center (attack and shield)
RATIO_SWITCH_SLOT2 = tuple(CONFIG["ratio_switch_slot2"])   # Right side (switch to 2nd slot)

# Global variables for screen dimensions and YOLO model
SCREEN_W = 0
SCREEN_H = 0
MODEL = None

def get_screen_resolution():
    """Retrieves screen width and height of the connected phone via ADB."""
    res = subprocess.run(
        ["adb", "shell", "wm", "size"], check=False, capture_output=True, text=True
    )
    size_str = res.stdout.split(":")[-1].strip()
    width, height = map(int, size_str.split("x"))
    return width, height

# ── ADB ───────────────────────────────────────────────────────────────────────
def screenshot():
    """Captures a screenshot from the phone."""
    with open(SCREENSHOT_PATH, "wb") as f:
        subprocess.run(
            ["adb", "exec-out", "screencap", "-p"],
            stdout=f,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    return cv2.imread(SCREENSHOT_PATH)

def tap(x, y):
    """Taps on point (x, y) on the phone screen."""
    subprocess.run(
        ["adb", "shell", "input", "tap", str(x), str(y)],
        check=False, 
        stderr=subprocess.DEVNULL,
    )

def tap_ratio(ratio_x, ratio_y):
    """Taps on a point calculated from relative coordinates to actual pixels."""
    x = int(SCREEN_W * ratio_x)
    y = int(SCREEN_H * ratio_y)
    tap(x, y)

# ── YOLO Object Detection ─────────────────────────────────────────────────────
def find_object(screen, target_class, conf_threshold=CONFIDENCE):
    """
    Runs YOLO inference on the screen image to find target_class.
    Returns (confidence, cx, cy) of the best matching detection, or (0.0, 0, 0).
    """
    if screen is None:
        return 0.0, 0, 0

    results = MODEL.predict(screen, conf=conf_threshold, verbose=False)
    best_conf = 0.0
    best_cx, best_cy = 0, 0

    for box in results[0].boxes:
        cls_id = int(box.cls[0])
        cls_name = MODEL.names[cls_id]
        conf = float(box.conf[0])

        if cls_name == target_class and conf > best_conf:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            best_conf = conf
            best_cx = int((x1 + x2) / 2)
            best_cy = int((y1 + y2) / 2)

    return best_conf, best_cx, best_cy


def verify_vaporeon_slot2(screen):
    """
    Checks if 'vaporeon_icon' is present in the middle column (2nd party slot).
    """
    conf, cx, cy = find_object(screen, "vaporeon_icon")
    if conf < CONFIDENCE:
        log("  Vaporeon not detected on party selection screen!")
        return False

    rel_x = cx / SCREEN_W
    log(f"  Found vaporeon_icon (conf={conf:.2f}) @ rel_x={rel_x:.2f} ({cx}, {cy})")

    # Slot 2 sits in the center column of the 3-Pokemon party screen
    if 0.35 <= rel_x <= 0.65:
        return True

    log(f"  ERROR: Vaporeon is not in the 2nd slot (rel_x={rel_x:.2f}, expected 0.35-0.65)")
    return False


def wait_for(target_class, timeout=TIMEOUT, conf_threshold=CONFIDENCE):
    """
    Waits for a YOLO class to appear on screen.
    Returns (x, y) coordinates or None if timed out.
    """
    log(f"  Waiting for: {target_class}")
    start = time.time()
    while time.time() - start < timeout:
        screen = screenshot()
        conf, cx, cy = find_object(screen, target_class, conf_threshold)
        if conf >= conf_threshold:
            log(f"  Found {target_class} (conf={conf:.2f}) @ ({cx}, {cy})")
            return cx, cy
        time.sleep(0.4)
    log(f"  TIMEOUT: {target_class} not found after {timeout}s")
    return None


def wait_and_tap(target_class, timeout=TIMEOUT, delay_after=0.5):
    """
    Waits for an element and taps it. Returns True if successful.
    """
    pos = wait_for(target_class, timeout)
    if pos is None:
        return False
    time.sleep(0.1)
    tap(*pos)
    time.sleep(delay_after)
    return True


# ── Logging ───────────────────────────────────────────────────────────────────
def log(msg):
    now = datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] {msg}")


# ── Main Logic ────────────────────────────────────────────────────────────────
def run_single_battle(number):
    log(f"═══ Battle #{number} ═══")

    # 1. Tap Candela icon
    log("Step 1: Candela")
    if not wait_and_tap("candela_icon", delay_after=1.0):
        log("ERROR: Candela not found. Are you on the starting screen?")
        return False

    # 2. Tap BATTLE button
    log("Step 2: BATTLE")
    if not wait_and_tap("battle_btn", delay_after=1.0):
        log("ERROR: BATTLE button not found")
        return False

    # 3. Tap Great League
    log("Step 3: Great League")
    if not wait_and_tap("great_league", delay_after=1.0):
        log("ERROR: Great League option not found")
        return False

    # 4. Verify Vaporeon in Slot 2 and tap USE THIS PARTY
    log("Step 4: Verifying Vaporeon (Slot 2) & USE THIS PARTY")
    party_pos = wait_for("use_this_party")
    if party_pos is None:
        log("ERROR: USE THIS PARTY button not found")
        return False
    screen = screenshot()
    if not verify_vaporeon_slot2(screen):
        log("ERROR: Team validation failed (Vaporeon missing from 2nd slot)")
        return False

    time.sleep(0.1)
    tap(*party_pos)
    time.sleep(2.0)

    # 5. Switch to Vaporeon (tap slot 2 repeatedly for 3s)
    log("Step 5: Switching to Vaporeon")
    time.sleep(5)  # wait 5s after clicking USE THIS PARTY
    swap_end_time = time.time() + 3
    while time.time() < swap_end_time:
        tap_ratio(*RATIO_SWITCH_SLOT2)
        time.sleep(0.04)

# 6. Tap repeatedly via persistent ADB shell while scanning for YOU WIN in background
    log(f"Step 6: Tapping & scanning for YOU WIN (max {BATTLE_DURATION}s)")
    battle_end_time = time.time() + BATTLE_DURATION
    win_event = threading.Event()

    def scan_for_win():
        time.sleep(25.0) # the battle takes at least 25 s
        win_hits = 0
        while not win_event.is_set() and time.time() < battle_end_time:
            screen = screenshot()
            conf, _cx, _cy = find_object(screen, "you_win", conf_threshold=0.65)
            if conf >= 0.65:
                win_hits += 1
                log(f"YOU WIN candidate ({win_hits}/2, conf={conf:.2f})")
                if win_hits >= 2:
                    log("YOU WIN confirmed!")
                    win_event.set()
                    return
            else:
                win_hits = 0
            time.sleep(1.0)

    scanner_thread = threading.Thread(target=scan_for_win, daemon=True)
    scanner_thread.start()

    atk_x = int(SCREEN_W * RATIO_ATTACK[0])
    atk_y = int(SCREEN_H * RATIO_ATTACK[1])
    tap_cmd = f"input tap {atk_x} {atk_y}\n".encode()

    adb_proc = subprocess.Popen(
        ["adb", "shell"],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        while time.time() < battle_end_time and not win_event.is_set():
            if adb_proc.stdin:
                adb_proc.stdin.write(tap_cmd)
                adb_proc.stdin.flush()
            time.sleep(0.1)  
    finally:
        win_event.set()
        if adb_proc.stdin:
            adb_proc.stdin.close()
        adb_proc.terminate()

    # 7. Tap checkmark
    log("Step 7: Confirming YOU WIN")
    if not wait_and_tap("checkmark", timeout=15, delay_after=2.0):
        log("ERROR: Checkmark not found")
        return False

    # 8. Wait for return to starting screen
    log("Step 8: Waiting for starting screen")
    if wait_for("training", timeout=10) is None:
        log("WARNING: Starting screen did not appear, continuing anyway")

    log(f"Battle #{number} completed successfully!")
    return True

def main():
    parser = argparse.ArgumentParser(description="Pokemon GO Auto Battle Bot")
    parser.add_argument("--fights", type=int, default=0,
                        help="Number of fights (0 = infinite)")
    parser.add_argument("--minutes", type=int, default=0,
                        help="Runtime duration in minutes (0 = infinite)")
    args = parser.parse_args()
    if not os.path.exists(MODEL_PATH):
        print(f"ERROR: YOLO model not found at {MODEL_PATH}")
        sys.exit(1)

    # Check ADB connection
    result = subprocess.run(["adb", "devices"], check=False, capture_output=True, text=True)
    if "device" not in result.stdout:
        print("ERROR: Device is not connected or ADB is not running.")
        print("Run: adb devices")
        sys.exit(1)

    global SCREEN_W, SCREEN_H, MODEL
    SCREEN_W, SCREEN_H = get_screen_resolution()
    log(f"Detected screen resolution: {SCREEN_W}x{SCREEN_H}")

    log(f"Loading YOLO model from {MODEL_PATH}...")
    MODEL = YOLO(MODEL_PATH)

    log("Bot started!")
    if args.fights:
        log(f"Target: {args.fights} fights")
    if args.minutes:
        log(f"Target: {args.minutes} minutes")
    log("Switch to the Battle screen in Pokemon GO. You have 5 seconds...")
    time.sleep(5)

    fight_number = 0
    errors = 0
    start_time = time.time()
    time_limit = args.minutes * 60 if args.minutes else 0

    try:
        while True:
            # Check limits
            if args.fights and fight_number >= args.fights:
                log(f"Reached limit of {args.fights} fights. Exiting.")
                break
            if time_limit and (time.time() - start_time) >= time_limit:
                log(f"Reached limit of {args.minutes} minutes. Exiting.")
                break

            fight_number += 1
            success = run_single_battle(fight_number)

            if not success:
                errors += 1
                log(f"Error in battle #{fight_number}. Total errors: {errors}")
                if errors >= 3:
                    log("3 consecutive errors. Stopping bot.")
                    break
                log("Waiting 10s and retrying...")
                time.sleep(10)
            else:
                errors = 0  # reset error counter on success
                time.sleep(1)  # brief pause between battles

    except KeyboardInterrupt:
        log("Stopped by user (Ctrl+C)")

    # Summary
    total_time = int(time.time() - start_time)
    log("=== Summary ===")
    log(f"Fights: {fight_number}")
    log(f"Time: {total_time // 60}m {total_time % 60}s")

    # System notifications
    if sys.platform.startswith("linux"):
        subprocess.run([
            "notify-send",
            "Pokemon GO Bot",
            f"Finished! Fights: {fight_number}, Time: {total_time // 60}m"
        ], check=False, stderr=subprocess.DEVNULL)
    else:
        log(f"Finished! Fights: {fight_number}, Time: {total_time // 60}m")


if __name__ == "__main__":
    main()
