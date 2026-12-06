# PogoBot - Pokémon GO Auto Battle Bot
An automated Python-based bot that battles Candela in the Great League in Pokémon GO via ADB (Android Debug Bridge) using a custom-trained YOLO11 Nano  object detection model:

## Features

* **Fully Automated Battles:** Seamlessly navigates through battle selection menus, initiates the battle and performs attacks.
* **YOLO11 Object Detection:** Recognizes 8 in-game UI elements across varying screen resolutions.
* **Party Validation & Smart Switching:** Verifies that Vaporeon is placed in the 2nd party slot before starting the battle, then swaps to it immediately at battle start.
* **Flexible Execution:** Supports running for a specific number of fights, a defined duration in minutes, or indefinitely.
* **Cross-Platform:** Works on Windows, macOS and Linux.

## Prerequisites

Before running the bot, ensure you have the following installed and configured:
1. **Python 3.8+**
2. **Android Device:**
* Enable **Developer Options** and **USB Debugging** on your Android phone.
* Connect your device via USB (or set up ADB over Wi-Fi).
3. **ADB (Android Debug Bridge):**
* Must be installed and accessible via system PATH.
*Note for Windows users:* You can run `adb` directly via **Git Bash** or the integrated VS Code terminal without manually configuring Windows PATH variables, as long as ADB is detected by your shell environment.
* Verify your connection by running `adb devices` in your terminal.
   
## Installation

1. **Clone the repository:**
```bash
git clone https://github.com/snakecreator/PogoBot.git
cd PogoBot
```

Create and activate a virtual environment (venv):

*Linux/macOS:*
```bash
python3 -m venv venv
source venv/bin/activate
```

*Windows:*
```PowerShell
python -m venv venv
.\venv\Scripts\activate.ps1
```

Install required packages:
```bash
pip install -r requirements.txt
```

## Usage:

1. Open Pokémon GO on your phone and navigate to the Battle tab (where Candela's icon is visible under Training).
2. Connect your phone to the computer with USB and enable USB debbuging. 
3. Run the script using one of the following modes:

*Run indefinitely:*
```bash
python bot.py
```

*Run for a specific number of battles (e.g., 50 fights):*
```bash
python bot.py --fights 50
```

*Run for a specific duration (e.g., 120 minutes):*
```bash
python bot.py --minutes 120
```

## Configuration

Project parameters are managed via config.json. You can tweak the following values:

```JSON
{
  "timeout_seconds": 30, 
  "click_interval_seconds": 0.04,
  "battle_duration_seconds": 55,
  "yolo_confidence": 0.18,
  "ratio_attack": [0.501, 0.805],
  "ratio_switch_slot2": [0.898, 0.607]
}
```

## Project structure
```text
PogoBot/
├── .github/
│   └── workflows/
│       └── ci.yml           # GitHub Actions CI pipeline
├── models/
│   └── pogo_yolo.pt         # Custom-trained YOLO11n model weights (8 classes)
├── tests/
│   ├── test_config.py       # Configuration and model file validation
│   └── test_logic.py        # Unit tests 
├── bot.py                   # Main program
├── config.json              # Customizable thresholds, timeouts, and relative screen ratios
├── LICENSE                  # Project license
├── requirements.txt         # Core Python dependencies
├── requirements-dev.txt     # Development & testing dependencies
└── .gitignore               # Files excluded from version control
```
## Troubleshooting & Custom Templates

If the bot struggles to recognize UI elements or fails to switch Pokémon on your device:
1. **UI Elements Not Detected:** On tall phone aspect ratios (e.g. 20:9), small icons like candela_icon may score around 0.20–0.30 confidence. Lower "yolo_confidence" in config.json (e.g. to 0.15–0.18).
2. **Bot Triggers Charged Attack or Misses Shields:** Adjust the Y value of "ratio_attack" in config.json (typically between 0.70 and 0.76) so taps land just above the Charged Attack circles where the Shield button appears.
3. **Wrong Pokémon Selected:** Ensure Vaporeon is placed in the center (2nd) slot of your Great League team (the rest of the team doesn't matter).

## Disclaimer

This project is intended strictly for educational and personal research purposes. Automated actions may violate Pokémon GO's Terms of Service. Use at your own risk.

## Testing and Code Quality

The project includes automated unit tests (`pytest`), a code quality linter (`ruff`), and a dependency security scanner (`pip-audit`).

### 1. Installing Development Dependencies

To run tests locally, install the additional test packages:

```bash
python -m pip install -r requirements-dev.txt
```

### 2. Running Unit Tests

All tests are located in the `tests/` directory and utilize mocking (`unittest.mock`), meaning they do not require a phone to be connected:

```bash
python -m pytest
```

### 3. Checking Code Quality and Security

Formatting and linting:

```bash
ruff check .
```

Scanning for vulnerabilities in libraries:

```bash
pip-audit
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.