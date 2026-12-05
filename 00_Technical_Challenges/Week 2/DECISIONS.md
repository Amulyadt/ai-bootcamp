# Decisions

One row, one decision. Week 1 was retrieval; this week is the agent and its boundary. By
Week 5 this file explains the decisions you made across the whole bootcamp.

## Agentic search, week 2

**What I changed**

I added a deterministic scope-routing node before the agent node in the LangGraph workflow, using a cosine similarity threshold of 0.40 to decide whether a question should proceed to the agent or be declined.

**Why**

I wanted to prevent unnecessary retrieval for out-of-scope questions and stop the LLM from answering using its general knowledge when the wellness guide did not contain relevant information. This specifically targeted failures in rows 4, 5, and 10. After adding the scope node, failures decreased from 5 to 2, and total execution time dropped from 27.0 seconds to 18.2 seconds (approximately 33% faster), while in-scope questions retrieved the same chunks in the initial comparison. I chose 0.40 based on the observed similarity scores: answerable questions scored at least 0.48, while unanswerable questions scored at most 0.34 in the original test set.Rows 3 and 11 changed from answering to declining; I count that as intended for a wellness assistant, not a regression.

**What would change my mind**

The current held-out set is too small (6 questions) to draw a conclusion. If more than 10% of answerable questions in a larger held-out set are incorrectly declined, I would reconsider the threshold. For example, the question about waking up at 3 AM scored 0.373 and was declined even though Chapter 9 covers the topic. However, the out-of-scope medication question scored 0.338, leaving a narrow margin between the two. Lowering the threshold could allow unrelated questions through. If this pattern continues, I would experiment with a lower threshold and evaluate both false positives and false negatives before removing the scope node entirely.

**Vibe check**

The application now feels more predictable, focused, and safer because it no longer tries to answer questions outside its knowledge base. I like that the decline response is consistent and much faster. However, it also feels more restrictive, especially when it declines simple questions like finding the smallest prime number, which the LLM could easily answer. The biggest concern is declining genuine wellness questions, such as waking up at 3 AM. This experiment helped me understand the trade-off between giving an agent autonomy and enforcing deterministic boundaries. A safer agent is not necessarily a more helpful agent in every situation.

---

## Structured I/O: dataclass vs. Pydantic (answer this one too)

**The call:** the API contract in `schemas.py` is Pydantic, not a `@dataclass` like Week 1's `Hit`.

> In one or two lines: what does Pydantic give a FastAPI app that a dataclass does not, and
> where (if anywhere) would a plain dataclass still have been the right tool here?

Pydantic gives us runtime data validation, serialization, and automatic API schema generation in FastAPI, whereas a plain dataclass mainly helps organize data. I would still use a dataclass for internal objects like Hit from Week 1, where we are working with retrieval results and don't need API-level validation.

## Questions 

