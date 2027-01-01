# Proposal: Infer robot contact mode from hidden jaw motion and wrist recoil

## Positioning

- Domain: D04 Industrial Engineering
- Capability: III. Super-Decoding
- Modality: stereo silent video plus motor audio
- Proposed task ID: `ind-contact-compliance-001`

The merged `ind-grasp-ledger-001` reconstructs repeated jaw strokes, gaps and wrist poses from stereo video and a wrist microphone. This proposal targets the contact mechanics inside a single stroke. The jaws and object interface are hidden by a fixture, so the solver must infer whether the object was rigidly caught, slipped through the fingers, or was compliant-dragged from the coupled wrist recoil and motor current sound.

## Visual and acoustic problem

A fixed stereo pair observes a gripper wrist, a flexible tool shank and a calibration checkerboard. An opaque guard hides the jaws during each of twelve shuffled attempts. Three contact modes share the same commanded close trajectory and nearly identical final wrist position. The difference is a 20–45 ms recoil, a damped 3D wrist oscillation and a short motor-current transient. The output for each attempt is the contact mode, the contact exposure, peak normal impulse and post-contact slip distance.

This is not a jaw-cycle ledger. The intended bottleneck is separating a hidden contact event from commanded motion and camera vibration. Stereo triangulation and audio-video time alignment are needed jointly. A single view, audio-only pulse detector, or wrist displacement without the calibration clock cannot recover all four fields.

## Closed solvability chain

Commissioning clips provide the stereo projection matrices, the motor-current impulse response and a rigid-tool calibration for the recoil transfer function. Estimate the wrist pose in both views, align the acoustic transient to the stereo clock, subtract the commanded-motion template and fit the damped six-DoF recoil model. The three contact modes have disjoint calibrated impulse signatures, and the synchronized cameras resolve contact within two exposures while the force-cell trace supplies an objective impulse reference.

## Ground truth and assets

The intended capture uses a real parallel-jaw cell instrumented with a six-axis force/torque sensor, jaw encoder and current probe. The released environment will contain calibration runs plus twelve held-out stereo/audio attempts. Force-cell logs, encoder traces, synchronization offsets and per-attempt mode labels remain in `authoring/` and are never copied into the environment.

## Anti-shortcut and acceptance plan

The task will test prompt-only, audio-only, single-camera, centroid-only and commanded-trajectory controls. Each must score 0. The verifier will enforce exact attempt IDs and mode labels, contact within two frames, peak impulse within 15%, and slip distance within 5 mm under a binary all-attempt reward. A frontier self-evaluation under `web_search = 0` and an airgapped container will be required before promotion from Draft to a full task PR.

This is a design proposal only. No media, ground truth or ready-to-merge scorer is claimed yet.
