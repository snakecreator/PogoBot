import json
import os

ROOT_DIR = os.path.join(os.path.dirname(__file__), "..")
CONFIG_PATH = os.path.join(ROOT_DIR, "config.json")
MODEL_PATH = os.path.join(ROOT_DIR, "models", "pogo_yolo.pt")


def test_config_file_exists():
    """Checks whether the config.json file even exists"""
    assert os.path.exists(CONFIG_PATH), "The config.json file does not exist!"


def test_config_json_structure():
    """Checks if the file is a valid JSON file and contains the required fields"""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    required_keys = [
        "timeout_seconds",
        "click_interval_seconds",
        "battle_duration_seconds",
        "yolo_confidence",
        "ratio_attack",
        "ratio_switch_slot2",
    ]

    for key in required_keys:
        assert key in config, f"Missing key in config.json: {key}"


def test_config_ratios_validation():
    """Checks if the screen ratios are two-element arrays within the range [0.0, 1.0] 
    (0% screen resolution, 100% screen resolution)"""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    for key in ["ratio_attack", "ratio_switch_slot2"]:
        coords = config[key]
        assert isinstance(coords, list), f"{key}  must be a list"
        assert len(coords) == 2, f"{key} must contain exactly two elements [X, Y]"
        assert 0.0 <= coords[0] <= 1.0, f"{key}[0] must be in range of 0.0-1.0"
        assert 0.0 <= coords[1] <= 1.0, f"{key}[1] must be in range of 0.0-1.0"

def test_yolo_model_exists():
    """Checks if the trained YOLO model file exists and is not empty"""
    assert os.path.exists(MODEL_PATH), f"Trained YOLO model not found at {MODEL_PATH}!"
    assert os.path.isfile(MODEL_PATH), "pogo_yolo.pt is not a regular file!"
    assert os.path.getsize(MODEL_PATH) > 0, "pogo_yolo.pt is empty!"