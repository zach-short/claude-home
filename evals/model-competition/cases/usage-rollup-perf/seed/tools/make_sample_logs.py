"""Write a folder of synthetic agent event logs for trying the report at scale.

    python3 tools/make_sample_logs.py /tmp/sample-logs --sessions 200 --turns 12

The logs look like the observer's real input: one file per session under a
folder per project, streamed copies of each reply, tool results, and resumed
sessions that repeat part of an earlier session. The same arguments always
write the same files.
"""
import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECTS = ["kessik", "wk", "ezhomesteading", "swamp-magazine", "claude-home", "furlough"]
MODELS = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]
TOOLS = ["Read", "Edit", "Bash", "Grep", "Write"]
WORDS = ("the report reads every log file and totals usage per session model and day "
         "before it prints tables for the owner who checks the monthly budget").split()


def sentence(rng, n):
    return " ".join(rng.choice(WORDS) for _ in range(n))


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


def session_lines(rng, session, project, start, turns, counter):
    lines = []
    t = start
    cwd = f"/Users/sam/Developer/{project}"
    lines.append({"type": "summary", "summary": sentence(rng, 6), "leafUuid": f"leaf-{session}"})
    parent = None
    for _ in range(turns):
        t += timedelta(seconds=rng.randint(30, 900))
        prompt_id = f"u-{session}-{counter[0]}"
        counter[0] += 1
        lines.append({"type": "user", "sessionId": session, "uuid": prompt_id, "parentUuid": parent,
                      "cwd": cwd, "timestamp": stamp(t),
                      "message": {"role": "user", "content": sentence(rng, 12)}})
        parent = prompt_id
        model = rng.choice(MODELS)
        for step in range(rng.randint(1, 5)):
            t += timedelta(seconds=rng.randint(2, 40), milliseconds=rng.randint(0, 999))
            message_id = f"msg_{counter[0]:08d}"
            counter[0] += 1
            base = {"input_tokens": rng.randint(1, 40),
                    "cache_creation_input_tokens": rng.randint(0, 4000),
                    "cache_read_input_tokens": rng.randint(0, 90000)}
            out = rng.randint(5, 30)
            copies = rng.randint(1, 3)
            for c in range(copies):
                out += rng.randint(0, 400)
                block = ({"type": "text", "text": sentence(rng, 20)} if c < copies - 1
                         else {"type": "tool_use", "id": f"tool-{message_id}", "name": rng.choice(TOOLS),
                               "input": {"path": f"src/{rng.choice(WORDS)}.py"}})
                lines.append({"type": "assistant", "sessionId": session, "uuid": f"a-{message_id}-{c}",
                              "parentUuid": parent, "cwd": cwd, "timestamp": stamp(t),
                              "message": {"id": message_id, "type": "message", "role": "assistant",
                                          "model": model, "content": [block],
                                          "usage": dict(base, output_tokens=out)}})
            lines.append({"type": "user", "sessionId": session, "uuid": f"r-{message_id}",
                          "parentUuid": parent, "cwd": cwd, "timestamp": stamp(t),
                          "message": {"role": "user", "content": [
                              {"type": "tool_result", "tool_use_id": f"tool-{message_id}",
                               "content": sentence(rng, 30)}]}})
    return lines, t


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--sessions", type=int, default=100)
    ap.add_argument("--turns", type=int, default=10, help="average turns per session")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args(argv)
    rng = random.Random(args.seed)
    out = Path(args.out)
    counter = [0]
    start = datetime(2026, 11, 1, 7, 0, tzinfo=timezone.utc)
    previous = None
    for i in range(args.sessions):
        project = rng.choice(PROJECTS)
        session = f"{rng.getrandbits(32):08x}-{i:04d}-4c1e-9a7b-{rng.getrandbits(48):012x}"
        begin = start + timedelta(minutes=rng.randint(0, 30 * 24 * 60))
        turns = max(1, int(rng.gauss(args.turns, args.turns / 3)))
        lines, _ = session_lines(rng, session, project, begin, turns, counter)
        if previous and rng.random() < 0.25:
            # A resumed session starts with a copy of the end of the earlier one.
            lines = lines[:1] + previous[-rng.randint(5, 40):] + lines[1:]
        folder = out / f"-Users-sam-Developer-{project}"
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / f"{session}.jsonl", "w", encoding="utf-8") as f:
            for line in lines:
                f.write(json.dumps(line) + "\n")
        previous = lines
    print(f"wrote {args.sessions} sessions to {out}")


if __name__ == "__main__":
    main()
