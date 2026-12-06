# Current Oathbound3 balance and AI results

Measured on 5 December 2026. Combat rules were frozen before the new seed bank (2399983) was generated.
Dataset: 1960 complete simulated games and 35,940 decision rows.

| Fighter | Match score |
|---|---:|
| AUREN | 54.46% |
| TAREK | 70.71% |
| NYRA | 46.43% |
| SEIRAN | 46.61% |
| JORIN | 21.43% |
| NOCT | 66.07% |
| RIVEN | 41.79% |
| KAEL | 48.75% |
| ZEPHYR | 51.07% |
| DAIGO | 62.68% |
| MIRA | 38.57% |
| AKARI | 60.00% |
| ELARA | 41.07% |
| SEREN | 50.36% |

These scores describe the simulation controller mixture, not all human strategies. Pair-specific advantages remain; this is initial evaluation, not a perfect-balance guarantee.

| Policy | Wins | Draws | Losses | Score |
|---|---:|---:|---:|---:|
| Untrained | 201 | 2 | 189 | 51.53% |
| Small Tree | 85 | 1 | 306 | 21.81% |
| Decision Tree | 342 | 1 | 49 | 87.37% |
| Random Forest | 338 | 1 | 53 | 86.35% |

Each policy plays the same 392 seeded matchups against Rules. Only fitted models are ranked Easy / Medium / Hard.
{'Easy': 'Small Tree', 'Medium': 'Random Forest', 'Hard': 'Decision Tree'}

| Model | Test accuracy | F1 | AUC | Log loss |
|---|---:|---:|---:|---:|
| Baseline | 0.5967 | 0.7475 | 0.5000 | 0.6746 |
| Small Tree | 0.6290 | 0.6891 | 0.6322 | 0.6388 |
| Decision Tree | 0.7393 | 0.8159 | 0.7659 | 0.5309 |
| Random Forest | 0.7893 | 0.8397 | 0.8581 | 0.4468 |