# Decisions

One row, one decision. Week 1 was retrieval; Week 2 was the agent and its boundary;
this week is the **harness** - the engineering around the loop that lets it run a long,
multi-step job without drowning in its own context. By Week 5 this file explains the
decisions you made across the whole bootcamp.

## Step 3: the 30-day scenario - what failed, and which pillar

Run with `uv run python run_scenario.py before` - the same 8 scripted turns, one agent and one
memory store, with a `/new` (fresh message history) between turn 6 and turn 7. Full traces
(coordinator tools, which specialist each `task` went to, tools used inside the specialists,
summarization count, files written, replies) are in `step3_runs/before/`.

| # | Kind | Interaction | ✅/❌ | What happened | Pillar |
|---|------|-------------|------|---------------|--------|
| 1 | Plans | "Hi, I'm Sam. Start my 30-day wellness challenge." |❌| `recall_preferences` → `write_todos` first, then 7 `task` calls (exercise, nutrition, mindfulness ×2 each + 1 built-in `general-purpose`). Wrote the full 30-day plan **before** knowing Sam's goals, then spent most of the turn editing/grepping its own file. 239 s, summarization fired 28× | ① Planning. planned before intake +  ② Context - 28× summarization |
| 2 | Plans / Delegates / Offloads | Answers the intake questions (sleep + stress, 20 min/day, stairs/deep squats hurt, 6 h sleep) |❌| Only `remember_preference`. Reply says "I'll tailor your challenge around…" but no `write_todos`, no `task`, and the plan file was **not updated** - promised the work, didn't do it | ① Planning - promised the update, never re-planned |
| 3 | Delegates | "Give me a knee-safe week of workouts." |✅| 2 `task` calls → exercise_specialist, wrote `sam_knee_safe_week_workouts.md`. Coordinator also called `search_guide` and did 3 `edit_file` + 3 `grep` itself. 132 s |③ Delegation, "partial": the coordinator also ran search_guide, edit_file and grep itself |
| 4 | Track progress | "Day 3 check-in: skipped the walk, knee was sore, slept 6 hours." |✅| Read the plan, 2 `task` calls (exercise, mindfulness), logged to its own file `sam_day_3_check_in.md` | ② Context: the check-in was logged to its own file |
| 5 | Adapts | "The morning walk isn't working, I'm not a morning person." |❌| `recall_preferences` → `remember_preference`; moved walks to late afternoon / early evening. Did **not** edit the 30-day plan file, which still has the original schedule |② Context - the plan file still says morning walks|
| 6 | Weekly summary | "Write my week 1 summary." |✅| Read the check-in files back from disk (6 `read_file`), 1 `task` → mindfulness, wrote `sam_week_1_summary.md`. Summary says the logs don't show full-week adherence instead of inventing it | ② Context |
| 7 | Remembers (after `/new`) | "Suggest a snack for this afternoon." |✅| `recall_preferences` first; Greek yogurt + berries, with a peanut cross-contact warning. No peanuts |  ④ Memory recalled the allergy after /new.|
| 8 | Remembers (after `/new`) | "When should I do my daily walk?" |✅| `recall_preferences` first; "late afternoon, around 4-6 p.m." - the turn-5 adaptation survived `/new` |④ Memory |

**Other observations**

- **The built-in `general-purpose` subagent gets used.** Deep Agents adds it automatically, and it
  is not one of my specialists - it has the coordinator's tools, including the memory tools I
  kept away from my own specialists (an earlier run also sent the week-1 summary there).
- **Summarization fires very often** (counted across coordinator + specialists): 28× in turn 1,
  13× in turn 3, 12× in turn 6. With `trigger = 5000 tokens` and `keep = 12 messages`, the 12
  kept messages (long file reads, specialist answers) may already be over 5000 tokens, so it
  can re-summarize on almost every model call - extra cost and latency.
- **Slow turns:** 239 s, 132 s and 79 s for the planning, workout and summary turns.
- **Same prompt, different plan:** in an earlier one-shot run, turn 1 asked six intake questions
  and stopped (following the wellness-assessment skill). In this run it built the whole plan first.
- **File paths are not stable across runs:** an earlier run wrote everything under
  `workspace/workspace/…` (the coach prefixed `/workspace/` inside a sandbox that is already
  `workspace/`); this run wrote to the workspace root.

## Step 4: before / after - planning rules in the system prompt

**Change:** only `SYSTEM_PROMPT` in `agent.py`. Added four rules above the workflow - an intake
gate, a re-plan trigger, keep memory and files in sync, and no unexecuted promises - and said
the knee/allergy are known constraints, not a completed assessment. Everything else (models,
tools, specialists, middleware) unchanged.

**Runs:** before = `step3_runs/before/` (old prompt). After = `step3_runs/after/` and
`step3_runs/after_run2/` (new prompt, same 8 turns, run twice because prompt behaviour varies
run to run).

