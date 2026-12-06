# What to explain for the ML part

The project studies supervised short-exchange prediction in a fighting-game environment. It uses two Decision Trees and a 40-tree Random Forest. The algorithms stay within an introductory ML scope.

## Data, inputs and target

The current Oathbound3 combat rules were frozen before a new seed bank was run: 1960 simulated whole matches and 35,940 recorded decisions. Every ordered fighter pairing has six training, two validation and two test matches, giving 1,176 / 392 / 392 matches. The controllers vary between exploratory, programmed and random policies. Labels are calculated from game outcomes; they are not LLM guesses.

Each X row has 59 columns: current health, energy, distance, posture, the candidate move's statistics and one-hot role/action categories. The later 0.8-second exchange supplies y. Read ML_PREDICTION_GUIDE.md for the exact success/failure rules and confusion-matrix definitions. Future damage is excluded from X.

## Fitting and evaluation

Training matches fit each classifier. Validation matches select the model by log loss. Whole held-out test matches evaluate the frozen result. All decisions from one match remain together; a regression test checks that no battle ID leaks across splits.

The current Random Forest has training accuracy 80.30% and held-out simulated test accuracy 78.93%. This evaluates unseen simulator matches. All three splits share the same engine and labelling assumptions, so this does not establish human-level fighting. Current-rule human battles appear as separate preliminary evidence; earlier-rule logs are preserved and not silently mixed.

## Learning curves

Each point fits a fresh model on a larger nested set of training matches. It is not an online-learning animation. The fixed validation set is reused for these curves; test results stay outside them. The Random Forest's measured validation accuracy runs from 58.79% at 8 matches to 79.21% at 1176 matches. Small decreases and plateaus are retained. The class-prior Baseline is expected to be nearly flat.

## Zero training comparison

The Untrained policy has no fitted parameters. It assigns probability 0.5 to every candidate and picks randomly among feasible actions. Its reach helper and reaction interval match the fitted policies. An unfitted scikit-learn Decision Tree cannot predict, so this is explicitly a zero-data controller rather than a falsely labelled fitted tree.

With the common >=0.5 classification threshold, constant 0.5 predictions are positive on every row. Their accuracy follows the class proportion; AUC is 0.5 and log loss is approximately 0.693.

Separate policy trials use 392 fresh seeded matchups per policy against Rules. Zero training scored 51.53%; the highest fitted score was 87.37% for Decision Tree. These are the current combat version's measured results, not the earlier release's benchmark. Match score counts a draw as half. Results against one controller do not guarantee performance against humans or other strategies.

## Presentation order

1. State the question: can classifiers predict useful short exchanges from a state/action pair?
2. Explain simulation and human sources, then show a row of X and its later y label.
3. Explain one-hot encoding and whole-match train / validation / test separation.
4. Compare the zero-data controller, class-prior baseline, trees and forest.
5. Use the unseen-example inspector to show a real tree branch path and prediction error category.
6. Explain accuracy, precision, recall, F1, AUC, log loss and the actual confusion matrix.
7. Show measured learning curves and separate full-match trials.
8. Conclude with the limits: simulator assumptions, a short-horizon proxy target, greedy action selection and limited current-rule human testing.

More complex models or more attractive curves do not by themselves fix a mismatched task. New combat rules require new simulated evaluation; earlier battle logs remain preserved as historical data.
