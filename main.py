#!/usr/bin/env python3
import json
import os
import sys
import bisect
from pathlib import Path


def find_input_file(cli_input=None):
    """Find the input .in file using CLI arg, RADAR_IN, /input, MAKEFUN_INPUT_DIR, or cwd."""
    if cli_input:
        p = Path(cli_input)
        if p.exists():
            return p

    radar_in = os.environ.get('RADAR_IN')
    if radar_in:
        p = Path(radar_in)
        if p.is_file():
            return p
        if p.is_dir():
            matches = list(p.glob('*.in'))
            if matches:
                return matches[0]

    input_dir = Path('/input')
    if input_dir.exists():
        matches = list(input_dir.glob('*.in'))
        if matches:
            return matches[0]

    makefun_input = os.environ.get('MAKEFUN_INPUT_DIR')
    if makefun_input:
        p = Path(makefun_input)
        if p.is_file():
            return p
        if p.is_dir():
            matches = list(p.glob('*.in'))
            if matches:
                return matches[0]

    matches = list(Path('.').glob('*.in'))
    if matches:
        return matches[0]

    return None


def find_output_dir(input_path: Path, cli_output=None):
    """Determine output directory using CLI arg, RADAR_OUT, /output, MAKEFUN_OUTPUT_DIR, or cwd."""
    if cli_output:
        p = Path(cli_output)
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        return p.parent

    radar_out = os.environ.get('RADAR_OUT')
    if radar_out:
        p = Path(radar_out)
        if p.is_dir() or not p.exists():
            return p

    output_dir = Path('/output')
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir
    except Exception:
        pass

    makefun_output = os.environ.get('MAKEFUN_OUTPUT_DIR')
    if makefun_output:
        p = Path(makefun_output)
        if p.is_dir() or not p.exists():
            try:
                p.mkdir(parents=True, exist_ok=True)
                return p
            except Exception:
                pass

    return Path('.')


def median(values):
    """Return median of values, or 0.0 if empty."""
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    if n % 2 == 1:
        return sorted_vals[n // 2]
    return (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2.0


def compute_percentiles(values):
    """Percentile = (# values strictly less) / n for each value."""
    n = len(values)
    if n == 0:
        return []
    sorted_vals = sorted(values)
    return [bisect.bisect_left(sorted_vals, v) / n for v in values]


def write_output(output_path: Path, result: dict):
    """Write JSON result to output_path with compact formatting."""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, separators=(',', ':'))


def main():
    cli_input = sys.argv[1] if len(sys.argv) > 1 else None
    cli_output = sys.argv[2] if len(sys.argv) > 2 else None

    try:
        input_path = find_input_file(cli_input)
        if not input_path:
            raise ValueError("No input file found")

        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        games = data.get('games', [])
        if not games:
            raise ValueError("No games")

        # 1. Pad daily_visits to 14 entries with leading zeros (take last 14 if longer)
        for g in games:
            dv = g.get('daily_visits', [])
            if len(dv) < 14:
                dv = [0] * (14 - len(dv)) + dv
            elif len(dv) > 14:
                dv = dv[-14:]
            g['dv'] = dv

        # 2. Compute r7 for all games, medA = median(r7); if medA < 0.935 -> empty result
        r7_values = []
        for g in games:
            dv = g['dv']
            sum_first7 = sum(dv[:7])
            sum_last7 = sum(dv[7:])
            r7 = (sum_last7 + 1) / (sum_first7 + 1)
            r7_values.append(r7)

        medA = median(r7_values)

        output_dir = find_output_dir(input_path, cli_output)
        if cli_output:
            output_path = Path(cli_output)
        else:
            output_path = output_dir / (input_path.stem + '.out')

        if medA < 0.935:
            write_output(output_path, {"ranked": []})
            return 0

        # 3. Eligible games: visits < 25000
        eligible = [g for g in games if g.get('visits', 0) < 25000]
        if not eligible:
            write_output(output_path, {"ranked": []})
            return 0

        # 4. Compute 10 features per eligible game
        features = {
            'fv': [], 'gmed': [], 'maxr': [], 'age': [], 'sess': [],
            'fav': [], 'r': [], 'visits': [], 'mom': [], 'ups': []
        }

        for g in eligible:
            dv = g['dv']
            visits = g.get('visits', 0)
            favorites = g.get('favorites', 0)
            avg_session_min = g.get('avg_session_min')
            days_since_release = g.get('days_since_release', 0)

            # fv = average of last 3 days
            fv = sum(dv[11:14]) / 3.0

            # ratios for growth: dv[i+1]/dv[i] for i=3..12 where dv[i] > 0
            ratios = []
            for i in range(3, 13):
                if dv[i] > 0:
                    ratios.append(dv[i + 1] / dv[i])

            gmed = median(ratios) if ratios else 1.0
            maxr = max(ratios) if ratios else 1.0
            age = float(days_since_release or 0)
            sess = float(avg_session_min) if avg_session_min is not None else 10.0
            fav = favorites / max(visits, 1)

            # r = same formula as r7 but per game
            sum_first7 = sum(dv[:7])
            sum_last7 = sum(dv[7:])
            r = (sum_last7 + 1) / (sum_first7 + 1)

            visits_f = float(visits)

            # mom = fv / max(avg of days 8-10, 1)
            sum_8_11 = sum(dv[8:11])
            mom = fv / max(sum_8_11 / 3.0, 1.0)

            # ups = fraction of days i=0..12 where dv[i]>0 and dv[i+1] >= 0.9*dv[i]
            ups_num = 0
            ups_den = 0
            for i in range(13):
                if dv[i] > 0:
                    ups_den += 1
                    if dv[i + 1] >= dv[i] * 0.9:
                        ups_num += 1
            ups = ups_num / ups_den if ups_den > 0 else 0.0

            features['fv'].append(fv)
            features['gmed'].append(gmed)
            features['maxr'].append(maxr)
            features['age'].append(age)
            features['sess'].append(sess)
            features['fav'].append(fav)
            features['r'].append(r)
            features['visits'].append(visits_f)
            features['mom'].append(mom)
            features['ups'].append(ups)

        # 5. Percentile of each feature among eligible games
        percentiles = {}
        for fname, vals in features.items():
            percentiles[fname] = compute_percentiles(vals)

        # 6. Band and k from medA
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

        # 7. Weight table per band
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

        # 8. Score = sum(weight * percentile); sort desc by score, tie-break id asc; take top k
        scored = []
        for idx, g in enumerate(eligible):
            score = 0.0
            for fname in band_weights:
                score += band_weights[fname] * percentiles[fname][idx]
            scored.append((score, g['id']))

        scored.sort(key=lambda x: (-x[0], x[1]))
        ranked_ids = [item[1] for item in scored[:k]]

        write_output(output_path, {"ranked": ranked_ids})
        return 0

    except Exception:
        # On ANY error: write empty result and exit 0
        try:
            input_path = find_input_file(cli_input)
            if input_path:
                output_dir = find_output_dir(input_path, cli_output)
                if cli_output:
                    output_path = Path(cli_output)
                else:
                    output_path = output_dir / (input_path.stem + '.out')
            else:
                output_path = Path(cli_output) if cli_output else Path('.') / 'output.out'
            write_output(output_path, {"ranked": []})
        except Exception:
            pass
        return 0


if __name__ == '__main__':
    sys.exit(main())