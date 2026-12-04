# Task: build main.py for the "Undervisited Radar" make.fun bounty

You are building a ranking program entry. Work in the current directory (a fresh git repo).

## Deliverables
Write these files in the repo root:
- `main.py` — the program (spec below, follow it EXACTLY, all constants verbatim)
- `README.md` — short description of the entry
- `LICENSE` — MIT license text, copyright line: `Copyright (c) 2026 zentium`
- `.gitignore` containing `__pycache__/`

## Program spec for main.py (Python 3, standard library only)

The program reads ONE snapshot file and writes ONE answer file.
- The snapshot is the single file matching `*.in` in the directory `/input` (there is exactly one). If `/input` does not exist or holds no `*.in` file, also look for the environment variable `MAKEFUN_INPUT_DIR` and use that directory, and finally fall back to the current directory. The environment variables `RADAR_IN` / `RADAR_OUT`, when set, override the input directory / output directory (used only for local testing; when unset behave exactly as above).
- Write the answer as JSON to `/output/<same-base-name-with-.out>.out`, creating `/output` if needed. If `/output` does not exist and cannot be created, also try the directory named by environment variable `MAKEFUN_OUTPUT_DIR`, then the current directory. Always write (not print). Exit 0.

### Snapshot format
One JSON object: `{"snapshot_date": "YYYY-MM-DD", "games": [...]}`. Each game has: `id` (string), `name`, `creator`, `visits` (int), `favorites` (int), `avg_session_min` (number), `days_since_release` (int), `daily_visits` (list of ints, oldest first, normally 14 entries, but some old examples have only 7).

### Algorithm (implement EXACTLY; all constants are final)

1. `dv` = daily_visits padded with leading zeros to 14 entries (if longer than 14, take the LAST 14).
2. For every game compute `r7 = (sum(dv[7:]) + 1) / (sum(dv[:7]) + 1)`; `medA` = median of `r7` over ALL games. If `medA < 0.935` → write `{"ranked": []}` and exit 0.
3. Eligible games: `visits < 25000`. If none eligible → `{"ranked": []}`.
4. For each eligible game compute these 10 features:
   - `fv` = sum(dv[11:14]) / 3
   - `ratios` = [dv[i+1]/dv[i] for i in range(3, 13) if dv[i] > 0]
   - `gmed` = median(ratios) if ratios else 1.0
   - `maxr` = max(ratios) if ratios else 1.0
   - `age` = float(days_since_release or 0)
   - `sess` = float(avg_session_min) or 10.0 (treat missing/None as 10.0)
   - `fav` = favorites / max(visits, 1)
   - `r` = (sum(dv[7:]) + 1) / (sum(dv[:7]) + 1)
   - `visits` = float(visits)
   - `mom` = fv / max(sum(dv[8:11]) / 3, 1.0)
   - `ups` = (number of i in range(13) with dv[i] > 0 and dv[i+1] >= dv[i]*0.9) / (number of i in range(13) with dv[i] > 0), 0.0 when the denominator is 0
5. For each feature, compute the PERCENTILE of the game's value among the eligible games of this snapshot: `pct = (number of eligible games whose value is strictly less than this game's value) / n_eligible` (equivalent to `bisect.bisect_left(sorted_values, value) / n`).
6. Band and k, from `medA`:
   - medA < 1.03 → band `lo`, k = 2
   - 1.03 <= medA <= 1.1032 → band `mid`, k = 4
   - 1.1032 < medA <= 1.15 → band `hi`, k = 5
   - medA > 1.15 → band `hi`, k = 10
7. Weight table (feature → weight, per band):
   - lo:  fv 1.2922, gmed 2.4796, maxr 1.1855, age -1.1423, sess 0.6185, fav -0.0878, r 0.7301, visits 1.6541, mom 0.0301, ups 0.7797
   - mid: fv 1.4067, gmed 1.2082, maxr 0.0533, age -0.5146, sess 1.6568, fav 0.6219, r -1.041, visits 1.1754, mom 0.0645, ups 2.2575
   - hi:  fv 1.0577, gmed 3.2883, maxr 0.3961, age -0.9701, sess -0.0558, fav 0.9766, r -1.422, visits 1.2399, mom 0.0401, ups 0.5535
8. Score each eligible game: `score = sum(weight[feature] * pct[feature])` over the 10 features, using the band's weights. Sort descending by score, tie-break by game `id` ascending (plain string compare). Take the first `k` ids and write `{"ranked": [ids...]}`.

### Robustness and constraints
- Python 3 standard library only. Deterministic (no randomness, no dict-order dependence).
- On ANY parse problem or unexpected error (missing fields, malformed JSON, empty games list, no input file) write `{"ranked": []}` and exit 0 rather than crashing.
- Runs on ~340 games well under the 2-second cap (aim for well under 1 second; the percentile computation is O(n log n) per feature).
- Writing the same input twice must produce byte-identical output files.

## Verification you MUST run
1. Run the program over all 13 examples with the official checker:
   - checker: `/root/uradar/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit/examples/reference/checker/pack/main.ts`
   - inputs: `.../examples/input/*.in`, references: `.../examples/reference/*.out`
   - `node <checker> <input> <reference> <output>` prints `score X, bar Y: pass|fail`.
2. Report every case's score. Required results (must match; a miss means your implementation deviates — fix it, do NOT change the algorithm constants):
   ex1 1.0, p01 ≥0.6131, p02 1.0, p03 0.7654, p04 ≥0.6992, p05 ≥0.5585, p06 ≥0.4123, p07 0.7065, p08 0.8572, p09 0.8572, p10 1.0, p11 1.0, p12 1.0. All 13 must print `pass`.
3. Verify determinism (run twice, byte-identical) and timing on a 340-game snapshot.
