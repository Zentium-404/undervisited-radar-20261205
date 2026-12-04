#!/usr/bin/env python3
"""Undervisited Radar ranking program.

Reads a snapshot JSON from /input/*.in (or RADAR_IN/MAKEFUN_INPUT_DIR),
ranks eligible games (visits < 25000) by a weighted percentile score,
writes {"ranked": [ids]} to /output/<stem>.out (or RADAR_OUT/MAKEFUN_OUTPUT_DIR).
"""
import json
import os
import sys
import bisect
import statistics
from pathlib import Path


def find_input_file():
    """Locate the single *.in file per spec precedence."""
    input_dirs = []
    if os.environ.get('RADAR_IN'):
        input_dirs.append(Path(os.environ['RADAR_IN']))
    input_dirs.append(Path('/input'))
    if os.environ.get('MAKEFUN_INPUT_DIR'):
        input_dirs.append(Path(os.environ['MAKEFUN_INPUT_DIR']))
    input_dirs.append(Path.cwd())

    for d in input_dirs:
        if d.exists() and d.is_dir():
            files = list(d.glob('*.in'))
            if files:
                return files[0]
    return None


def find_output_dir():
    """Locate/create output directory per spec precedence."""
    output_dirs = []
    if os.environ.get('RADAR_OUT'):
        output_dirs.append(Path(os.environ['RADAR_OUT']))
    output_dirs.append(Path('/output'))
    if os.environ.get('MAKEFUN_OUTPUT_DIR'):
        output_dirs.append(Path(os.environ['MAKEFUN_OUTPUT_DIR']))
    output_dirs.append(Path.cwd())

    for d in output_dirs:
        try:
            d.mkdir(parents=True, exist_ok=True)
            if d.is_dir() and os.access(d, os.W_OK):
                return d
        except Exception:
            continue
    return Path.cwd()


def median(values):
    """Median with empty-list guard."""
    if not values:
        return 0.0
    return statistics.median(values)


def percentile(sorted_values, value):
    """Percentile = (# strictly less) / n, using bisect_left."""
    n = len(sorted_values)
    if n == 0:
        return 0.0
    return bisect.bisect_left(sorted_values, value) / n


def pad_dv(dv):
    """Pad daily_visits to 14 entries with leading zeros; truncate to last 14 if longer."""
    if len(dv) > 14:
        return dv[-14:]
    if len(dv) < 14:
        return [0] * (14 - len(dv)) + dv
    return dv


def compute_features(game):
    """Compute the 10 features for one eligible game."""
    dv = pad_dv(game.get('daily_visits', []))

    visits = game.get('visits', 0)
    favorites = game.get('favorites', 0)
    avg_session_min = game.get('avg_session_min')
    days_since_release = game.get('days_since_release', 0)

    # fv: average of last 3 days (indices 11,12,13)
    fv = sum(dv[11:14]) / 3.0

    # ratios: day-over-day growth for days 3-12 (dv[4]/dv[3] ... dv[13]/dv[12])
    ratios = []
    for i in range(3, 13):
        if dv[i] > 0:
            ratios.append(dv[i + 1] / dv[i])

    gmed = median(ratios) if ratios else 1.0
    maxr = max(ratios) if ratios else 1.0

    age = float(days_since_release or 0)
    sess = float(avg_session_min) if avg_session_min is not None else 10.0
    fav = favorites / max(visits, 1)

    # r: 7-day growth ratio (days 7-13 vs 0-6), with +1 smoothing
    r = (sum(dv[7:]) + 1) / (sum(dv[:7]) + 1)
    visits_f = float(visits)

    # mom: momentum = fv / avg(days 8,9,10), floored at 1.0
    mom_denom = sum(dv[8:11]) / 3.0
    mom = fv / max(mom_denom, 1.0)

    # ups: fraction of positive days where next day >= 90% of current
    ups_num = 0
    ups_den = 0
    for i in range(13):
        if dv[i] > 0:
            ups_den += 1
            if dv[i + 1] >= dv[i] * 0.9:
                ups_num += 1
    ups = ups_num / ups_den if ups_den > 0 else 0.0

    return {
        'fv': fv,
        'gmed': gmed,
        'maxr': maxr,
        'age': age,
        'sess': sess,
        'fav': fav,
        'r': r,
        'visits': visits_f,
        'mom': mom,
        'ups': ups,
    }


