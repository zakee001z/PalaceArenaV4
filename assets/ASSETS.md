# Artwork

The fourteen combat_*.png sheets and the Moonlit Bamboo / Eclipse Forge backgrounds were generated for this version with OpenAI image generation. Combat sheets reference the existing roster artwork for consistent costumes and identity. They are stylized fictional arena avatars, not official game assets.

Each combat sheet has eight columns and eight rows. Rows map to light, heavy, low strike, sweep, signature combination, skill, rising attack and rush. The runtime uses one scale across the entire sheet. Source PNGs remain intact; cell slicing and stray-fragment removal happen while loading.

The roster_*.png sheets and the three earlier stage backgrounds are reused from the existing project. No new third-party sprite pack or external game artwork was downloaded for this update. New generation prompts are recorded in generation_prompts.json.

## Movement and outcomes update

The fourteen motion_*_v2.png atlases were generated with the built-in image tool from the existing combat sheets as identity/costume references. Each contains eight columns and six rows: armed walk, armed jump, guards, hit reactions, victory and defeat. All 672 motion frames were loaded and each fighter's round-end sequence checked for distinct poses. The prompt set is in motion_generation_prompts.json.

The WAV music and effects in audio/ are original procedural compositions created by compose_audio.py: two looping instrumental themes, weapon/element sounds, impacts, UI and round cues, and generic synthesized character exertions. They contain no performer recordings or third-party music.

## Oathbound pose repair

Illustrated atlas grids are approximate. The loader extracts full connected silhouettes across nominal cell boundaries so walking feet are preserved. Some final defeat-row poses were already clipped by the source PNG boundary. Gameplay replaces those cells with a full-body falling sequence using intact hurt poses and a ground-anchored rotation. The supplied PNGs are preserved.

Melee extension is capped to the move reach beyond the torso. contact_geometry.json records the unscaled-forward endpoints after the same uniform sprite scaling used by the renderer; engine collision selects the same active pose. build_contact_geometry.py rebuilds these measurements if combat artwork changes. Signature sequences combine fighter-specific attack rows.
