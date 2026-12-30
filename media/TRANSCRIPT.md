# Video transcripts

These are MuJoCo replays with direct state feedback. The shorter films use instrumental music and on-screen English text. There is no spoken narration. Speeds are marked on screen.

## [Watch the E](watch-the-e.mp4)

[English captions](watch-the-e.en.srt)

- **00:00** Watch the green E.
- **00:01.10** E shifts 40.53 mm.
- **00:03** The right arm finishes placing A.
- **00:06** The left arm returns and picks up E a second time.
- **00:10** E lands 0.043 mm from its target.
- **00:12.5** One Python policy. 3,658 bytes. No neural networks or demonstrations.
- **00:15.5** Task 1. Arrange the letters to spell JEPA.
- **00:19.5** Task 2. A push moves J before pickup.
- **00:21.5** The left gripper adjusts its reach.
- **00:24.5** Task 3. Place two markers upright in a cup.
- **00:29.5** Task 4. Seat an earbud in the right socket.
- **00:34.5** Task 5. Hold the cube steady and turn the right layer.
- **00:39.5** 2,500 of 2,500 held-out simulation trials passed. 500 per task. Zero solver warnings.

## [How JEPA recovery works](jepa-recovery-explained.mp4)

[English captions](jepa-recovery-explained.en.srt)

- **00:00** A 110 ms push displaces E by 40.53 mm.
- **00:03** The right arm finishes placing A first.
- **00:07** A second pass checks the row. E is more than 10 mm out along Y.
- **00:10** The push clears the earlier lift credit. Both fingers must lift E at least 50 mm.
- **00:14** The controller checks for slip before lowering E.
- **00:16.7** E settles 0.043 mm from its target.
- **00:18.5** In a second trial, J slides 41.19 mm before the gripper reaches it.
- **00:21.5** The controller checks the shift at hover.
- **00:23.5** A shift over 10 mm triggers a new approach.
- **00:26.5** The gripper picks up J at its new position.
- **00:28.5** The arm aligns J with the first slot.
- **00:32** The other letters follow. The largest final error is 0.060 mm.
- **00:35** All 500 disturbance trials passed. 260 after placement, 240 before pickup.

The [rendering notes](../film/README.md) list the full-length runs, seeds, clocks and measurements.