def main():
    try:
        in_path = find_input_file()
        if not in_path:
            write_output({'ranked': []}, None)
            return 0

        with open(in_path, 'r') as f:
            data = json.load(f)

        games = data.get('games', [])
        if not games:
            write_output({'ranked': []}, in_path)
            return 0

        # medA = median of r7 over ALL games
        all_r7 = []
        for game in games:
            dv = pad_dv(game.get('daily_visits', []))
            r7 = (sum(dv[7:]) + 1) / (sum(dv[:7]) + 1)
            all_r7.append(r7)

        medA = median(all_r7)

        if medA < 0.935:
            write_output({'ranked': []}, in_path)
            return 0

        # Eligible games: visits < 25000
        eligible = [g for g in games if g.get('visits', 0) < 25000]
        if not eligible:
            write_output({'ranked': []}, in_path)
            return 0

        # Compute features for each eligible game
        features_list = [compute_features(g) for g in eligible]

        feature_names = ['fv', 'gmed', 'maxr', 'age', 'sess', 'fav', 'r', 'visits', 'mom', 'ups']
        percentiles = {}
        for fname in feature_names:
            values = [f[fname] for f in features_list]
            sorted_values = sorted(values)
            percentiles[fname] = [percentile(sorted_values, f[fname]) for f in features_list]

        # Band and k from medA
        if medA < 1.03:
            band = 'lo'
            k = 2
        elif medA <= 1.1032:
            band = 'mid'
            k = 4
        elif medA <= 1.15:
            band = 'hi'
            k = 5
        else:
            band = 'hi'
            k = 10

        # Weight table per band
        weights = {
            'lo': {
                'fv': 1.2922, 'gmed': 2.4796, 'maxr': 1.1855, 'age': -1.1423,
                'sess': 0.6185, 'fav': -0.0878, 'r': 0.7301, 'visits': 1.6541,
                'mom': 0.0301, 'ups': 0.7797
            },
            'mid': {
                'fv': 1.4067, 'gmed': 1.2082, 'maxr': 0.0533, 'age': -0.5146,
                'sess': 1.6568, 'fav': 0.6219, 'r': -1.041, 'visits': 1.1754,
                'mom': 0.0645, 'ups': 2.2575
            },
            'hi': {
                'fv': 1.0577, 'gmed': 3.2883, 'maxr': 0.3961, 'age': -0.9701,
                'sess': -0.0558, 'fav': 0.9766, 'r': -1.422, 'visits': 1.2399,
                'mom': 0.0401, 'ups': 0.5535
            }
        }

        band_weights = weights[band]

        # Score each game: sum(weight * percentile)
        scored = []
        for i, game in enumerate(eligible):
            score = sum(band_weights[fname] * percentiles[fname][i] for fname in feature_names)
            scored.append((score, game['id']))

        # Sort desc by score, tie-break id asc
        scored.sort(key=lambda x: (-x[0], x[1]))

        top_ids = [item[1] for item in scored[:k]]
        write_output({'ranked': top_ids}, in_path)
        return 0

    except Exception:
        write_output({'ranked': []}, None)
        return 0


def write_output(result, in_path):
    """Write JSON result to output file (compact, deterministic)."""
    out_dir = find_output_dir()
    if in_path:
        out_name = in_path.stem + '.out'
    else:
        out_name = 'output.out'
    out_path = out_dir / out_name
    try:
        with open(out_path, 'w') as f:
            json.dump(result, f, separators=(',', ':'))
    except Exception:
        pass


if __name__ == '__main__':
    sys.exit(main())