# Undervisited Radar Ranker

This is a ranking program entry for the "Undervisited Radar" make.fun bounty.

The program reads a snapshot JSON file containing game data and computes a ranked list of up to 10 game IDs that are predicted to become breakout hits, using a weighted percentile scoring algorithm with dynamic band selection based on the global r7 median.

## Algorithm Overview

1. Pad/truncate daily_visits to 14 entries
2. Compute global r7 median (medA); if medA < 0.935, return empty list
3. Filter eligible games (visits < 25,000)
4. Compute 10 features per eligible game
5. Convert each feature to percentile rank among eligible games
6. Select band (lo/mid/hi) and k based on medA
7. Score games using band-specific weights on percentiles
8. Sort by score descending, tie-break by ID ascending
9. Output top k IDs

## Usage

```bash
python3 main.py
```

The program automatically finds the input `*.in` file in `/input`, or via `MAKEFUN_INPUT_DIR`, or current directory, and writes output to `/output` (or `MAKEFUN_OUTPUT_DIR`, or current directory).