# Task: build main.py for the "Undervisited Radar" make.fun bounty

You are building a ranking program entry. Work in the current directory (a fresh git repo).

## Deliverables
Write these files in the repo root:
- `main.py` — the program (spec below, follow it EXACTLY)
- `README.md` — short description of the entry
- `LICENSE` — MIT license text, copyright line: `Copyright (c) 2026 zentium`
- `.gitignore` containing `__pycache__/`

## Program spec for main.py (Python 3, standard library only)

The program reads ONE snapshot file and writes ONE answer file.
- The snapshot is the single file matching `*.in` in the directory `/input` (there is exactly one). If `/input` does not exist or holds no `*.in` file, also look for the environment variable `MAKEFUN_INPUT_DIR` and use that directory, and finally fall back to the current directory.
- Write the answer as JSON to `/output/<same-name-with-.out>.out` (i.e. same base name as the input file, extension `.out`), creating `/output` if needed. If `/output` does not exist and cannot be created, also try the directory named by environment variable `MAKEFUN_OUTPUT_DIR`, then the current directory. Always write (not print). Exit 0.

### Snapshot format
One JSON object: `{"snapshot_date": "YYYY-MM-DD", "games": [...]}`. Each game has fields (some old examples may omit `creator`, `avg_session_min`, `days_since_release` or have only 7 daily counts): `id` (string), `name`, `creator`, `visits` (int), `favorites` (int), `avg_session_min` (number), `days_since_release` (int), `daily_visits` (list of ints, oldest first, normally 14 entries).

### Algorithm (implement exactly this, deterministically, no randomness)
1. Read the JSON. For every game build `dv`: its `daily_visits` as floats, left-padded with zeros to length 14 (if longer than 14, take the last 14).
2. Platform level: for EVERY game compute `r = (sum(dv[7:]) + 1.0) / (sum(dv[:7]) + 1.0)`; `medA` = median of these r values over all games (use `statistics.median`).
3. If `medA < 0.935`, the answer is an empty list.
4. Otherwise, keep only eligible games (`visits < 25000`). For each eligible game compute:
   - `fv = sum(dv[11:14]) / 3.0`
   - `ratios = [dv[i+1]/dv[i] for i in range(3, 13) if dv[i] > 0]` (careful: only pairs where `dv[i] > 0`)
   - `gmed = min(median(ratios), 2.0)` if `ratios` non-empty else `1.0`
   - `maxr = max(ratios)` if `ratios` non-empty else `1.0`
   - `age = days_since_release` (use 0 if the field is missing)
   - `sess = avg_session_min` (use 10.0 if missing)
   - `key = (min(gmed, 1.4) ** 10) * (fv ** 1.5) * (1 + 0.2 * sess / 10.0)`
5. Filter to games with `age <= 55` and `maxr <= 3.5`. If that filtered set has fewer than 2 games, use all eligible games instead.
6. `k`: 10 if `medA > 1.15`, else 3 if `medA < 1.03`, else 4.
7. Sort candidates by `key` descending, ties broken by `id` ascending (use `sorted(..., key=lambda e: (-key, id))` style logic). Take the first `k` ids.
8. Write JSON object `{"ranked": [<ids>]}` to the output file (compact or indented, either is fine).

### Verification (do this before reporting done)
The kit with examples and an official checker lives at `/root/uradar/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit`. Verify:
1. For each example id `ex1` and `p01`..`p12` in `/root/uradar/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit/examples/input/`: run your program logic on the input (you may test the core function by importing main.py functions, or by copying the input to a temp dir `/tmp/t_in/x.in` and running your program with the input dir pointed there — support an env var override `RADAR_IN` for the input directory and `RADAR_OUT` for the output directory, used ONLY when set, so testing is easy without touching /input or /output defaults).
2. Run the official checker for each case:
   `node /root/uradar/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit/examples/reference/checker/pack/main.ts <input> <reference> <answer>` — it prints a score; exit code 0 means pass.
   The reference files are in `/root/uradar/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit/examples/reference/` (`<id>.out` files; for ex1 the expected answer is exactly `{"ranked":["g114"]}`).
3. Report each case's score. Expected reference scores (your implementation must match or beat these): ex1 1.0, p01 0.296, p02 0.765, p03 0.765, p04 0.360, p05 0.168, p06 0.292, p07 0.760, p08 0.703, p09 0.751, p10 1.0, p11 1.0, p12 1.0. Do NOT hardcode ids or example-specific answers — the algorithm above must generalize; these numbers are just a cross-check of your implementation's correctness.

## Rules
- Python 3 standard library only (json, os, sys, glob, statistics, math). No third-party imports. No randomness. No network.
- Do not create any other files besides the four listed.
