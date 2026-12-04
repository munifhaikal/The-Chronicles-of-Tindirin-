# Twenty Questions: cost and speed report

Model: gpt-6-luna. Games played: 20 (20 won). Each game is a fixed script: 18 questions, 1 hint and a final correct guess (20 moves).

## Latency (seconds)

| What | Average | Median | 95th percentile | Slowest |
|---|---|---|---|---|
| Game (20 moves) | 34.56 | 24.39 | 73.06 | 178.44 |
| Model move | 1.82 | 1.26 | 5.11 | 26.43 |
| Model call | 1.81 | 1.25 | 5.10 | 26.42 |

## Tokens and calls (average per game)

- Model calls: 19.0
- Input tokens: 3897
- Output tokens: 1156
- Retries after an unreadable reply (all games): 0

## Cost (USD)

Prices used: $0.1 per million input tokens, $0.5 per million output tokens.

| What | Average | Median | 95th percentile | Most expensive |
|---|---|---|---|---|
| One game | $0.00097 | $0.00097 | $0.00103 | $0.00104 |

Total for 20 games: $0.01935
