# Oathbound: Tempest Arena

## Project authorship and scope

Two-person student project by [Zechariah Gardner](https://github.com/zakee001z) and [@faiza1997](https://github.com/faiza1997). The team supplied the game concept, gameplay mechanics, weapon/art direction and animation ideas. ChatGPT generated the implementation; artwork was generated with AI tools as described in [assets/ASSETS.md](assets/ASSETS.md). This portfolio does not claim independently hand-coded implementation or manually drawn artwork.

The AI uses introductory supervised action scoring with decision trees and a random forest, combined with programmed combat and movement rules. Evaluation is simulator-based and does not establish human-level play. This is the updated game previously published as Palace Arena; the repository URL is retained for existing CV links.

No blanket open-source license is granted by this publication; third-party dependencies retain their own licenses. Personal gameplay logs, personal models and bundled dependencies are excluded from this public repository.

## Quick start

Clone the repository or fully extract its ZIP. Install Python, then run **SETUP.bat** once to install the pinned requirements locally into `vendor/`. Double-click **PLAY.bat** to play or **AI_LAB.bat** to open the local ML workspace. This release was developed with Windows and Python 3.14.2; dependencies are not bundled in the repository.

## Choose a fight

The upper left and right show the two selected fighters. Click SELECT PLAYER 1 or SELECT RIVAL, then a roster card. The large centre image previews the selected map; click a thumbnail below it to change arenas. Select an opponent mode and click FIGHT. WATCH AI runs an exhibition with no personal records. AI LAB opens a separate local training workspace.

The fictional roster is Auren, Tarek, Nyra, Seiran, Jorin, Noct, Riven, Kael, Zephyr, Daigo, Mira, Akari, Elara and Seren. The game and asset filenames use these names.

## Controls

| Control | Action |
|---|---|
| A / D | Move; hold away from the opponent to guard |
| S / down + away | Crouch / low guard |
| W / Space | Jump |
| J / K | Light / heavy attack |
| S + J / S + K | Low strike / sweep |
| H | Fighter-specific commands; pauses the round |
| P | Pause |
| F2 | Range and attack-phase overlay |
| F11 | Fullscreen / window |
| M / F9 / F10 | Master / music / effects toggle |
| Esc | Return to selection or intro |

## Timing, reach and variety

Moves have startup, active and recovery time. Damage is possible only during active contact windows. Startup can be interrupted; recovery cannot be cancelled into guard. Missed and blocked heavy attacks leave time for a retaliation. COUNTER HIT marks an interrupted startup; PUNISH marks a hit during recovery. A blocked attack causes shorter stun than a clean hit. This is an accessible 2D combat system inspired by fighting-game timing, not a reproduction of Tekken's 3D mechanics.

Normal inputs buffer for 0.14 seconds; special inputs buffer for 0.24 seconds. Early button mashing expires rather than scheduling a free attack after a long recovery. On a clean hit, a short green LINK WINDOW allows specified faster follow-ups. Blocked and missed attacks do not receive these cancels. There are at most three cancels per chain and four airborne follow-up contacts. Combo damage scales down.

Attack silhouettes are measured from complete atlas poses. Visible extension and collision range share the same active pose and range budget, including the greatsword. Only overly long forward extensions are compressed; the torso keeps its scale. Different active frames can reach different distances. F2 shows the current range/phase for inspection; it is a debugging aid, not another attack.

The roster retains eight attacks per fighter and has fighter-specific signature strike combinations. Specials include fire and electric projectiles, poison with damage over time, an iron shockwave, an overhead spinning kick, blade rushes, sword waves, a greatsword overhead cleave, thrown daggers, a fan wave and whip control. Projectile speeds and melee ranges vary; power, speed and recovery trade off. See MOVE_GUIDE.md for exact commands and measured maximum reach.

Full silhouettes are extracted across approximate sheet grid lines. Cropped defeat artwork is replaced by a full-body fall from intact hurt poses. Backward guarding uses the backward walking cycle.

## ML and data

Double-click AI_LAB.bat, or use AI LAB in the menu. The Lab runs at http://127.0.0.1:8768. Close an older Lab using its Close Lab button before reopening this release. It manages datasets, learning curves, confusion matrices, model comparisons and training. Playing collects records; training is an explicit separate action.

The models remain introductory supervised classifiers: a depth-2 Small Tree, a depth-6 Decision Tree and a 40-tree Random Forest. Each predicts a successful short exchange after a state/action pair; it does not predict the whole match winner. Read ML_PREDICTION_GUIDE.md for success labels and TP/TN/FP/FN.

The simulated dataset was regenerated for the new Oathbound combat rules. Simulated models and personal models stay separate. Earlier personal battle lines are preserved as historical records and excluded from fitting with the new rules. Your AI unlocks with 30 completed current-rule matches, populated splits and both target classes; that is a starting gate, not proof of sufficient human data.

## Source code

- game.py: intro, selection, combat UI and inputs.
- engine.py / combat_config.py / combo_rules.py: startup, collision, blocking, recovery, cancels and move budgets.
- fighter_art.py / sprite_loader.py: complete poses, full-body falls, signature animation and visible reach.
- build_contact_geometry.py / assets/contact_geometry.json: rebuildable measurements of combat artwork. Rebuild after changing an atlas; regenerate simulation and retrain afterward.
- roster.py / inputs.py: original character identities and commands.
- ml_models.py / training.py / labels.py: feature encoding, small classifiers, evaluation and outcome labels.
- simulate.py / records.py: synthetic matches and append-only personal logs.
- ai_lab.py / ai_lab.html / ai_lab.js: separate training workspace.
- sim_data/ / sim_models/: included dataset, models, metrics and learning curves.

Run `python -m unittest test_project test_presentation test_combo_flow test_oathbound` for 41 regression checks. To regenerate simulations intentionally, run `python simulate.py`, then `python ml_models.py`. Those commands replace the simulated dataset/models. Personal history is stored separately in player_data/.

## Preview

![Oathbound fighter and arena selection](selection_preview.png)
