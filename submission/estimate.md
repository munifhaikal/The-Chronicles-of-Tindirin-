# Cost & Latency Estimate

## Run Details
- **Model:** `gpt-6-luna`
- **Date of Run:** 2026-12-04
- **Games Played:** 20 full games (`20` won, `19` paid model calls per game = `380` total calls, `0` retries)
- **Token Prices Used:** `$0.10` per 1M input tokens · `$0.50` per 1M output tokens

## AI Response Latency
- **Average per move:** `1.82s` (`1.26s` median, `5.11s` 95th percentile, `26.43s` slowest spike)
- **Full 20-move game:** `34.56s` average (`24.39s` median, `73.06s` 95th percentile, `178.44s` slowest)

**Player Experience:** Most turns resolve in ~`1.3s`, which feels snappy alongside the cast chime, hero/boss pixel attack animations, and screen-shake impact feedback. However, the 95th-percentile tail (`5.11s`, plus occasional outlier API stalls up to `26.43s`) creates noticeable pauses; showing the *"Evaluating thy challenge..."* speech bubble and blocking duplicate submits prevents frustration and accidental double-turns during slower responses.

## Cost Estimate
Across the 20-game benchmark (`3,897` average input tokens and `1,156` average output tokens per game):
- **Average cost per game:** **`$0.00097`** (median `$0.00097`, 95th percentile `$0.00103`, most expensive `$0.00104`, total `$0.01935` for 20 games)
- **Estimated cost for 100 games:** `$0.00097 × 100 = $0.097` (**~$0.10**)
- **Estimated cost for 1,000 games:** `$0.00097 × 1,000 = $0.97` (**~$0.97**)

## Optimization Idea
Trim the static host system prompt to compact bullet facts and enforce a tight `max_tokens` ceiling on the structured `Reply` schema (since each move only outputs `{"answer": ..., "closeness": ...}` with no explanation prose). Combined with automatic prefix prompt caching on the repeated per-game secret facts across all 18 turns, this should reduce input token spend by roughly **25–35%** and tighten 95th-percentile response latency closer to the `1.26s` median.
