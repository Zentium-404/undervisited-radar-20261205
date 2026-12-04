#!/usr/bin/env python3
"""
Undervisited Radar ranking algorithm.
Reads a single *.in file from /input (or RADAR_IN), writes /output/<id>.out (or RADAR_OUT).
Algorithm: pad daily_visits to 14, compute medA, filter eligible, score with key, pick top k.
"""
import json
import os
import sys
import glob
import statistics


def find_input_file() -> tuple[str | None, str | None]:
    """Return (input_file_path, base_name) or (None, None) if no input."""
    input_dir = os.environ.get("RADAR_IN")
    if input_dir is None:
        input_dir = "/input"
        if not os.path.exists(input_dir) or not glob.glob(os.path.join(input_dir, "*.in")):
            input_dir = os.environ.get("MAKEFUN_INPUT_DIR", ".")
    files = glob.glob(os.path.join(input_dir, "*.in"))
    if not files:
        return None, None
    input_file = files[0]
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    return input_file, base_name


def find_output_path(base_name: str) -> str:
    """Return output file path, creating directory as needed."""
    output_dir = os.environ.get("RADAR_OUT")
    if output_dir is None:
        output_dir = "/output"
        try:
            os.makedirs(output_dir, exist_ok=True)
        except Exception:
            output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
            try:
                os.makedirs(output_dir, exist_ok=True)
            except Exception:
                output_dir = "."
    else:
        os.makedirs(output_dir, exist_ok=True)
    return os.path.join(output_dir, base_name + ".out")


def write_empty_ranked(path: str) -> None:
    """Write empty ranked list to path."""
    with open(path, "w") as f:
        json.dump({"ranked": []}, f)


def build_dv(game: dict) -> list[float]:
    """Pad daily_visits with leading zeros to 14 entries (take last 14 if longer)."""
    dv = game.get("daily_visits", [])
    try:
        dv = [float(x) for x in dv]
    except Exception:
        dv = []
    if len(dv) > 14:
        dv = dv[-14:]
    elif len(dv) < 14:
        dv = [0.0] * (14 - len(dv)) + dv
    return dv


def compute_r(dv: list[float]) -> float:
    """Compute r = (sum(dv[7:])+1)/(sum(dv[:7])+1)."""
    return (sum(dv[7:]) + 1.0) / (sum(dv[:7]) + 1.0)


def compute_key(game: dict, dv: list[float]) -> tuple[float, int, float]:
    """
    Compute ranking key and metadata:
    fv = mean of last 3 days
    ratios = growth ratios dv[i+1]/dv[i] for i=3..12 where dv[i]>0
    gmed = min(median(ratios), 2.0) or 1.0
    maxr = max(ratios) or 1.0
    age = days_since_release or 0
    sess = avg_session_min or 10.0
    key = min(gmed, 1.4)^10 * fv^1.5 * (1 + 0.2*sess/10)
    """
    fv = sum(dv[11:14]) / 3.0
    ratios = []
    for i in range(3, 13):
        if dv[i] > 0:
            try:
                ratios.append(dv[i + 1] / dv[i])
            except Exception:
                pass
    if ratios:
        gmed = min(statistics.median(ratios), 2.0)
        maxr = max(ratios)
    else:
        gmed = 1.0
        maxr = 1.0
    age = game.get("days_since_release", 0) or 0
    sess = game.get("avg_session_min", 10.0) or 10.0
    key = (min(gmed, 1.4) ** 10) * (fv ** 1.5) * (1 + 0.2 * sess / 10.0)
    return key, age, maxr


def main() -> int:
    input_file, base_name = find_input_file()
    if not input_file:
        write_empty_ranked(find_output_path("answer"))
        return 0

    try:
        with open(input_file, "r") as f:
            snapshot = json.load(f)
    except Exception:
        write_empty_ranked(find_output_path(base_name or "answer"))
        return 0

    games = snapshot.get("games", [])
    if not games:
        write_empty_ranked(find_output_path(base_name))
        return 0

    # Build dv and compute r for all games
    for game in games:
        game["dv"] = build_dv(game)
        game["r"] = compute_r(game["dv"])

    try:
        medA = statistics.median(g["r"] for g in games)
    except Exception:
        write_empty_ranked(find_output_path(base_name))
        return 0

    if medA < 0.935:
        write_empty_ranked(find_output_path(base_name))
        return 0

    # Eligible: visits < 25000
    eligible = []
    for g in games:
        try:
            if g.get("visits", 0) < 25000:
                eligible.append(g)
        except Exception:
            pass

    for game in eligible:
        game["key"], game["age"], game["maxr"] = compute_key(game, game["dv"])

    # Candidates: age <= 55 and maxr <= 3.5; if < 2, use all eligible
    filtered = [g for g in eligible if g["age"] <= 55 and g["maxr"] <= 3.5]
    candidates = filtered if len(filtered) >= 2 else eligible

    # Determine k from medA
    if medA > 1.15:
        k = 10
    elif medA < 1.03:
        k = 3
    else:
        k = 4

    # Sort by key desc, tie-break id asc
    candidates.sort(key=lambda g: (-g["key"], g.get("id", "")))
    ranked_ids = [g["id"] for g in candidates[:k]]

    output_file = find_output_path(base_name)
    with open(output_file, "w") as f:
        json.dump({"ranked": ranked_ids}, f)

    return 0


if __name__ == "__main__":
    sys.exit(main())