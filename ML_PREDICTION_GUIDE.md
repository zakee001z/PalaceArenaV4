# What the model predicts, and TP / TN / FP / FN

For a battle state and a proposed action, the classifier estimates **the probability of a successful exchange over the following 0.8 seconds of combat time**. Hit-stop pauses do not advance that clock. This is a binary prediction: success is 1 and failure is 0.

The inputs are recorded before the action: health, energy, distance, posture and move statistics. The success label is calculated afterward from measured game outcomes, not included in the inputs.

## Exact label rules

Success means at least one condition holds:

1. Damage dealt is greater than damage received.
2. The action was Guard, Retreat, Jump or Crouch, the opponent was already attacking within 420 pixels, and damage received is at most 3.
3. The action was Advance, the distance closes by at least 80 pixels, and damage received is at most 3.

Every other case is labelled failure. A 10-for-10 damage trade is therefore failure for a normal attack. A defensive action can succeed without dealing damage. These are the project's chosen proxy rules, not a universal definition of the best move. Later actions can overlap the window, and a round ending early provides a shorter observation. This is separate from winning the full match.

## Prediction versus observation

At an estimated probability of 0.5 or higher, the model predicts success. Below 0.5, it predicts failure. “Positive” and “negative” name the predicted class; “true” and “false” say whether the prediction was correct.

| | Actual success (1) | Actual failure (0) |
|---|---|---|
| Predicted success (1) | **TP — true positive:** correctly predicted success | **FP — false positive:** predicted success, but it failed |
| Predicted failure (0) | **FN — false negative:** predicted failure, but it succeeded | **TN — true negative:** correctly predicted failure |

A model predicting success when an attack deals 15 damage and receives 2 produces a TP. Predicting success when it deals 0 and receives 12 produces an FP. Predicting failure for that damaging outcome is a TN; predicting failure for the successful 15-for-2 exchange is an FN.

## Current held-out Random Forest counts

| | Actual success | Actual failure |
|---|---:|---:|
| Predicted success | TP = 3400 | FP = 1059 |
| Predicted failure | FN = 421 | TN = 1634 |

Accuracy = (TP + TN) / all examples. Precision = TP / (TP + FP): how often predicted successes were successful. Recall = TP / (TP + FN): how many observed successes were detected.

The Lab's Explain & compare tab shows this table for each fitted model. Its held-out example inspector shows the before-action inputs, later damage measurements, predicted probabilities and the TP/FP/TN/FN category.