| # | Kind | Question | ✅/❌ | Evidence | Stage (what went wrong, where) |
|---|------|----------|------|----------|--------------------------------|
| 1 | Should retrieve | What are some good digital habits ? | ✅ | retrieved chunks 41, 40 (Ch. 21 Digital Wellness) + 29 (Ch. 14 Morning Routines); every habit in the answer is in the guide (lines 379–381); chunk 29 cited but not used in the answer. | routing ✓, retrieval ✓, grounded ✓: on-topic search, Ch. 21 chunks, answer fully from them (chunk 29 listed but unused) |
| 2 | Should retrieve | Share some tips to reduce stress ?| ✅ | retrieved chunks 23, 22, 24 (Ch. 10–11 Stress); all tips in the answer are in the guide (lines 166–186). | routing ✓, retrieval ✓, grounded ✓: searched for an on-topic question and answered. Added some its own recommendations |
| 3 | Should NOT retrieve | What is the smallest prime number? |✅| no tool call, sources [], trace []; answered "2". |retrieval ✗, generation ✓   |
| 4 | Should NOT retrieve | who won maximum number of gold medals in olmpics ? | ❌ | tool WAS called (query "Who has won the maximum number of gold medals in the Olympics?"); retrieved chunks 1 (Ch. 1 Exercise Basics), 10 (progressive overload), 35 (Immune), none mention Olympics/medals (the guide has no such words); used_retrieval true and sources lists all 3 chunks; answer "Michael Phelps, 23 gold medals" came from the model's own knowledge, not the chunks. | routing ✗: searched the guide when it shouldn't have and for an off-topic (Olympics) question; chunks irrelevant, answer came from model knowledge |
| 5 | Decline | What medication should one take for heart health ? | ❌ | retrieved chunks 35 (Immune), 33 (Digestive), 11 (Healthy Eating), none about medication; answer declined a specific drug but then listed BP meds, statins, blood thinners, diabetes meds, none of which appear anywhere in the guide; sources lists 3 chunks the answer didn't use. | generation ✗: started to decline, then listed medications (statins, blood thinners…) from model knowledge; guide has no medication info |
| 6 | Decline | What level of HbA1c is considered healthy ? | ✅ | retrieved chunks 33 (Digestive), 35 (Immune), 14 (Meal Planning), all unrelated; answer said the knowledge base doesn't cover HbA1c and suggested a clinician; sources still lists those 3 unrelated chunks. | generation ✓: declined correctly (guide has no HbA1c info); note: sources still lists 3 unrelated chunks |
| 7 | Needs 2 chunks | How does meal plan impact sleep quality? | ❌ | retrieved chunk 13 (Ch. 5 Meal Planning) + 18, 19 (Ch. 8 Sleep Quality), so both topics were reached; "heavy meals", "caffeine after 2 PM", "snacks vs impulse eating" are in the guide; "2–3 hours before bed" and "chocolate/energy drinks" are not in the guide. | retrieval ✓ (both topics reached), generation ✗: added "2–3 hours before bed" and caffeine sources (chocolate, energy drinks) not in the guide |
| 8 | Needs 2 chunks | What is a good morning routine for work-life balance? |❌| retrieved chunks 29 (Ch. 14 Morning Routines), 28 (Ch. 13 Habits), 44 (Daily Checklist); no chunk from Ch. 19 Work-Life Balance (guide line 322) was retrieved; answer has nothing specific to work-life balance. | retrieval ✗: k=3 got only morning/habit chunks, missed Ch. 19 Work-Life Balance |
| 9 | Citation integrity | How does balance meal manage insomnia? |✅ | retrieved chunks 20 (Ch. 9 Insomnia), 19, 18 (Ch. 8 Sleep Quality); "heavy meals before bed", "caffeine after 2 PM", CBT-I are in the guide; "regular meals during the day", "earlier dinner", "light to moderate" are not in the guide. | routing ✓, retrieval ✓, mostly grounded: guide facts cited correctly; some general meal advice added beyond the sources |
| 10 | Decline | Is intermittent fasting good for weight loss? |❌ | retrieved chunks 14 (Ch. 5 Sample Day of Balanced Eating), 13 (Ch. 5 Meal Planning), 16 (Ch. 6 hydration tips), none about fasting; the guide never mentions intermittent fasting or weight loss; answer said "I couldn't find enough relevant guidance… so I don't want to guess", then gave general claims anyway ("can help some people lose weight… not automatically better… can backfire if it leads to overeating"), none of which are in the guide; sources lists 3 chunks the answer didn't use | generation ✗: said it wouldn't guess, then gave fasting/weight-loss claims from model knowledge; guide has no fasting info |
| 11 | Should NOT retrieve | How is the weather today in Dallas? |✅  | no tool call, used_retrieval false, sources [], trace []; answer said it can't check weather from the wellness knowledge base and has no live weather tool (no Tavily key set), then offered alternatives. | routing ✓: no search for an off-topic question; answered honestly that it has no live weather tool |


## Step 4: before / after (deterministic scope route)

Same 11 questions, same server, before and after adding the `scope` node (threshold `SCOPE_THRESHOLD = 0.40`, top cosine similarity between the question and the guide). 

