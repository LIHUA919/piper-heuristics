# PiPER Heuristics

**Five manipulation tasks in 3,658 bytes of Python.** A single controller passed all 2,500 trials in a fresh MuJoCo holdout with zero solver warnings. It uses the simulated state directly. The runs are headless and CPU-only.

[![A green E slides away from an already placed row. The right arm finishes A, then the left arm lifts E back into place.](media/jepa-recovery.gif)](media/jepa-recovery-explained.mp4)

[Watch the 44-second overview](media/watch-the-e.mp4) · [See both recovery modes](media/jepa-recovery-explained.mp4) · [Read the controller](sim/policy.py) · [Check the raw results](evidence/holdout-fresh/summary.json)

[Open the local replay page](index.html) to switch between all eight videos or jump straight to the push, the new grip and the side-by-side comparison. Open the file from an extracted checkout so its relative media links work.

## What happens when a letter moves?

In the replay above, a 110 ms push moves the green E **40.53 mm**. The right arm is already working on A. It finishes that move, then the policy checks the row again. Any letter at least 10 mm away along the Y axis gets picked up again. E lands **0.043 mm** from its target. The maximum final position error over all four letters in this particular trial is 0.064 mm.

A second trial shows a different response. The blue J moves **41.19 mm before pickup**. At hover, the controller checks whether the object moved more than 10 mm in the table plane. It recomputes the approach above the new grip point before descending. No seed or scheduled push time is passed into the policy.

In the 500 perturbation trials, 240 pushes hit the current target and 260 moved a previously placed letter. The evaluator clears earlier grip and lift credit for the affected letter. The gripper must lift it at least 50 mm with both fingers after the push.

## Replay the experiment

With Python 3.12 installed, run this command from the project root.

```sh
bash replay.sh
```

The script reuses a compatible Python environment or creates a temporary one. It limits the run to four workers, replays the [saved plan](evidence/holdout-fresh/plan.json) and compares the seven JSON files byte for byte. The complete replay on the reference Mac took about five minutes. The evaluator prints one line when all 500 trials of a task finish. Different CPU architectures or numerical builds can change floating-point results.

For a quick inspection of the existing files, run `python3 verify.py`. It uses only the Python standard library and checks the saved hashes, seed ranges, order, counts and errors without simulating a new episode.

To run quick seeds and sample a new holdout yourself, use fresh output paths.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt -c evidence/versions.txt
wc -c sim/policy.py
python sim/eval.py --trials 10 --jobs 4 --output quick.json
python eval/holdout.py --jobs 4 --out new-holdout
```

## Results and videos

These results cover 500 distinct held-out seeds per task, drawn after the policy was frozen. All 2,500 seeds lie outside the small integers used for development. Each video below shows a full trial at normal speed with a short opening and closing hold. The simulation clock is visible throughout.

| Task and full replay | Passed | Warnings | Worst final error | Raw records |
|---|---:|---:|---:|---|
| [Arrange JEPA](media/01-jepa-arrange.mp4) | 500/500 | 0 | 0.124 mm | [JSON](evidence/holdout-fresh/jepa_arrange.json) |
| JEPA recovery · [after placement](media/02-jepa-recovery.mp4) · [before pickup](media/02b-jepa-replan.mp4) | 500/500 | 0 | 0.131 mm | [JSON](evidence/holdout-fresh/jepa_perturb.json) |
| [Stand two markers in a cup](media/03-marker-insert.mp4) | 500/500 | 0 | 0.078 mm | [JSON](evidence/holdout-fresh/marker_insert.json) |
| [Seat an earbud](media/04-airpods-insert.mp4) | 500/500 | 0 | 0.051 mm | [JSON](evidence/holdout-fresh/airpods_insert.json) |
| [Turn one cube layer](media/05-rubiks-turn.mp4) | 500/500 | 0 | 0.919 mm | [JSON](evidence/holdout-fresh/rubiks_turn.json) |

Each error is the largest recorded Euclidean distance to the goal across all scored objects and all 500 trials for that task, following release, retraction and 350 ms of settling. For the cube this measures the core. The worst remaining face angle was 0.527° against the 1° limit. See the [metrics](evidence/metrics.json) for the worst seeds and contact statistics.

## How the policy works

The method follows [Jiayi Weng’s Heuristic Learning](https://trinkle23897.github.io/beating-neural-nets/). Each failed trial gives a reason to change the controller code. No neural networks, gradient updates or demonstration trajectories are used.

1. **Solve the grip geometry.** A closed-form inverse kinematics routine maps top-down and side-entry targets to PiPER joint angles. Each letter provides the center and orientation of its first stroke.
2. **Move and observe.** Cosine interpolation produces smooth joint targets. Position and velocity feedback track them. The policy resamples object positions during approach and at hover to compensate for displacement and slip.
3. **Respect contact.** The grippers lift and release via physical contacts. For the cube, the left gripper stabilizes the core and the right gripper turns the outer layer. The evaluator checks actual contact forces, warnings, collisions, release, stability and final pose.

The first new version passed the two JEPA tasks and the markers, then failed all ten quick trials for the earbud and cube. The stem caught the rim and the right gripper overlapped the cube core. A higher transfer waypoint, slip correction and better finger placement resolved those failures. The final policy and the untouched upstream baseline both passed 50/50 on quick seeds 0–9. The final source is 28.3% smaller and used 51.6% more simulated motion time on those same seeds. [Baseline](evidence/baseline.json) · [First version](evidence/quick-initial.json) · [Final quick run](evidence/quick.json)

Only [sim/policy.py](sim/policy.py) counts toward 3,658 bytes. It imports `math` and `cmath` and operates on arrays supplied by the simulator. The workcell, evaluator, letter geometry, rendering code and assets are separate. The reference environment used CPython 3.12.13, MuJoCo 4.2.0 and NumPy 2.5.5 on macOS arm64.

```text
SHA-256  d48df1956c85b2e67059f6a2d30d6761de1eb7ce440c62eef3773f30765366f8
```

## Scope and provenance

This is an independent controller for [Copula Lab’s reconstructed MuJoCo workcell](https://github.com/copula-lab/intact-zero-hl/tree/6163712ea9c57bcf71b48c3b0063f58a51e15a58), inspired by [INTACT-Zero](https://roboparty.github.io/INTACT-Zero/). The benchmark supplies joint states, rigid object poses and task goals. The JEPA trials use the word JEPA. The earbud trial uses a single active arm. The cube rests on a stand with one movable layer. The results make no claim about unseen tasks, camera-based control, arbitrary cube solving or physical robots.

Videos are offline renders of sampled MuJoCo rigid-body transforms. The capture tool re-runs each selected seed through the frozen evaluator and requires an exact match to its saved record. The two edited films label changes in playback speed. The deck, target outlines, equipment styling and audio are presentation layers. [Rebuild the films](film/README.md) · [Video descriptions](media/TRANSCRIPT.md) · [Licenses and credits](NOTICE.md)
