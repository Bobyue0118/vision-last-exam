# Proposal: Recover peg-in-hole insertion order and seating depth through intermittent occlusion

## Positioning

- Domain: D04 Industrial Engineering
- Capability: III. Super-Decoding
- Modality: synchronized stereo silent video
- Proposed task ID: `ind-stereo-insertion-001`

The merged `phys-ego-manip-001` estimates scale-invariant tortuosity and net rotation for an egocentric manipulation clip. The merged `ind-reciprocal-bearing-001` reconstructs pairwise pointing directions for visible packages. This proposal changes the bottleneck to contact-constrained insertion. A robot arm carries an asymmetric peg through a cluttered fixture, and a guard hides the peg tip exactly during entry and seating. The solver must recover which hole was used, the approach handedness and the hidden seating depth over time.

## Visual problem

Two synchronized fixed cameras see the arm, a calibrated fixture and three visually similar holes. The peg tip disappears behind the guard for 8–14 frames during each insertion. Small fiducial dots on the shaft remain visible, but the arm can translate and rotate independently. Eight shuffled trials contain one successful insertion, one near miss and one retraction-and-retry sequence. The answer includes the ordered hole IDs, clockwise or counter-clockwise approach, contact frame, maximum seating depth and a 20-sample depth trace.

The decisive information is the joint stereo motion of the visible shaft, the fixture-relative wrist twist and the rebound after the hidden contact. A monocular 2D tracker cannot distinguish a shallow oblique near miss from a deep insertion because the guard removes the tip and the shaft axis is not fronto-parallel. Stereo triangulation, rigid peg geometry and a calibrated fixture plane make the hidden interval identifiable.

## Closed solvability chain

Use the commissioning checkerboard to rectify both views and estimate the shaft-to-tip rigid transform. Triangulate the visible fiducials before and after the guard occlusion, fit a constant-twist arm model, and impose the fixture-plane contact constraint during the missing interval. The hole identity is unique from the triangulated entry point, the approach handedness from the signed yaw residual, and the depth trace from the constrained tip-plane intersection. The proposed tolerances are two frames, 4 degrees, 3 mm and 6 mm respectively, above the stereo and exposure uncertainty measured in calibration.

## Ground truth and assets

The intended source is a real bench-top insertion capture with robot controller poses, hole CAD coordinates, a rigid peg marker calibration and a force-cell seating trace. The public environment will contain two synchronized camera streams and a checkerboard calibration clip. Controller poses, CAD coordinates and force-cell traces remain private to `authoring/` and are used only to generate objective `gt.json`.

## Anti-shortcut and acceptance plan

Prompt-only, single-camera, shaft-only, straight-line and no-contact-constraint baselines will be run and must score 0. The verifier will reject duplicate or missing trial IDs and use strict binary all-trial scoring. Each trial must match hole order, handedness and contact frame, and meet the stated depth tolerances. A named frontier model must be evaluated airgapped with `web_search = 0` before this proposal is promoted to a full task PR.

This is a design proposal only. No media, ground truth or ready-to-merge scorer is claimed yet.
