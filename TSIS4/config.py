import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COLS, ROWS = 28, 18
CELL = 24
FOOD_TIME = 5000
POWER_TIME = 8000
EFFECT_TIME = 5000

PATH = ROOT / "settings.json"
DEFAULT = {"snake_color": [91, 234, 171], "grid": True, "sound": True}


def load():
    try:
        values = json.loads(PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return DEFAULT.copy()
    if not isinstance(values, dict):
        return DEFAULT.copy()
    result = DEFAULT.copy()
    color = values.get("snake_color")
    if isinstance(color, list) and len(color) == 3 and all(
        type(value) is int and 0 <= value <= 255 for value in color
    ):
        result["snake_color"] = color
    for key in ("grid", "sound"):
        if type(values.get(key)) is bool:
            result[key] = values[key]
    return result


def save(values):
    temp = PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(values, indent=2) + "\n", encoding="utf-8")
    temp.replace(PATH)
