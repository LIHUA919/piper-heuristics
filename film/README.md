# Rebuild the recordings

These clips use the same simulator, task seeds and policy as the [reported holdout](../evidence/holdout-fresh/summary.json). They are offline renders of the measured poses. The renderer has no role in the controller or its score.

## One command

Run this from the repository root on macOS or Linux. Install Python 3.12, a C++17 compiler, FFmpeg with libx264 and AAC, and ffprobe first.

```sh
bash film/render.sh
```

The build creates a local video-only virtual environment, a small CPU rasterizer and a new output directory. It renders one film at a time. No viewer, browser, display server or GPU is required. To regenerate a single episode, pass a name such as `bash film/render.sh placed`. Other names are `active`, `arrange`, `markers`, `earbud` and `cube`. Use `social` for the square overview or `breakdown` for the two-case explainer. Use `check` to rerun all six selected trials, confirm the saved records and test one rendered frame without encoding the films.

The reference machine used Apple clang, FFmpeg 9.0.1 and CPython 3.12.13 on arm64 macOS. Exact benchmark replay and visual rendering are separate checks. FFmpeg versions, text rasterization and compilation settings can change video bytes.

## Selected examples

These are six illustrations from five tasks. The two JEPA disturbance modes come from separate episodes. The full scores use all 2,500 sampled trials. Indices below start at zero within each task.

| Clip | Holdout row | Seed | Simulation | What to watch |
|---|---:|---:|---:|---|
| [Arrange](../media/01-jepa-arrange.mp4) | 53 | 3312179167369641 | 29.23 s | Both arms move the shuffled letters APEJ into the JEPA row. |
| [After placement](../media/02-jepa-recovery.mp4) | 317 | 7742117114001344 | 36.45 s | At 22.002 s, E moves 40.53 mm. A goes down before E is picked up again. |
| [Before pickup](../media/02b-jepa-replan.mp4) | 295 | 553286983752643 | 29.83 s | At 0.294 s, J moves 41.19 mm. The corrected approach starts at 1.04 s. |
| [Markers](../media/03-marker-insert.mp4) | 2 | 3464665620272741 | 16.03 s | Left then right. Both markers must reach the cup floor. |
| [Earbud](../media/04-airpods-insert.mp4) | 4 | 6927893925410391 | 8.19 s | The stem turns downward into the right socket. |
| [Cube](../media/05-rubiks-turn.mp4) | 1 | 7869023101207421 | 5.91 s | Both grippers hold while the right layer turns 90.514°. |

## How the footage stays tied to the trials

1. [capture.py](capture.py) checks all six SHA-256 hashes and calls the original `sim.eval.trial`. A read-only Python profile callback copies MuJoCo body positions and rotations at 2 ms intervals. It also records contact masks, the cube hinge angle and the applied force array. The evaluator generates the disturbance itself. The observer never changes an action, pose, force, seed or score.
2. Each trace must reproduce its original trial record field for field. The two push traces must also show exactly 55 force steps and reproduce the published 180-step displacement measurement. The short [capture manifests](../evidence/filmed-trials/) accompany the films. Local NPZ files can be regenerated.
3. [scene.py](scene.py) attaches render-only surfaces to those body transforms. Arm links use the PiPER CAD files. The gripper tips follow the workcell pads. The letters use the workcell stroke footprints. The cup, markers, earbud shell, lid, cube stickers, lighting, table grid and target outlines are visual styling. The camera does not change the physical scene.
4. [raster.cpp](raster.cpp) uses CPU triangle rasterization, soft shadows and ambient occlusion. [episodes.py](episodes.py) samples the nearest recorded simulation step at 30 frames per second. Full episodes include every phase with normal-speed playback, short start and end holds, and camera cuts.
5. [social.py](social.py) and [breakdown.py](breakdown.py) label edited speeds. The breakdown plots sampled distances, heights and lateral offsets. The 40.53 mm displacement is a planar distance from the pre-push pose. The 40.51 mm reading is a Y-axis offset from the target. The 0.043 mm result uses the final 3D distance from E to its goal. [score.py](score.py) synthesizes the soundtrack locally. Full-length episodes are silent.

The published camera views use complete motion traces from selected successful trials. Shown objects are stylized simulation geometry. The clips contain no footage of physical robots.
