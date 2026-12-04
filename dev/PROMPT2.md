# Task: review and refine main.py for the "Undervisited Radar" entry

The repo already contains a working `main.py` implementing a ranking algorithm. Your job:
1. Read `main.py` and re-verify it implements this exact algorithm (fix any deviation; do NOT change any constant):
   - pad `daily_visits` with leading zeros to 14 entries (take last 14 if longer);
   - `medA` = median over ALL games of `(sum(dv[7:])+1)/(sum(dv[:7])+1)`; if `medA < 0.935` → `{"ranked": []}`;
   - eligible = `visits < 25000`; 10 features per eligible game (fv, gmed, maxr, age, sess, fav, r, visits, mom, ups) exactly as in `dev/PROMPT.md`;
   - percentile of each feature among eligible games = (# eligible with value strictly less)/n;
   - band/k: medA<1.03 → lo/k=2; medA<=1.1032 → mid/k=4; medA<=1.15 → hi/k=5; else hi/k=10;
   - score = sum(band weight * percentile) with the weight table in `dev/PROMPT.md`; sort desc, tie-break id asc; first k; write `{"ranked": [...]}`.
   The program must read the single `*.in` file from `/input` and write `/output/<id>.out` (with `RADAR_IN` / `RADAR_OUT` env overrides used only when set). Python 3 stdlib only, deterministic.
2. Make sure the code is clean, commented briefly, and robust: guard against missing fields, empty `games`, malformed input (on any parse problem write `{"ranked": []}` and exit 0 rather than crashing).
3. Run the full verification again over all 13 examples using the checker at
   `/root/uradar/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit/examples/reference/checker/pack/main.ts`
   with inputs from `.../examples/input/` and references from `.../examples/reference/`, and report each score.
   Required: every case prints `pass`. Expected scores: ex1 1.0, p01 0.6131, p02 1.0, p03 0.7654, p04 0.6992, p05 0.5585, p06 0.4123, p07 0.7065, p08 0.8572, p09 0.8572, p10 1.0, p11 1.0, p12 1.0 (±0.01 rounding is fine as long as every case passes; if any case's score differs by more than 0.01 from the expected value, your implementation deviates — fix it, do NOT change the algorithm's constants).
4. Also verify the program runs twice on the same input producing byte-identical output files (determinism), and that it handles a snapshot with 340 games in well under 2 seconds (time it).
Do not change the algorithm's numbers or thresholds — they are tuned. Only fix deviations, robustness and clarity.
