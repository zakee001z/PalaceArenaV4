# Flow2 combo / floor release checks

Checked 5 December 2026.

- 34 automated tests passed across test_project, test_presentation and test_combo_flow.
- Every victory and defeat frame was rendered for all 14 fighters in both directions, including breathing tails. No visible fighter pixels appeared below the floor; the intentional dark floor shadow is excluded.
- A real light > heavy > launcher > rush sequence produced four connected hits. Cancels require an unblocked hit, use capped chain depth and shorter follow-up startup, and do not reset to an idle pose.
- Signature attacks produced three real contacts with a shared damage budget. Blocked/whiffed moves did not gain hit-confirm cancels. Recovered defenders reset the combo count. Airborne follow-ups were capped.
- Hit-stop froze the combat clock while buffered input resumed correctly afterward. The actual-input combo_preview.gif was captured from the playable renderer.
- Sequential and held common specials, mirrored inputs, energy feedback, heavy-fighter input buffering, audio controls and weapon movement remained covered.
- The unchanged success/failure label rules were checked for winning damage trades, safe defense, safe approach and tied-damage failures. Future outcomes remain excluded from the input columns.
- Models were regenerated for the changed combat rules using 1,960 new seeded matches, with whole-match train/validation/test separation and the same 392-match trial per policy. Old personal battle lines remain intact and are not mixed with the current rules.
- The Lab includes measured confusion matrices and TP/TN/FP/FN categories for held-out examples.

These checks establish functionality and initial simulator evaluation, not perfect balance or human-level play.
