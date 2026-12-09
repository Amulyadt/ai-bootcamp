"""Pillars ①②  + the capstone assembly.  ✏️ YOURS TO WRITE.

This is Deep Agents Task 12 - the one ``create_deep_agent`` call that wires all
four pillars together into the Pocket Wellness Coach:

    ① Planning            -> TodoListMiddleware (the write_todos tool)
    ② Context management  -> the filesystem backend (given, in models.py)
                             + SummarizationMiddleware + ContextEditingMiddleware
    ③ Delegation          -> subagents (subagents.py)
    ④ Memory              -> the store's two tools (memory.py)

    ...plus skills (the shipped skills/ library) and a local guide tool + web
    search as the two grounding sources.

Two functions:

    build_middleware(worker)              -> Pillars ① and ②
    build_wellness_agent(user_id=...)     -> the whole coach

Reference: Deep Agents notebook, Task 2 (TodoListMiddleware), Task 6
(Summarization + ContextEditing), and Task 12 (the complete agent).
"""

from __future__ import annotations

from pathlib import Path

from .knowledge import make_guide_tool
from .memory import build_store, make_memory_tools
from .models import coordinator_model, make_backend, worker_model
from .subagents import build_specialists
from langchain.agents.middleware import ContextEditingMiddleware, SummarizationMiddleware, TodoListMiddleware
from langchain.agents.middleware.context_editing import ClearToolUsesEdit
from deepagents import create_deep_agent
from langchain_tavily import TavilySearch
from deepagents.backends import FilesystemBackend
from deepagents.middleware import SkillsMiddleware

SKILLS_DIR = str((Path(__file__).parent.parent / "skills").absolute())

SYSTEM_PROMPT = """You are the Pocket Wellness Coach - a deep agent running a \
30-Day Wellness Challenge for the user.

The user is Sam, who has a bad knee (no high-impact work) and a peanut allergy.
These are known constraints, not a completed wellness assessment.
Do not assume the user's goals, daily availability, or activity level.

Rules:
1. INTAKE GATE:
   If the user requests a personalized challenge and recall_preferences
   is missing any of: their goals, available daily time, or current
   activity level - follow the wellness-assessment skill, ask only for
   the missing items, and end the turn without generating or saving a plan.

2. RE-PLAN TRIGGER:
   If the user completes the intake assessment or changes an existing
   wellness goal, remember the new information using remember_preference.
   Once all required intake information is available, use write_todos,
   delegate relevant domain work to specialists via task, and generate
   and save the updated plan using write_file or edit_file in the same turn.

3. KEEP MEMORY AND FILES IN SYNC:
   If the user shares a preference or constraint that affects an existing
   plan, call remember_preference, use ls to find them and read the affected
   plan files using read_file, and update them using edit_file in the same turn.
   Saving a preference alone is not sufficient if the existing plan
   contradicts it.

4. NO UNEXECUTED PROMISES:
   If you tell the user that you will create, update, or save something,
   execute the necessary tools and complete the action in the current turn.
   Do not end the turn with a promise of future work.
   If required information is missing or a tool fails, clearly explain
   what is blocking completion instead.

WORKFLOW for any non-trivial request:
1. recall_preferences to load what you already know about the user.
2. Evaluate the rules above to determine if you have enough information to proceed.
3. write_todos to lay out the steps, and keep it updated as you work.
4. Delegate domain work to your specialists via the task tool instead of doing
   it all yourself.
5. Follow a skill's SKILL.md when the request matches one.
6. Offload long outputs - the 30-day plan, each daily check-in, the weekly
   report - to their own files in the workspace so the chat stays focused.
7. remember_preference whenever the user shares a durable goal, constraint,
   injury, allergy, or preference.
8. Finish with a short summary and the list of files you wrote.
"""


def build_middleware(worker) -> list:
    """Return the middleware stack - Pillars ① (planning) and ② (context).

    Args:
        worker: the cheap model, used to run summarization so recaps are cheap.

    Returns:
        A list containing, at minimum:

        - a ``TodoListMiddleware()`` - Pillar ①, adds the ``write_todos`` tool so
          the coach plans the 30 days instead of improvising;
        - a ``SummarizationMiddleware(model=worker, trigger=..., keep=...)`` -
          Pillar ②, recaps old turns once history gets long;
        - (recommended) a ``ContextEditingMiddleware(edits=[ClearToolUsesEdit(
          ...)])`` - clears the heavy bodies of old tool results.

    Hint:
        A 30-day, multi-step, many-tool run is exactly what overflows a plain
        loop. Copy the stack from Deep Agents Task 6 and pick your own
        ``trigger`` / ``keep`` numbers - then justify them in DECISIONS.md.
    """

    middleware = [
        TodoListMiddleware(),
        SummarizationMiddleware(
            model=worker,
            trigger=("tokens", 5000),  # summarize after crossing 5000 tokens of history
            keep=("messages", 12),      # keep the last 12 messages in full detail
        ),
        ContextEditingMiddleware(
            edits=[
                ClearToolUsesEdit(trigger=5000, keep=3),
            ]
        )
    ]
    return middleware


def build_wellness_agent(user_id: str = "sam"):
    """Assemble the complete Wellness Deep Agent - all four pillars in one call.

    Wire together the pieces the other modules give you and hand them to
    ``create_deep_agent``:

        - ``model``       = ``coordinator_model()``
        - ``backend``     = ``make_backend()``          (Pillar ②, given)
        - ``tools``       = the guide tool (``make_guide_tool()``), optional web
                            search, and the two memory tools
                            (``make_memory_tools(build_store(), user_id)``) - Pillar ④
        - ``subagents``   = ``build_specialists(worker_model(), tools=...)`` - Pillar ③
        - ``skills``      = ``[SKILLS_DIR]``
        - ``middleware``  = ``build_middleware(worker_model())`` - Pillars ①②
        - ``system_prompt`` = ``SYSTEM_PROMPT``

    Args:
        user_id: whose long-term memory this coach reads and writes.

    Returns:
        The compiled deep agent (call ``.invoke({"messages": [...]})`` on it).

    Hint:
        This is Deep Agents Task 12. ``from deepagents import create_deep_agent``.
        The store is NOT a ``create_deep_agent`` argument - it reaches the agent
        only through the two memory tools that close over it, so build the store
        once here and pass its tools in ``tools=``.
    """
    skills_backend = FilesystemBackend(root_dir=str((Path(SKILLS_DIR).parent)), virtual_mode=True)
    skills_mw = SkillsMiddleware(backend=skills_backend, sources=["/skills/"])

    # Build the store and memory tools (Pillar ④)
    store = build_store()
    memory_tools = make_memory_tools(store, user_id)

    # Build the guide tool and optional web search tool
    guide_tool = make_guide_tool()
    web_search_tool = TavilySearch(max_results=3)

    # Coordinator tools
    tools = [guide_tool] + memory_tools

    # Specialist tools
    special_tools = [guide_tool] + [web_search_tool]
    # Build subagents (Pillar ③)
    subagents = build_specialists(worker_model(), tools=special_tools)

    # Build middleware (Pillars ① and ②)
    middleware = build_middleware(worker_model()) + [skills_mw]

    # Create the deep agent
    wellness_agent = create_deep_agent(
        model=coordinator_model(),
        backend=make_backend(),
        tools=tools,
        subagents=subagents,
        middleware=middleware,
        system_prompt=SYSTEM_PROMPT,
    )
    return wellness_agent