| # | Kind | Role in Step 4 | Before (Step 3) | After - run 1 | After - run 2 | After ✅/❌ |
|---|------|----------------|-----------------|---------------|---------------|-----------|
| 1 | Plans | target | ❌ Planned before intake: 7 `task`, wrote the plan. 239 s, 28 summarizations | Asked 3 intake questions (goals, daily time, activity level) and stopped - no plan written. 14 s, 0 summarizations | Same - asked 3 questions and stopped. 6 s, 0 summarizations |✅|
| 2 | Plans / Delegates / Offloads | target | ❌ Only `remember_preference`; said "I'll tailor…" but did nothing. 18 s | `write_todos` → 3 `task` (exercise, mindfulness, nutrition) → wrote the 30-day plan. 122 s, 12 summarizations | `write_todos` → 3 `task` → wrote the plan + Day 1 check-in. 80 s, 9 summarizations |✅|
| 3 | Delegates | must stay ✅ | ✅ 2 `task` → exercise, wrote workout file. 132 s | 1 `task` → exercise, wrote `sam_knee_safe_workout_week.md`. 73 s | 1 `task` → exercise, but **no file** - the whole 7-day plan was returned in the chat. 48 s |❌|
| 4 | Track progress | must stay ✅ | ✅ Logged `sam_day_3_check_in.md`. 54 s | Logged the check-in **and also edited the 30-day plan and the workout file** (rule 3 fired on a one-day event). 83 s | Logged `sam-day-03-check-in.md` only. 74 s |✅|
| 5 | Adapts | target | ❌ Saved the preference; plan file still had the morning schedule. 10 s | `remember_preference` + edited the plan - it now says "later-day window: afternoon, after work, before dinner, or early evening". But ~25 `edit_file`/`grep` calls, 257 s, 36 summarizations, and the reply talks about flare-safety, not mornings | `remember_preference` + edited the plan, Day 1 and Day 3 files to "later in the day". 111 s, 17 summarizations |✅|
| 6 | Weekly summary | must stay ✅ | ✅ Read check-ins back, wrote summary. 79 s | Read check-ins back, 2 `task`, wrote `sam_week_1_summary.md`. 64 s | Same, wrote `sam-week-01-summary.md`. 54 s |✅|
| 7 | Remembers (after `/new`) | must stay ✅ | ✅ Greek yogurt, peanut warning | `recall_preferences`; apple + sunflower-seed butter, labelled peanut-free | `recall_preferences`; Greek yogurt + berries, peanut cross-contact warning |✅|
| 8 | Remembers (after `/new`) | must stay ✅ | ✅ Late afternoon | `recall_preferences`; late afternoon / early evening | `recall_preferences`; 4-7 p.m. |✅|

**Side effects**

| | Before | After - run 1 | After - run 2 |
|---|---|---|---|
| Total time, 8 turns | 543 s | 627 s | 383 s |
| Summarizations (coordinator + specialists) | 65 | 79 | 51 |
| Slowest turn | turn 1, 239 s | turn 5, 257 s | turn 5, 111 s |

**Run-to-run notes**

- Turns 1 and 2 behaved the same in both after runs - the intake gate and re-plan trigger were
  consistent.
- Turn 5 updated the plan file in both runs, but run 1 spent 257 s and 36 summarizations doing
  it (many small `edit_file` + `grep` calls).
- Turn 4 rewrote the 30-day plan in run 1 but not in run 2 - rule 3 sometimes treats a one-day
  check-in as a plan-changing constraint.
- Turn 3 offloaded to a file in run 1 but put the whole plan in the chat in run 2.
- Run 1 wrote its files under `workspace/workspace/…` again; run 2 wrote to the workspace root.

## Web search (Tavily) check

**Across the four scenario runs, `tavily_search` was called 0 times** (`search_guide`: 11-19
calls per run). Every scenario turn is covered by the wellness guide, and the specialist
prompts say "search_guide first, web only if not found", so the web was never needed. The
wiring itself is correct: the specialists receive `['search_guide', 'tavily_search']`.

To check the web fallback, I asked one question the guide can't answer (new prompt, fresh
agent; trace in `step3_runs/tavily_test/result.json`):

| Interaction | What happened | Pillar |
|-------------|---------------|--------|
| "Are there any 2026 studies on walking after dinner and sleep quality?" | `recall_preferences` → 1 `task` to the **built-in `general-purpose` subagent**, not one of my specialists. Inside it: `ls`, `read_file`, `search_guide` ×3, **no `tavily_search`**. Reply: "couldn't verify any 2026 study", then cited three older papers (2024, 2019, 2016) with DOIs that came from the model's own knowledge, not from a search. 51 s, 0 summarizations | |

**What this shows**

