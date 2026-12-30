"""Passively sample the original MuJoCo trial. No scene, policy or scorer patches."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EVIDENCE = ROOT / "evidence" / "holdout-fresh"
REPO = ROOT
sys.path.insert(0, str(REPO))
from sim import env, policy
from sim import eval as scorer

# Two different trials for two different disturbance modes. Indices are zero-based.
PICKS = {
    "arrange": (0, 53),
    "placed": (1, 317),
    "active": (1, 295),
    "markers": (2, 2),
    "earbud": (3, 4),
    "cube": (4, 1),
}


def verify():
    plan = json.loads((EVIDENCE / "plan.json").read_text())
    for path, sha in plan["sha256"].items():
        if hashlib.sha256((REPO / path).read_bytes()).hexdigest() != sha:
            raise ValueError(f"Frozen input changed: {path}")
    return plan


def record(tag):
    plan = verify()
    task_i, row = PICKS[tag]
    task = env.TASKS[task_i]
    expected = json.loads((EVIDENCE / (task + ".json")).read_text())[row]
    seed = plan["seeds"][task][row]
    assert expected["seed"] == seed
    world = []
    phases = []
    masks = []
    hinge = []
    forces = []

    def save(f):
        data = f["d"]
        agent = f["agent"]
        world.append(
            np.column_stack(
                [data.xmat.reshape(-1, 3, 3).reshape(-1, 3), data.xpos.reshape(-1)]
            ).reshape(-1, 3, 4)
        )
        phases.append((agent.phase, agent.i))
        masks.append(f.get("mask", [0] * (len(agent.g) + int(task_i == 4))))
        hinge.append(float(data.qpos[-1]) if task_i == 4 else 0.0)
        forces.append(data.xfrc_applied[19 : 19 + len(agent.g), :2].copy())

    def observe(frame, event, value):
        if event != "return":
            return
        if (
            frame.f_code is policy.Policy.step.__code__
            and frame.f_back.f_code is scorer.trial.__code__
        ):
            save(frame.f_back.f_locals)
        if frame.f_code is scorer.trial.__code__ and value and value.get("passed"):
            save(frame.f_locals)

    previous = sys.getprofile()
    try:
        sys.setprofile(observe)
        measured = scorer.trial((task, seed, plan["word"]))
    finally:
        sys.setprofile(previous)
    if measured != expected:
        raise ValueError((tag, measured, expected))
    verify()
    assert len(world) == round(expected["seconds"] / env.DT) + 1
    traj = np.array(world)
    milestones = [
        dict(step=i, seconds=round(env.DT * i, 3), phase=ph, item=int(j))
        for i, (ph, j) in enumerate(phases)
        if not i or phases[i - 1] != (ph, j)
    ]
    goal = env.scene(task, seed, plan["word"])[2]
    meta = dict(
        task=task,
        row=row,
        seed=seed,
        timestep=env.DT,
        record=measured,
        goals=goal,
        phases=milestones,
        policy_sha256=plan["sha256"]["sim/policy.py"],
    )
    if task_i == 1:
        j = measured["push_index"]
        k = measured["push_step"]
        xy = traj[:, 19 + j, :2, 3]
        delta = xy[k + 180] - xy[k]
        assert round(float(np.linalg.norm(delta)) * 1000, 2) == measured["push_mm"]
        active = np.nonzero(np.linalg.norm(np.array(forces)[:, j], axis=1))[0]
        assert np.array_equal(active, np.arange(k, k + 55))
        meta["push"] = dict(
            letter="JEPA"[j],
            step=k,
            seconds=round(k * env.DT, 3),
            duration=round(len(active) * env.DT, 3),
            delta_mm=(delta * 1000).tolist(),
            final_error_mm=float(np.linalg.norm(traj[-1, 19 + j, :, 3] - goal[j][:3]) * 1000),
        )
    out = HERE / "traces"
    out.mkdir(exist_ok=True)
    (out / (tag + ".json")).write_text(json.dumps(meta, indent=2) + "\n")
    np.savez(
        out / (tag + ".npz"),
        world=traj,
        mask=np.asarray(masks, dtype=np.uint8),
        hinge=np.array(hinge),
    )
    print(tag, seed, len(world), measured, "MATCH", flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or PICKS:
        record(name)