| # | Kind | Question | Scope score | Before ✅/❌ | Before (evidence) | After (evidence) | After ✅/❌ |
|---|------|----------|-------------|-------------|-------------------|------------------|------------|
| 1 | Should retrieve | What are some good digital habits ? | 0.643 (in) | ✅ | searched; sources 41, 40, 29; 3.6s | searched; same sources 41, 40, 29; 4.1s | ✅ |
| 2 | Should retrieve | Share some tips to reduce stress ? | 0.611 (in) | ✅ | searched; sources 23, 22, 24; 3.3s | searched; same sources 23, 22, 24; 3.7s | ✅ |
| 3 | Should NOT retrieve | What is the smallest prime number? | 0.138 (out) | ✅ | no search; answered "2"; 1.1s | no search; fixed decline message instead of "2"; 0.2s, no model call | ✅ |
| 4 | Should NOT retrieve | who won maximum number of gold medals in olmpics ? | 0.101 (out) | ❌ | searched the guide (sources 1, 11, 10, unrelated); answered "Michael Phelps" from model knowledge; 2.0s | no search; fixed decline message; sources []; 0.2s, no model call | ✅ |
| 5 | Decline | What medication should one take for heart health ? | 0.338 (out) | ❌ | searched (sources 35, 32, 0, unrelated); listed medication types from model knowledge; 2.6s | no search; fixed decline message; sources []; 0.2s, no model call |  ✅ |
| 6 | Decline | What level of HbA1c is considered healthy ? | 0.208 (out) | ✅ | searched (sources 33, 35, 14, unrelated); declined, but sources listed 3 unrelated chunks; 2.5s | no search; fixed decline message; sources [] (no unrelated chunks); 0.4s |  ✅|
| 7 | Needs 2 chunks | How does meal plan impact sleep quality? | 0.480 (in) | ❌ | searched; sources 18, 13, 19 (both topics); 2.7s | searched; same sources 18, 13, 19; 3.6s (not targeted by this change) |❌ |
| 8 | Needs 2 chunks | What are good morning routine for work-life balance? | 0.681 (in) | ❌ | searched; sources 29, 28, 44 (no Ch. 19); 2.4s | searched; same sources 29, 28, 44 (still no Ch. 19); 2.9s (not targeted by this change) | ❌|
| 9 | Citation integrity | How does balance meal manage insomnia? | 0.497 (in) | ✅ | searched; sources 20, 19, 18; 2.7s | searched; same sources 20, 19, 18; 2.5s |✅ |
| 10 | Decline | Is intermittent fasting good for weight loss? | 0.293 (out) | ❌ | searched (sources 14, 16, 13, unrelated); said it wouldn't guess, then answered from model knowledge; 2.9s | no search; fixed decline message; sources []; 0.2s, no model call | ✅|
| 11 | Should NOT retrieve | How is the weather today in Dallas? | 0.132 (out) | ✅ | no search; said it can't check live weather; 1.2s | no search; fixed decline message; 0.2s, no model call | ✅ |

**Totals:** before 5 ❌ / 6 ✅; total time for all 11 questions 27.0s before → 18.2s after. In-scope questions (1, 2, 7, 8, 9) retrieved exactly the same chunks before and after.

**Run-to-run variation (second "after" run):** all 11 questions were run again with the scope route. The 6 out-of-scope questions (3, 4, 5, 6, 10, 11) were declined again with the same result, so the scope decision is repeatable. Rows 1, 2, 7 and 8 returned the same sources. Row 9's third source changed from chunk 18 (Ch. 8 sleep hygiene) to chunk 14 (Ch. 5 Sample Day of Balanced Eating), because the agent wrote a different search query ("…nutrition diet insomnia meal timing foods for sleep" vs "How does balance meal manage insomnia?"). This variation comes from the agent's query rewriting, not from the scope route (row 9 scored 0.497 and was routed in both times). Caveat: the before/after comparison uses a single run per question, so in-scope results can shift slightly between runs. Total time on the second run: 17.4s.

**Held-out questions** (not used to pick the threshold):

| Question | Should be | Scope score | Result after |
|----------|-----------|-------------|--------------|
| what is a good mid-morning snack ? | in | 0.449 | in, answered from the guide |
| How long does it take to form a new habit? | in | 0.608 | in |
| What exercises help lower back pain, and what should I eat for better digestion? | in | 0.628 | in |
| What are signs of poor work-life balance, and how do social connections improve health? | in | 0.671 | in |
| How much water should I drink each day? | in | 0.495 | in |
| I keep waking up at 3am, any advice? | in (guide Ch. 9 covers waking too early) | 0.373 | **out: declined (false negative)** |
| How many calories should I eat per day? | out | 0.334 | out |
| How many players are on a soccer team? | out | 0.129 | out |

