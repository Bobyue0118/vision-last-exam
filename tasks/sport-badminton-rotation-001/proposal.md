# Proposal: Recover shuttle spin and contact timing from a partially occluded badminton smash

## Positioning

- Domain: D07 Competitive Sports
- Capability: III. Super-Decoding
- Modality: silent high-speed video
- Proposed task ID: `sport-badminton-rotation-001`

The frozen `sport-badminton-tension-001` task orders rackets by string tension using whole-smash biomechanics and impact acoustics. This proposal asks for a different inverse problem. A shuttlecock's feather skirt is only partially visible beside a racket and net post, and the solver must recover the signed spin state and the racket-contact exposure from the changing projected feather phase. The target is a continuous motion state, rather than an equipment ranking.

## Visual problem

Each recording contains a side camera at 240 fps, four direct calibration passages and sixteen shuffled query passages. In the query crop, the racket head masks the shuttle for six to ten exposures around impact and the shuttle leaves the frame before its full trajectory is visible. A small asymmetric fluorescent thread on one feather row creates a sub-pixel phase progression. The answer contains the signed spin direction, contact frame, launch elevation, and spin rate for every passage.

The decisive signal is the joint temporal order of the shuttle centroid, feather-row phase, and the racket-plane crossing. A single frame detector or nearest-neighbour template cannot distinguish a fast low-spin passage from a slower passage with the opposite signed rotation. Calibration passages estimate rolling-shutter phase, projected feather radius and the exposure-to-angle scale, while the query passages require a physical fit of translation, precession and motion blur.

## Closed solvability chain

The direct calibration view provides the contact frame, racket-plane crossing and an encoder-derived feather phase for four known passes. Fit the projected rigid-shuttle model to the visible feather arc and centroid in those calibrations, then invert the same model on each occluded query. The sign is unique because reversing spin reverses the phase residual on both sides of the occlusion, and 240 fps plus the calibration scale gives less than one-frame contact uncertainty and under 8% spin-rate uncertainty.

## Ground truth and assets

The intended source is a new high-speed global-shutter capture with an optical rotary encoder on the shuttle fixture and synchronized racket-frame timing. The encoder trace and contact photodiode are retained only in `authoring/`, while the released environment contains four calibration passages and sixteen held-out query passages. The calibration and query crops will be checked for zero faces, zero audio, stripped metadata and no answer-bearing filenames.

## Anti-shortcut and acceptance plan

The task will include a prompt-only baseline, a centroid-only baseline, a per-frame feather template baseline, and a common-trajectory ablation. All must receive reward 0. The final verifier will require exact passage IDs, a direction match, contact within two exposures, launch elevation within 3 degrees, and spin rate within 8%, with a strict all-passage binary reward. A frontier self-evaluation at a named GPT/Claude/Gemini model with `web_search = 0` will be added before this proposal is converted into a task PR.

This is a design proposal only. No media, ground truth or ready-to-merge scorer is claimed yet.
