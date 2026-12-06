# Oathbound release verification

Checked 5 December 2026. All 41 automated tests passed across test_project, test_presentation, test_combo_flow and test_oathbound.

- Complete silhouette extraction retains Tarek's feet that crossed the previous cell boundary.
- All fourteen fighters: backwards walking/guarding, victory and full-body defeat remain on the floor in both directions.
- Every active melee pose's visible forward endpoint matches the collision range within two pixels.
- Damage cannot occur during startup; misses cannot be cancelled into guard or another normal attack.
- A blocked heavy permits a real retaliation; recovery punishment is detected and its damage matches the health loss.
- Early mash inputs expire; true on-hit links, three-contact signatures and limited air follow-ups still work.
- Intro has exactly one PLAY button; its callback opens the rendered combined fighter/map selection screen.
- Audio controls, energy gates, one-hot features, group-separated data splits and fast model probabilities remain covered.
- Actual buffered-input combo, Tarek backward walking and full-body ending demos are included. Screenshots come from the playable renderer with temporary data directories.

The models were retrained from 1,960 fresh simulated matches for Oathbound3, including 1,176 training, 392 validation and 392 test games. Every model and the zero-training policy received the same separate 392-match fighting trial. These checks demonstrate functional behaviour and simulator evidence, not perfect balance or human-level skill.

Public staging verification: 6 December 2026. Re-ran all four test modules on the curated public files using the pinned dependencies: 41 tests passed. Personal gameplay data was excluded from this checkout.