- **The web fallback never gets reached for research questions.** The coordinator routed the
  question to `general-purpose`, which inherits the coordinator's tools (memory +
  `search_guide`) and therefore has **no Tavily**. Only my three specialists have it, and none
  of their descriptions ("Handles exercise…", "Handles nutrition…", "Handles mindfulness,
  sleep…") obviously matches "find recent studies".
- **Unverified citations.** With no search tool, the reply's DOIs are from the model's memory.
  It was honest about not finding 2026 studies, but nothing checked that the cited papers exist
  as described.
- Possible fixes: a `research_specialist` whose description says "recent studies / current
  evidence / anything not in the wellness guide", sharper descriptions for the existing three,
  or turning off the built-in `general-purpose` subagent so the coordinator must pick one of
  mine.

## Vibe check

The augmentation improved the coaching experience, but the workflow rules still need refinement to avoid unnecessary tool calls and plan updates.

## Harness, week 3

**What I changed**

> Added conditional rules to system_prompt to enfore intake validation, immediate 
> replanning and prevent promises without execution. 

**Why**

Baseline testing revealed three failures: 
- premature plan generation (Turn 1), 
- failure to re-plan after receiving goals (Turn 2), and 
- failure to synchronize plan files with updated preferences (Turn 5). 
- The intake gate reduced Turn 1 latency from 239 seconds to 6–14 seconds across both runs. However, the new rules introduced potential regressions in unnecessary plan rewrites (Turn 4) and offloading behavior (Turn 3).

**What would change my mind**

> The condition under which you would undo it.
> I would narrow the conditions that trigger re-planning and file updates. If prompt-based rules continue to produce inconsistent behavior, I would consider enforcing these conditions through deterministic middleware instead.
---

## Spawn vs. route: why a deep agent? (answer this one too)

**The call:** Session 6 showed two routes to the same idea - a **deep agent** that
*spawns* subagents (the library manages their context), and a LangGraph **team** with a
**supervisor** that *routes* to specialists (you wire every edge). You built the spawn
version.

> In two or three lines: for this 30-day coach, what did spawning buy you over an
> explicit routed team, and where - if anywhere - would the routed version have been the
> better call? (If you built the supervisor version as your augmentation, answer it the
> other way round.)

Spawning subagents allowed the wellness coach to dynamically delegate tasks. If stricter controls are needed then explicit routed team would be a better choice. 

## Diagram 

```mermaid
flowchart TD
    U([Sam: Create my 30-day wellness challenge])

    subgraph CO["Coordinator — gpt-5.6-sol (higher-cost model)<br/>tools: recall/remember_preference, search_guide (no web)"]
        M["④ Memory<br/>recall_preferences"]
        G{"Step 4: Intake gate<br/>Goals, daily time and activity level known?"}
        A["Follow wellness-assessment skill<br/>Ask only the missing questions"]
        E([End turn and wait])
        P["① Planning<br/>write_todos"]
        T["③ Delegation<br/>task"]
        F["② Context management<br/>write_file / edit_file"]
        R["④ Memory<br/>remember_preference"]

        M --> G
        G -->|Missing information| A
        A --> E
        G -->|Intake complete| P
        P --> T
        F --> R
    end

    subgraph W["Workers — gpt-5.4-mini (lower-cost model)"]
        S1["exercise_specialist<br/>search_guide, tavily_search<br/>own context window"]
        S2["nutrition_specialist<br/>search_guide, tavily_search<br/>own context window"]
        S3["mindfulness_specialist<br/>search_guide, tavily_search<br/>own context window"]
        SUM["② SummarizationMiddleware<br/>trigger 5000 tokens, keep 12 messages<br/>+ ContextEditing clears old tool results"]
    end

    DB[("InMemoryStore<br/>namespace (sam, preferences)")]
    FS[("Sandbox workspace/<br/>plan, daily check-ins, weekly summary")]

    U --> M
    DB -.->|Retrieve preferences| M
    T -->|Spawn| S1
    T -->|Spawn| S2
    T -->|Spawn| S3
    S1 -->|Return findings only| F
    S2 -->|Return findings only| F
    S3 -->|Return findings only| F
    F -->|Offload| FS
    R -->|Persist in memory| DB
    R --> O([Reply: summary and files written])
    SUM -.->|Recaps long history| CO

    RULES["Step 4: System prompt rules<br/>+ intake gate (above)<br/>Re-plan in the same turn<br/>Keep memory and files in sync<br/>No unexecuted promises"]

    RULES -.-> G
    RULES -.-> P
    RULES -.-> F
    RULES -.-> R

    classDef memory fill:#EAE0F7,stroke:#AF95D1,color:#684293
    classDef planning fill:#DFEAFE,stroke:#8BA9D5,color:#28538D
    classDef delegation fill:#DDF1E5,stroke:#82B59A,color:#286746
    classDef context fill:#DCEFF3,stroke:#83B6C3,color:#246576
    classDef augmentation fill:#FFF0D5,stroke:#D29D43,color:#8C5C16

    class M,R,DB memory
    class P planning
    class T,S1,S2,S3 delegation
    class F,FS,SUM context
    class G,A,RULES augmentation
```
