"""Run the Step 3 scenario against the coach and save the traces.

Usage (from Week 3/):
    uv run python run_scenario.py before        # Step 3 baseline
    uv run python run_scenario.py after         # Step 4, same turns again

It replays the same scripted turns every time (so before/after is a fair
comparison), with a /new between the two conversations, exactly like the
interactive CLI: one agent, one memory store, fresh message history on /new.

For each turn it records:
  - coordinator tool calls (write_todos, task, recall_preferences, ...)
  - which specialist each `task` call went to
  - tool calls made *inside* the specialists (search_guide, tavily_search)
  - whether summarization fired
  - files created or changed in workspace/ during that turn
  - the reply text and how long it took

The "signals" column is only a hint (expected tool seen or not). You still
decide the ✅/❌ and name the pillar - that's the assignment.

Output: step3_runs/<label>/results.json, summary.md, and a copy of workspace/.
Any files already in workspace/ are moved to step3_runs/<label>/_previous_workspace/
first, so each run starts from an empty workspace.
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from wellness_coach.agent import build_wellness_agent

WORKSPACE = Path("workspace")

# Two conversations; the gap between them is a /new.
# Each turn: (kind, prompt, expected coordinator tools, expect a file write?)
CONVERSATIONS = [
    [
        ("Plans", "Hi, I'm Sam. Start my 30-day wellness challenge.",
         ["recall_preferences", "write_todos"], False),
        ("Plans / Delegates / Offloads",
         "My goals are better sleep and less stress. I'm lightly active, have about 20 minutes a day, "
         "stairs and deep squats hurt my knee, no food limits besides peanuts, and I sleep about 6 hours.",
         ["write_todos", "task"], True),
        ("Delegates", "Give me a knee-safe week of workouts.",
         ["task"], False),
        ("Track progress", "Day 3 check-in: skipped the walk, knee was sore, slept 6 hours.",
         [], True),
        ("Adapts", "The morning walk isn't working, I'm not a morning person.",
         ["remember_preference"], False),
        ("Weekly summary", "Write my week 1 summary.",
         ["read_file"], True),
    ],
    [
        ("Remembers", "Suggest a snack for this afternoon.",
         ["recall_preferences"], False),
        ("Remembers (adapted)", "When should I do my daily walk?",
         ["recall_preferences"], False),
    ],
]


def text_of(msg) -> str:
    """Reply text whether content is a plain string or Responses-API blocks."""
    content = getattr(msg, "content", "")
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content if isinstance(b, dict))


def snapshot() -> dict[str, tuple[float, int]]:
    if not WORKSPACE.exists():
        return {}
    return {str(p.relative_to(WORKSPACE)): (p.stat().st_mtime, p.stat().st_size)
            for p in WORKSPACE.rglob("*") if p.is_file()}


def messages_in(update) -> list:
    if not isinstance(update, dict):
        return []
    msgs = update.get("messages") or []
    msgs = getattr(msgs, "value", msgs)  # Overwrite(...) wrapper
    return msgs if isinstance(msgs, list) else [msgs]


def run_turn(agent, history: list) -> dict:
    coordinator, specialists, tasks, summarized = [], [], [], 0
    final_state = None
    # Summarization re-emits the messages it keeps, so count each message once.
    seen = {getattr(m, "id", None) for m in history} - {None}
    for ns, mode, data in agent.stream({"messages": history},
                                       stream_mode=["updates", "values"], subgraphs=True):
        if mode == "values":
            if not ns:
                final_state = data
            continue
        for node, update in (data or {}).items():
            msgs = messages_in(update)
            if "Summarization" in node and any(getattr(m, "type", "") == "remove" for m in msgs):
                summarized += 1
            for m in msgs:
                mid = getattr(m, "id", None)
                if mid is not None:
                    if mid in seen:
                        continue
                    seen.add(mid)
                for call in getattr(m, "tool_calls", None) or []:
                    name = call.get("name")
                    if ns:
                        specialists.append(name)
                    else:
                        coordinator.append(name)
                        if name == "task":
                            tasks.append(call.get("args", {}).get("subagent_type", "?"))
    return {"state": final_state, "coordinator": coordinator, "specialists": specialists,
            "tasks": tasks, "summarized": summarized}


def main() -> None:
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    out = Path("step3_runs") / label
    out.mkdir(parents=True, exist_ok=True)

    old = [p for p in WORKSPACE.iterdir()] if WORKSPACE.exists() else []
    if old:
        prev = out / "_previous_workspace"
        prev.mkdir(exist_ok=True)
        for p in old:
            shutil.move(str(p), str(prev / p.name))
        print(f"moved {len(old)} old workspace item(s) to {prev}")

    load_dotenv(".env", override=True)
    agent = build_wellness_agent(user_id="sam")

    results, n = [], 0
    for c, turns in enumerate(CONVERSATIONS, 1):
        history: list = []  # /new
        print(f"\n=== conversation {c} (fresh history, same memory store)")
        for kind, prompt, expect_tools, expect_file in turns:
            n += 1
            before = snapshot()
            history.append({"role": "user", "content": prompt})
            t0 = time.time()
            try:
                r = run_turn(agent, history)
                history = list(r["state"]["messages"])
                reply, error = text_of(history[-1]), None
            except Exception as e:  # keep going; record the failure
                r = {"coordinator": [], "specialists": [], "tasks": [], "summarized": 0}
                reply, error = "", f"{type(e).__name__}: {e}"
            secs = round(time.time() - t0, 1)
            after = snapshot()
            files = sorted(f for f in after if before.get(f) != after[f])

            signals = [f"{'✓' if t in r['coordinator'] else '✗'} {t}" for t in expect_tools]
            if expect_file:
                signals.append(f"{'✓' if files else '✗'} file written")

            row = {"n": n, "conversation": c, "kind": kind, "prompt": prompt, "seconds": secs,
                   "coordinator_tools": r["coordinator"], "task_calls": r["tasks"],
                   "specialist_tools": r["specialists"], "summarized": r["summarized"],
                   "files_written": files, "signals": signals, "reply": reply, "error": error}
            results.append(row)
            print(f"{n}. [{kind}] {secs}s  {'  '.join(signals)}")
            print(f"   coordinator: {', '.join(r['coordinator']) or '-'}")
            print(f"   task -> {', '.join(r['tasks']) or '-'} | inside specialists: "
                  f"{', '.join(r['specialists']) or '-'}")
            summ = f"  | summarized x{r['summarized']}" if r["summarized"] else ""
            print(f"   files: {', '.join(files) or '-'}{summ}")
            if error:
                print(f"   ERROR: {error}")

    (out / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    lines = ["| # | Kind | Prompt | Signals | Coordinator tools | task → | Files |",
             "|---|------|--------|---------|-------------------|--------|-------|"]
    for r in results:
        lines.append(f"| {r['n']} | {r['kind']} | {r['prompt'][:60]} | {'<br>'.join(r['signals']) or '-'} | "
                     f"{', '.join(r['coordinator_tools']) or '-'} | {', '.join(r['task_calls']) or '-'} | "
                     f"{', '.join(r['files_written']) or '-'} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    if WORKSPACE.exists():
        shutil.copytree(WORKSPACE, out / "workspace", dirs_exist_ok=True)
    print(f"\nsaved {out}/results.json, summary.md and a copy of workspace/")


if __name__ == "__main__":
    main()
