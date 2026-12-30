# Credits and licenses

This distribution contains an independent heuristic policy, a pinned PiPER workcell and presentation tools. The workcell and the controller use the [MIT license](LICENSE).

- The workcell, scorer and letter definitions come from [Copula Lab, intact-zero-hl](https://github.com/copula-lab/intact-zero-hl/tree/6163712ea9c57bcf71b48c3b0063f58a51e15a58), copyright 2026 Copula Lab. The simulator and evaluation sources in the saved plan retain their original hashes. The original 5,099-byte controller was replaced. Its baseline run is preserved.
- The PiPER model and CAD files originate in [Google DeepMind’s MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/main/agilex_piper). Copyright 2024 RosenYin. The [model license](assets/agilex_piper/LICENSE) and a [copy for the visual meshes](film/assets/LICENSE) are included. The render-only gripper tips match the simulated pad dimensions.
- Space Grotesk is copyright 2020 The Space Grotesk Project Authors. IBM Plex Mono is copyright 2017 IBM Corp. The fonts remain under their respective SIL Open Font Licenses in [SpaceGrotesk-OFL.txt](film/fonts/SpaceGrotesk-OFL.txt) and [IBMPlexMono-OFL.txt](film/fonts/IBMPlexMono-OFL.txt).
- The benchmark is inspired by [RoboParty’s INTACT-Zero](https://roboparty.github.io/INTACT-Zero/). The experiment follows [Jiayi Weng’s Heuristic Learning](https://trinkle23897.github.io/beating-neural-nets/). This is an independent simulation study.
- The videos use render-only geometry, recorded simulation state and an original programmatic soundtrack. No third-party music, demonstrations, voice recordings or physical robot footage are included. External Python packages and FFmpeg are installed separately.

Product names identify the models and tasks. The work has no claimed endorsement from their manufacturers, the original benchmark authors or the upstream project.

## Upstream model notice

Third-party asset:
- AgileX PiPER MJCF (assets/agilex_piper/piper.xml): MIT License,
  adapted from google-deepmind/mujoco_menagerie (see assets/agilex_piper/LICENSE).