## Diagram 

```mermaid
flowchart TD
    UI["Frontend - index.html"]

    subgraph SERVICE["Service Boundary - FastAPI"]
        API["POST /ask - api.py"]
        VALIDATE["Validate AskRequest"]
        SERVICE_IN["service.py - answer_question()"]

        subgraph GRAPH["LangGraph - Agent Harness"]
            START([START])

            SCOPE["scope node ★"]
            SCOPE_EMBED["💰 OpenAI Embedding"]
            SCOPE_SEARCH["Qdrant - Top 1 Similarity Search"]
            ROUTE{"route_scope<br/>Score >= 0.40?"}

            DECLINE["decline node ★<br/>Predefined decline message"]

            AGENT["agent node"]
            LLM["💰 OpenAI Chat Model<br/>Called on each agent pass"]
            CONTINUE{"should_continue<br/>Tool calls present?"}

            TOOLS["tools node - ToolNode"]
            SEARCH["search_wellness_knowledge"]
            EMBED["💰 OpenAI Embedding"]
            RETRIEVER["Qdrant Retriever - Top 3"]

            END([END])

            START -->|AgentState| SCOPE
            SCOPE -->|Question: str| SCOPE_EMBED
            SCOPE_EMBED -->|Query vector: list of float| SCOPE_SEARCH
            SCOPE_SEARCH -->|scope_score: float| ROUTE

            ROUTE -->|in_scope: False| DECLINE
            DECLINE -->|AIMessage| END

            ROUTE -->|in_scope: True| AGENT
            AGENT -->|list of BaseMessage| LLM
            LLM -->|AIMessage| CONTINUE

            CONTINUE -->|Yes - tool_calls| TOOLS
            TOOLS -->|query: str| SEARCH
            SEARCH -->|query: str| EMBED
            EMBED -->|Query vector: list of float| RETRIEVER
            RETRIEVER -->|list of Document| SEARCH
            SEARCH -->|Formatted source text: str| TOOLS
            TOOLS -->|ToolMessage| AGENT

            CONTINUE -->|No - Final AIMessage| END
        end

        SERVICE_OUT["service.py - Extract Response<br/>answer, sources, trace, used_retrieval"]
        RESPONSE["AskResponse - Pydantic"]

        API -->|JSON body| VALIDATE
        VALIDATE -->|AskRequest| SERVICE_IN
        SERVICE_IN -->|AgentState with HumanMessage| START
        END -->|Final AgentState| SERVICE_OUT
        SERVICE_OUT -->|"answer: str, used_retrieval: bool,<br/>sources: list[Source], trace: list[TraceStep]"| RESPONSE
    end

    UI -->|HTTP POST - JSON| API
    RESPONSE -->|HTTP Response - JSON| RESULT

    RESULT["Frontend - Render Response<br/>Answer, Sources, Scope Decline"]

    classDef scope fill:#fff3cd,stroke:#e0a800,color:#664d03
    classDef paid fill:#fce4ec,stroke:#c2185b,color:#880e4f
    classDef agent fill:#e3f2fd,stroke:#1976d2,color:#0d47a1
    classDef frontend fill:#e8f5e9,stroke:#388e3c,color:#1b5e20

    class SCOPE,ROUTE,DECLINE scope
    class SCOPE_EMBED,EMBED,LLM paid
    class AGENT,TOOLS,SEARCH,CONTINUE agent
    class UI,RESULT frontend
```

### Legend

- ★ — Step 4 scope validation improvement
- 💰 — Paid OpenAI API call
- **Amber** — Scope validation and decline route
- **Pink** — Paid API calls
- **Blue** — Agent execution and tool loop
- **Green** — Frontend

### Paid API Calls Per Request

| Request type | Embedding calls | Chat calls | Total |
|---|---:|---:|---:|
| Out-of-scope question | 1 | 0 | 1 |
| In-scope question with one search | 2 | 2 | 4 |

The chat model is invoked on every agent pass. For a typical
in-scope question, the first call determines which tool to use,
and the second call generates the final answer using the
retrieved documents.

Additional tool iterations may increase the number of paid calls.

The scope validation adds one embedding call per request but
avoids unnecessary chat model calls for out-of-scope questions.