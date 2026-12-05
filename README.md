## Project authorship

This is a two-person student project by [Zechariah Gardner](https://github.com/zakee001z) and [@faiza1997](https://github.com/faiza1997). The team supplied the game concept, gameplay mechanics, weapon/art direction and animation ideas. ChatGPT generated the implementation; artwork was generated with AI tools as described in assets/ASSETS.md. This portfolio does not claim independently hand-coded implementation or manually drawn artwork.

The AI is supervised action scoring with decision trees and a random forest, combined with programmed combat and movement rules. Evaluation is simulator-based and does not establish human-level play.

No blanket open-source license is granted by this publication; third-party dependencies retain their own licenses.

# Monster Martial Arts Arena — Palace Edition

Double-click **PLAY.bat** to play. The game starts fullscreen. Press **F11** for a window and **Esc** to return to fighter selection.

Double-click **AI_LAB.bat**, or use **AI LAB** in the game, to open the separate local browser workspace. Leave its server running while using the Lab. Opening it from a fight pauses the fight and switches the game into a window.

If a dependency is missing, run **SETUP.bat** once, then PLAY.bat. This build was checked with Windows, Python 3.14.2, pygame-ce 2.5.8, scikit-learn 1.9.0, NumPy 2.4.3 and joblib 1.5.3. SETUP installs the pinned packages into this folder's vendor directory. Python must already be installed.

## Play

Choose player and rival from the single roster, choose one of five arenas, then choose an opponent. **Simulated AI** is pretrained and its Easy / Medium / Hard modes are available immediately. **Your AI** uses a fresh personal dataset for this combat version.

| Control | Action |
|---|---|
| A / D | Move left / right |
| S | Crouch |
| W or Space | Jump |
| J / K | Light / heavy attack, including weapon attacks |
| S + J / S + K | Low strike / sweep |
| Hold away from rival | Guard high |
| Down + away | Guard low |
| H | Fighter-specific command list; pauses the match |
| P | Pause / resume |
| M | Master mute / unmute |
| F9 / F10 | Toggle music / sound effects separately |
| F11 | Fullscreen / window |
| Esc | Back / leave match |

Forward and back follow your facing. Complete combo inputs within 1.15 seconds. Down + Forward + J is now a common skill shortcut for every fighter and also accepts held directions. Specials still require the displayed energy cost. Specials require energy; the command list shows costs. Holding a key does not repeatedly add combo inputs. Each of the eight attacks has its own eight-frame row for each fighter: 112 attack sequences, 896 combat frames. Low attacks use crouched artwork at one fixed scale.

Weapons remain visible in the new walking, jumping, guard and hurt artwork. Round endings play an eight-frame victory or defeat sequence before rematch controls unlock. Original menu/battle music, weapon/element effects and generic character exertions are included; no performer recordings are used.

The five stages are Storm Palace, Original Shrine, Rooftop Dojo, Moonlit Bamboo and Eclipse Forge. The separate old Royal Shrine stage is removed.

**Watch AI Exhibition** runs the selected policy on both fighters and saves no personal training records.

## AI Lab

The Lab runs at http://127.0.0.1:8768 on this computer. Open it through AI_LAB.bat; opening ai_lab.html as a file will not start the server. It has a training desk, denser learning curves, numeric metric tables, model results, character balance figures, a matchup coverage grid, a zero-training comparison, a held-out decision inspector and a separate external human-context check. Scroll to zoom the curves, drag to pan, or use the zoom and reset buttons. CSV downloads include the full dataset and every curve value.

Training is an explicit action in the Lab. Playing records experience but does not refit a model in the background. To use new models, return to fighter selection. A match already in progress keeps its original model.

The included synthetic dataset and personal battles use different directories and model files. The prior game and its battle records remain in MonsterMartialArtsRealtime; they are not mixed into this version because the combat rules, features and labels changed.

Your AI's initial training gate is 30 completed matches with train, validation and test groups populated, plus both target classes in each split. Thirty is a starting gate, not a claim of enough data for every character. Finish rounds to retain them; abandoned rounds are logged but excluded from training.

## Code and data

- **ml_models.py**: input encoding, three classifiers, prediction and model loading.
- **labels.py**: measures successful short exchanges after an action.
- **training.py**: whole-match splits, learning curves, evaluation and difficulty trials.
- **simulate.py**: reproducible complete matches; no rendering.
- **records.py**: your append-only battle records and CSV export.
- **engine.py / combat_config.py**: combat physics, roles and balance numbers.
- **fighter_art.py**: distinct attack animation rows; no crouching scale trick.
- **game.py**: fullscreen presentation and controls.
- **ai_lab.py / ai_lab.html**: separate training workspace.
- **sim_data/**: labelled simulated CSV, compact data, match logs and pairing counts.
- **sim_models/**: pretrained models, report JSON and numeric learning curves.
- **player_data/** and **player_models/**: created as you play and train.

Choose **Untrained** to play the zero-data comparison policy immediately. The Lab reports the current combat version's measured comparison; the earlier release's scores are kept separate.

Read **ML_PRESENTATION_GUIDE.md** for what to explain in your ML presentation. Read **ML_GUIDE.md** for the ML explanation and **BALANCE_REPORT.md** for measured results. Run `python -m unittest -v test_project test_presentation test_combo_flow` for the combat/data checks. To explicitly regenerate the synthetic dataset after changing combat rules, run `python simulate.py`, then `python ml_models.py`. Retrain after changing combat data.

## Hit-confirm combos and grounded endings (flow2)

Ending poses are anchored to the actual scaled sprite pixels; breathing never pushes a fighter below the floor. All victory and defeat frames are checked for all fourteen fighters in both directions.

On an unblocked hit, use J into K, then a signature or special during the green LINK WINDOW. Confirmed follow-ups start from their wind-up pose and skip the previous move's recovery. A miss or block cannot use that faster cancel. Commands can still queue for normal recovery.

The input trail shows the keys pressed. COMMAND RECOGNIZED means the input matched; the named move and HIT-CONFIRM CANCEL banner show execution. The hit counter and damage total increase only on connected, unblocked hits while the opponent cannot recover. Three-hit signatures now make three real contacts within a shared damage budget.

Launchers allow limited airborne follow-ups. A chain has at most three cancels, and an airborne target permits at most four follow-up contacts. Damage scales down during a chain. Brief hit-stop and horizontal impact shake make contact readable without changing the combat-time training clock.

For Raiko, try J, then K on hit, then Forward > Down > Forward > J for the launcher, then Back > Forward > K for the rush. H lists each fighter's commands. Specials require energy. combo_preview.gif demonstrates real buffered inputs in the engine.

The rules changed, so the simulated models were regenerated and evaluated for flow2. Earlier personal battle lines remain in player_data/battles.jsonl, tagged with their original schema; only current-rule lines count toward current training. The Lab displays the historical count separately. ML_PREDICTION_GUIDE.md answers what success/failure and TP/TN/FP/FN mean.
