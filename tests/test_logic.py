from unittest.mock import MagicMock, patch

import numpy as np

import bot


def test_get_screen_resolution_parsing():
    """Checks whether the function correctly parses the result of the `adb shell wm size` command"""
    mock_completed_process = MagicMock()
    mock_completed_process.stdout = "Physical size: 1080x2400\n"

    with patch("subprocess.run", return_value=mock_completed_process):
        width, height = bot.get_screen_resolution()
        assert width == 1080
        assert height == 2400


def test_tap_ratio_calculation():
    """Checks whether the conversion of proportional coordinates to pixels works correctly"""
    bot.SCREEN_W = 1000
    bot.SCREEN_H = 2000

    with patch("bot.tap") as mock_tap:
        # 50% width = 500px, 80% height = 1600px
        bot.tap_ratio(0.5, 0.8)
        mock_tap.assert_called_once_with(500, 1600)


def _create_mock_yolo_result(class_id, confidence, xyxy):
    """Helper to build a mocked Ultralytics prediction result."""
    mock_box = MagicMock()
    mock_box.cls = [class_id]
    mock_box.conf = [confidence]
    mock_tensor = MagicMock()
    mock_tensor.tolist.return_value = xyxy
    mock_box.xyxy = [mock_tensor]

    mock_result = MagicMock()
    mock_result.boxes = [mock_box]
    return [mock_result]


def test_find_object_returns_center_coordinates():
    """Checks whether YOLO bounding box coordinates are converted to center (cx, cy)"""
    mock_model = MagicMock()
    mock_model.names = {0: "battle_btn", 1: "vaporeon_icon"}
    # Box from (100, 200) to (300, 400) -> center should be (200, 300)
    mock_model.predict.return_value = _create_mock_yolo_result(0, 0.88, [100, 200, 300, 400])

    dummy_screen = np.zeros((100, 100, 3), dtype=np.uint8)
    with patch.object(bot, "MODEL", mock_model):
        conf, cx, cy = bot.find_object(dummy_screen, "battle_btn", conf_threshold=0.6)
        assert round(conf, 2) == 0.88
        assert cx == 200
        assert cy == 300


def test_verify_vaporeon_slot2_valid():
    """Checks that Vaporeon positioned in the center column (Slot 2) passes validation"""
    bot.SCREEN_W = 1080
    bot.SCREEN_H = 2400
    dummy_screen = np.zeros((100, 100, 3), dtype=np.uint8)

    # cx = 540 -> rel_x = 0.50 (inside 0.35 - 0.65 range)
    with patch("bot.find_object", return_value=(0.91, 540, 1200)):
        assert bot.verify_vaporeon_slot2(dummy_screen) is True


def test_verify_vaporeon_slot2_wrong_slot():
    """Checks that Vaporeon positioned on the left (Slot 1) fails validation"""
    bot.SCREEN_W = 1080
    bot.SCREEN_H = 2400
    dummy_screen = np.zeros((100, 100, 3), dtype=np.uint8)

    # cx = 200 -> rel_x = 0.185 (outside 0.35 - 0.65 range)
    with patch("bot.find_object", return_value=(0.91, 200, 1200)):
        assert bot.verify_vaporeon_slot2(dummy_screen) is False


def test_find_object_picks_highest_confidence():
    """Checks that find_object selects the highest confidence match for target_class."""
    mock_model = MagicMock()
    mock_model.names = {0: "candela_icon", 1: "battle_btn"}

    # Box 1: wrong class with high conf
    box_other = MagicMock()
    box_other.cls = [1]
    box_other.conf = [0.95]
    box_other.xyxy = [MagicMock(tolist=lambda: [0, 0, 10, 10])]

    # Box 2: target class with 0.21 
    box_low = MagicMock()
    box_low.cls = [0]
    box_low.conf = [0.21]
    box_low.xyxy = [MagicMock(tolist=lambda: [10, 10, 30, 30])]

    # Box 3: target class with 0.45
    box_high = MagicMock()
    box_high.cls = [0]
    box_high.conf = [0.45]
    box_high.xyxy = [MagicMock(tolist=lambda: [100, 200, 300, 400])]

    mock_result = MagicMock()
    mock_result.boxes = [box_other, box_low, box_high]
    mock_model.predict.return_value = [mock_result]

    dummy_screen = np.zeros((100, 100, 3), dtype=np.uint8)
    with patch.object(bot, "MODEL", mock_model):
        conf, cx, cy = bot.find_object(dummy_screen, "candela_icon", conf_threshold=0.18)
        assert round(conf, 2) == 0.45
        assert (cx, cy) == (200, 300)


def test_verify_vaporeon_slot2_not_detected():
    """Checks that validation fails safely if Vaporeon is missing from screen."""
    bot.SCREEN_W = 1080
    bot.SCREEN_H = 2400
    dummy_screen = np.zeros((100, 100, 3), dtype=np.uint8)

    with patch("bot.find_object", return_value=(0.0, 0, 0)):
        assert bot.verify_vaporeon_slot2(dummy_screen) is False


def test_run_single_battle_terminates_adb_shell():
    """Checks that run_single_battle completes flow and properly terminates adb shell."""
    bot.SCREEN_W = 1080
    bot.SCREEN_H = 2400
    dummy_screen = np.zeros((100, 100, 3), dtype=np.uint8)

    mock_popen_instance = MagicMock()
    mock_popen_instance.stdin = MagicMock()

    with (
        patch("bot.screenshot", return_value=dummy_screen),
        patch("bot.wait_and_tap", return_value=True),
        patch("bot.wait_for", return_value=(540, 1800)),
        patch("bot.verify_vaporeon_slot2", return_value=True),
        patch("bot.find_object", return_value=(0.95, 540, 500)),
        patch("bot.tap"),
        patch("bot.tap_ratio"),
        patch("subprocess.Popen", return_value=mock_popen_instance),
        patch("time.sleep"),
    ):
        assert bot.run_single_battle(1) is True
        mock_popen_instance.terminate.assert_called_once()