# Undervisited Radar Ranker

Ranking program for the "Undervisited Radar" make.fun bounty. Reads a snapshot of Roblox games and ranks eligible games (visits < 25,000) by a weighted score computed from 10 features derived from daily visit patterns.

## Algorithm

1. Pad/truncate `daily_visits` to 14 entries
2. Compute median `r7` ratio across all games; exit early if `medA < 0.935`
3. Filter eligible games (`visits < 25000`)
4. Compute 10 features per eligible game
5. Convert each feature to percentile rank among eligible games
6. Select weight band and `k` based on `medA`
7. Score games: `sum(weight[feature] * pct[feature])`
8. Sort by score descending, tie-break by `id` ascending
9. Output top `k` game IDs

## Usage

```bash
python3 main.py
```

Input: Single `*.in` file in `/input` (or `MAKEFUN_INPUT_DIR`, or cwd)
Output: JSON `{"ranked": [ids...]}` to `/output/<basename>.out` (or `MAKEFUN_OUTPUT_DIR`, or cwd)

## Requirements

- Python 3.8+
- Standard library only