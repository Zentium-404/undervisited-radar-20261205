# Task: review and refine main.py for the "Undervisited Radar" entry

The repo already contains a working `main.py` implementing a ranking algorithm. Your job:
1. Read `main.py` and re-verify it implements this exact algorithm (fix any deviation):
   - pad `daily_visits` with leading zeros to 14 entries (take last 14 if longer);
   - `medA` = median over ALL games of `(sum(dv[7:])+1)/(sum(dv[:7])+1)`;
   - if `medA < 0.935` → empty ranked list;
   - eligible = `visits < 25000`; per game: `fv = sum(dv[11:14])/3`, `ratios = [dv[i+1]/dv[i] for i in range(3,13) if dv[i] > 0]`, `gmed = min(median(ratios),2.0)` if ratios else 1.0, `maxr = max(ratios)` if ratios else 1.0, `age = days_since_release or 0`, `sess = avg_session_min or 10.0`, `key = min(gmed,1.4)**10 * fv**1.5 * (1 + 0.2*sess/10)`;
   - candidates = eligible with `age <= 55 and maxr <= 3.5`; if fewer than 2, all eligible;
   - `k = 10 if medA > 1.15 else (3 if medA < 1.03 else 4)`;
   - sort by `key` desc, tie-break `id` asc; take first `k`; write `{"ranked": [...]}`.
   The program must read the single `*.in` file from `/input` and write `/output/<id>.out` (with `RADAR_IN` / `RADAR_OUT` env overrides used only when set). Python 3 stdlib only, deterministic.
2. Make sure the code is clean, commented briefly, and robust: guard against missing fields, empty `games`, malformed lines (on any parse problem write `{"ranked": []}` and exit 0 rather than crashing).
3. Run the full verification again over all 13 examples using the checker at
   `/root/uradar/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit/examples/reference/checker/pack/main.ts`
   with inputs from `.../examples/input/` and references from `.../examples/reference/`, and report each score.
   Expected: ex1 1.0, p01 0.296, p02 0.765, p03 0.765, p04 0.360, p05 0.168, p06 0.292, p07 0.760, p08 0.703, p09 0.751, p10 1.0, p11 1.0, p12 1.0 (small diffs of ±0.01 are fine as long as none drop below the reference values by more than 0.05).
4. Also verify the program runs twice on the same input producing byte-identical output files (determinism), and that it handles a snapshot with 340 games in well under 2 seconds (time it).
Do not change the algorithm's numbers or thresholds — they are tuned. Only fix deviations, robustness and clarity.
