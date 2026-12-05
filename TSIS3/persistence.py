import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

SETTINGS_FILE = BASE_DIR / "settings.json"
LEADERBOARD_FILE = BASE_DIR / "leaderboard.json"

DEFAULT_SETTINGS = {
    "sound": True,
    "car_color": "Blue",
    "difficulty": "Normal"
}


def load_json(filename, default):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def load_settings():
    settings = load_json(SETTINGS_FILE, {})

    if not isinstance(settings, dict):
        settings = {}

    return {**DEFAULT_SETTINGS, **settings}


def save_settings(settings):
    save_json(SETTINGS_FILE, settings)


def load_leaderboard():
    scores = load_json(LEADERBOARD_FILE, [])

    if not isinstance(scores, list):
        return []

    return sorted(
        scores,
        key=lambda item: (item["score"], item["distance"]),
        reverse=True
    )[:10]


def save_score(username, score, distance):
    scores = load_leaderboard()

    scores.append({
        "name": username,
        "score": int(score),
        "distance": int(distance)
    })

    scores.sort(
        key=lambda item: (item["score"], item["distance"]),
        reverse=True
    )

    save_json(LEADERBOARD_FILE, scores[:10])