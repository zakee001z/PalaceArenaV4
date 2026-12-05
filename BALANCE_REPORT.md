# Current flow2 balance and AI results

Measured on 5 December 2026. Combat rules were frozen before the new seed bank (2399983) was generated.
Dataset: 1960 complete simulated games and 32,253 decision rows.

| Fighter | Match score |
|---|---:|
| RAIKO | 47.32% |
| BRONT | 52.14% |
| VESPER | 49.11% |
| RM | 51.61% |
| JIN | 36.96% |
| SUGA | 50.00% |
| J-HOPE | 53.39% |
| JIMIN | 54.46% |
| V | 42.86% |
| JUNG KOOK | 52.32% |
| JISOO | 40.89% |
| JENNIE | 48.57% |
| ROSÉ | 58.93% |
| LISA | 61.43% |

These scores describe the simulation controller mixture, not all human strategies. Pair-specific advantages remain; this is initial evaluation, not a perfect-balance guarantee.

| Policy | Wins | Draws | Losses | Score |
|---|---:|---:|---:|---:|
| Untrained | 323 | 0 | 69 | 82.40% |
| Small Tree | 171 | 2 | 219 | 43.88% |
| Decision Tree | 169 | 3 | 220 | 43.49% |
| Random Forest | 370 | 0 | 22 | 94.39% |

Each policy plays the same 392 seeded matchups against Rules. Only fitted models are ranked Easy / Medium / Hard.
{'Easy': 'Decision Tree', 'Medium': 'Small Tree', 'Hard': 'Random Forest'}

| Model | Test accuracy | F1 | AUC | Log loss |
|---|---:|---:|---:|---:|
| Baseline | 0.5866 | 0.7394 | 0.5000 | 0.6782 |
| Small Tree | 0.6115 | 0.6708 | 0.6154 | 0.6510 |
| Decision Tree | 0.7601 | 0.8151 | 0.8078 | 0.5059 |
| Random Forest | 0.7728 | 0.8213 | 0.8380 | 0.4779 |