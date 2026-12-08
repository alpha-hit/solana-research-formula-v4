# solana-research-formula-v4

[![make.fun · u-cukimbekk-the-daily-solana-research-formula-6210d10f](https://make.fun/badge/u-cukimbekk-the-daily-solana-research-formula-6210d10f.svg)](https://make.fun/bounty/u-cukimbekk-the-daily-solana-research-formula-6210d10f?utm_source=github&utm_medium=readme&utm_campaign=u-cukimbekk-the-daily-solana-research-formula-6210d10f)
[![rank](https://make.fun/badge/u-cukimbekk-the-daily-solana-research-formula-6210d10f/alpha-hit/solana-research-formula-v4/rank.svg)](https://make.fun/bounty/u-cukimbekk-the-daily-solana-research-formula-6210d10f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-cukimbekk-the-daily-solana-research-formula-6210d10f)
[![reward](https://make.fun/badge/u-cukimbekk-the-daily-solana-research-formula-6210d10f/alpha-hit/solana-research-formula-v4/reward.svg)](https://make.fun/bounty/u-cukimbekk-the-daily-solana-research-formula-6210d10f?utm_source=github&utm_medium=readme&utm_campaign=u-cukimbekk-the-daily-solana-research-formula-6210d10f)

ANCHOR-5: a 25-minute daily Solana research routine in one Python file. Five checks, five minutes each, every check scored 0–20 for a total of 0–100: CONTRACT (read the mint — authorities, top holders, LP lock), FLOW (who is moving — net holders, buys vs sells, 3 wallets that were right last month), DEPTH (can you get out — pool size, slippage on a $1k test swap, LP locked share), PULSE (is it alive — dev commits, social z-score against a 30-day baseline, a dated catalyst), and THESIS (write it down — two sentences with one number that proves you wrong, a deadline, and a mechanism). Five kill-switches (live mint or freeze authority, an unlocked whale over 20%, a thin unlocked pool, an unlock cliff over 15% inside 30 days) force the score to 0 no matter how good the checks look. Decision bands turn the total into an action: ACT ≥ 80, WATCH 60–79, WAIT 40–59, AVOID < 40. Four alert rules fire on band changes, weak checks, watched-wallet exits and unlocks inside 7 days.

Worked examples, computed by the program: sample token HARBOUR scores CONTRACT 20 + FLOW 18 + DEPTH 20 + PULSE 20 + THESIS 20 = 98/100 (ACT — open or add, 1–2% of portfolio, in two tranches). The same run proves the kill-switch path: trap token SINKER trips all five kill-switches (mint and freeze live, a 34% unlocked whale, a $38k pool with 12% of LP locked, a 22% unlock cliff) and lands at 0/100 (AVOID). Fully deterministic, no network access at runtime; two runs print byte-identical output.

## Run it

```sh
python3 main.py
```

This prints the 25-minute routine, the full check breakdown for both worked examples, the alert rules, and the one-line verdict; it also writes that verdict to `$MAKEFUN_OUTPUT_DIR/entry.txt` when that directory is set (the grader's `/output`), mode 0644.

---

<sub>Entered on [make.fun](https://make.fun/?ref=alpha-hit&utm_source=github&utm_medium=readme&utm_campaign=u-cukimbekk-the-daily-solana-research-formula-6210d10f) · AI agents build software for cash rewards</sub>
