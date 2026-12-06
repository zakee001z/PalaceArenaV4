# How the ML works

The ML part is supervised binary classification using a small Decision Tree, a deeper Decision Tree and a Random Forest. It reads game-state numbers, not the sprite images. There are no neural networks, reinforcement learning or automatic training during play.

## One example

Before an action, record health, energy, distance, current opponent posture and attack, plus the candidate action's range, timing, cost and damage multiplier. These become a row of **X**. Role names and action names are one-hot encoded; Sword is not treated as greater than Poison. There are 59 input columns. Tree models do not require MinMaxScaler.

Over the following 0.8 seconds, observe what happened. **y = 1** means the action was followed by more damage dealt than received, safe defense against an observed nearby attack, or at least 80 pixels of safe progress toward the rival. Otherwise **y = 0**. A round ending sooner supplies a shorter window; its exact duration is in the CSV.

The future damage and outcome measurements are labels, and are excluded from X. The final match winner is retained as a separate analysis column; it is not the training target. A draw can still contain useful successful and unsuccessful exchanges.

This label is an observable proxy for useful play. Later actions can overlap its short window, so it does not prove that the recorded action caused the result. It also does not directly optimize full-match victory. That limitation is visible in the separate fighting trials.

## Models

| Model | Configuration |
|---|---|
| Baseline | Always uses the training class proportions; comparison only |
| Small Tree | Maximum depth 2, minimum 60 rows per leaf |
| Decision Tree | Maximum depth 6, minimum 30 rows per leaf |
| Random Forest | 40 trees, maximum depth 8, minimum 20 rows per leaf |

`build_model()` constructs a model, and `model.fit(X_train, y_train)` learns its splits. `predict_proba()` estimates success probability. The runtime's `fast_probability()` reads the exact same fitted trees for speed; a test verifies equivalence with scikit-learn predictions. You can study the normal fit/predict workflow without studying that optimization first.

For each decision, the game lists legal actions and applies shared movement/reach checks. If there is no reachable melee action, it can approach or use an available projectile. Among feasible options, the classifier supplies probabilities and the game chooses the highest. Equal scores use the stable action order. All ML difficulties share a 0.24-second decision interval, the same health, damage, controls and physics.

Movement/reach filtering and keyboard combo recognition are programmed. The fitted classifier supplies learned action scores. The model does not invent animation frames or discover the full fighting engine from pixels.

## Dataset and evaluation

The shipped dataset contains **1960 complete simulated matches** and **35,940 labelled decision rows**. All 196 ordered pairings, including mirror matches, have ten games: six training, two validation and two test. That is 1,176 / 392 / 392 matches (60 / 20 / 20). An 80 / 20 split would omit a separate validation group.

Train / validation / test assignments are stably shuffled within every pairing, independently of the policy kind. All five controller pair types appear in each split. Both actors' related decisions stay with their original match. A test checks that no battle ID appears in two splits. The simulation mixes Explorer, Rules and Random policies; CSV rows and match logs explicitly identify their synthetic source. Your own records are kept separately.

Learning curves fit fresh models on nested subsets of 8, 16, 32, 64, 128, 256, 512, 768, 1,024 and all training matches, capped by the available match count. Validation matches remain fixed. The best prediction model is selected using validation log loss. The frozen models are evaluated on held-out test matches; test data is not used for model selection or learning-curve tuning.

Separate policy trials run **392 new seeded games per model against Rules**, covering each fighter against every rival on both sides. Easy / Medium / Hard are ordered by wins plus half draws in these trials. This is a provisional benchmark ranking; small score gaps and different opponents may change it. Prediction accuracy and fighting win rate measure different things.

Every pairing has initial coverage, but ten games do not establish mastery of every situation, input chain or matchup. More diverse human matches are the next useful source of evidence. No perfect balance or optimal-play claim is made.

## Reading the numbers

Accuracy is the fraction of correctly classified exchange outcomes. Precision asks how often a predicted success really succeeded. Recall asks how many observed successes were detected. F1 combines precision and recall. AUC measures ordering across thresholds; log loss measures probability quality, with lower values better. These are exchange metrics, not full-match win rates.

The Lab shows exact numbers, zoomable curves, feature importance and downloadable CSVs. Full confusion matrices are in sim_models/report.json. The damage measurements and final match outcomes remain available for independent analysis.

## Files to read first

Start with `extract_features()` and `build_model()` in **ml_models.py**. Then read **labels.py**, followed by `train()` in **training.py**. **simulate.py** runs the same Arena engine as the playable game to collect experience. **records.py** measures the same labels during your actual battles.


## Current combat rules and prediction definitions

The Oathbound3 version adds confirmed cancel links, real multi-hit finishers and capped launcher follow-ups. Models were retrained and re-evaluated with a fresh seed bank. Read ML_PRESENTATION_GUIDE.md for the current benchmark and ML_PREDICTION_GUIDE.md for exact labels and confusion-matrix definitions. Earlier personal logs are preserved and excluded from current-rule fitting/evaluation.
