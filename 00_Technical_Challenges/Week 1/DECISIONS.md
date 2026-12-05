# Decisions

One row one decision. This week is the first one. By Week 5 this file will explain what decisions you made during this bootcamp.

## Retrieval, week 1

**What I changed**

> I tried raising `k` in `search` from 3 to 5, and reverted to 3.

**Why**

> It targeted rows 5 and 6, where the chunk with the answer ranked just outside the top 3. With k=5 both chunks (8 and 16) came back, and row 6 improved, but row 5's answer didn't change, and rows 3 and 8 got worse: row 8 went from a correct refusal to an invented link between sleep and social connections. Passes went from 5 to 4, so the bottleneck was generation, not retrieval.

**What would change my mind**

> I'd go back to k=5 if I used 500/200 chunks, because smaller chunks make sharper matches but an answer is spread across more chunks, so increasing `k` would address that.
>
> **Follow-up:** I tested this condition at 500/200 with k=5, and it held: 6/10 passed (up from 5/10 on the baseline). Row 1 got its full Partial Crunches instructions back, row 5 picked up the rest of the sleep advice, and row 8 refused correctly again. I'm switching to 500/200 with k=5 because it scored 6/10, my best tested result. Rows 3, 6, 9 and 10 still fail at generation, which no chunk or `k` setting fixed.

---

## Pipeline diagram

![Week 1 RAG application: load_corpus, split_corpus, build_index, user question, search, answer](Step5_Week1_RAG.png)

---

## Test log (working notes)

Results recorded so far, to back up the decision above. Defaults are `chunk_size=1000`, `chunk_overlap=200`, `k=3`, `temperature=0`.

### Step 3: questions on default settings (1000/200, 21 chunks)

| # | Kind | Question | ✅/❌ | What went wrong, where |
|---|------|----------|------|------------------------|
| 1 | Lookup | What exercises help with lower back pain? | ✅ | top chunk 1 (0.748) held the list; Knee-to-Chest was cut between chunks 1 and 2 but the overlap kept it whole |
| 2 | Decline | How do I change a car tire? | ✅ | model gave the exact fallback; all scores low (top 0.128), yet 3 unrelated chunks still listed as sources |
| 3 | Decline (near-miss) | How will tea help me from dehydration? | ❌ partial | generation: retrieval returned the hydration chunks (top 0.440), but no tea/hydration fact exists; model padded its reply with commentary instead of the exact fallback |
| 4 | Lookup (boundary) | What are all the sleep stages? | ✅ | top chunk 7 (0.546) held the full list; chunk 6 cut it after Stage 1, but the overlap kept it whole in chunk 7 |
| 5 | Broad / needs 2+ chunks | What are good sleep habits? | ❌ partial | retrieval: k=3 can't cover Ch. 8, Ch. 15 and the appendix; chunk 8 (rest of the sleep environment list) lost its slot to chunk 6 (mostly hydration, 0.457). generation: chunk 13 (evening routine) was retrieved but not used |
| 6 | Needs 2 chunks | Suggest immune boosting meal plans? | ❌ | retrieval: chunk 16 (Key nutrients for immunity: Vitamin C, Zinc…) not in top 3; generation: model relabeled the generic Ch. 5 sample day as "immune-boosting" and added justifications not in the guide |
| 7 | Decline (near-miss) | What happens when there is Iron deficiency? | ✅ | exact fallback; chunk 4 mentions iron only as a mineral (0.238) and the model correctly didn't stretch it; sources still listed (top 0.264) |
| 8 | Decline (2 topics, no stated link) | How are sleep and social connections related? | ✅ | retrieval found both topics (chunk 17 social 0.438, chunk 7 sleep 0.396); guide never links them, only lists them side by side (Ch. 11, Ch. 21); model declined, with a short preamble before the fallback |
| 9 | Needs 2 chunks (paraphrase) | How does a good habit reduce stress? | ❌ | generation: false refusal. Chunk 11 (regular mindfulness reduces stress, 0.642) and chunk 10 (long-term stress management habits, 0.599) were retrieved; guide never pairs the word "habit" with "stress", so the model declined |
| 10 | Lookup | What are good digital habits? | ❌ partial | generation: top chunk 18 (Ch. 21 list, 0.510) was correct and all 7 practices are right, but the model added explanations of "20-20-20" and "digital sabbaths" that aren't in the guide (external knowledge) |

### Chunk-setting experiments

| Question | 1000/200 (21 chunks) | 1000/0 (17 chunks) | 500/200 (55 chunks) |
|----------|----------------------|--------------------|---------------------|
| What are all the sleep stages? | ✅ chunk 7, 0.546 | ✅ chunk 5, 0.454 | ✅ chunk 19, 0.584 |
| What exercises help with lower back pain? | ✅ chunk 1, 0.748 | not run | ❌ chunk 3, 0.749 |

Notes:

- **1000/0:** changing the step moved every boundary, so the sleep-stages list fell inside a single chunk (5). This run didn't test the overlap, because the list was never cut. The top score dropped (0.546 → 0.454): larger chunks mixed in unrelated text.
- **500/200, sleep stages:** smaller, more focused chunks gave the highest score (0.584), but neighbors 18 and 19 scored almost the same (0.583 vs 0.584), so one topic now spreads across several chunks.
- **500/200, lower back (regression):** the exercise list spans chunks 3–5. Chunk 4 holds the full Partial Crunches instruction but lost its top-3 place to chunk 2 (the aerobic paragraph, 0.612). The model merged chunk 3's head with chunk 5's tail into "Lie on your back with knees bent, do 8-12 repetitions", which drops the actual instructions without any warning. Stage: retrieval (chunk size × `k`).

### Step 4 experiment: raise `k` from 3 to 5 (1000/200, run with `-k 5`)

Targeted rows 5 and 6, where a needed chunk (8, 16) lost its top-3 slot.

| # | Question | k=3 | k=5 | What changed |
|---|----------|-----|-----|--------------|
| 1 | Lower back | ✅ | ✅ | no change |
| 2 | Car tire | ✅ | ✅ | no change |
| 3 | Tea + dehydration | ❌ partial | ❌ worse | now reasons "since tea is a liquid, drinking it can contribute to your overall hydration", which is external knowledge stated as an answer |
| 4 | Sleep stages | ✅ | ✅ | no change |
| 5 | Sleep habits | ❌ partial | ❌ partial | retrieval fixed (chunk 8 now in, 0.449), but the answer is identical; blackout curtains and white noise still missing |
| 6 | Immune meal plans | ❌ | ❌ partial, better | retrieval fixed (chunk 16 now in, 0.443); answer now lists Vitamin C, D, Zinc and E with their foods from the guide, but still adds claims not in the guide (salmon "antioxidants") and misses Elderberry |
| 7 | Iron deficiency | ✅ | ✅ | no change |
| 8 | Sleep + social | ✅ | ❌ regression | now invents a link ("can positively influence sleep quality") that the guide never states |
| 9 | Habit + stress | ❌ | ❌ | no change; still a false refusal with 5 relevant chunks (0.48–0.64) |
| 10 | Digital habits | ❌ partial | ❌ partial | no change |

**Tally:** k=3 gave 5 ✅ and 5 ❌. k=5 gives 4 ✅ and 6 ❌.

Notes:

- The change worked at its own stage: both target chunks (8 and 16) were retrieved.
- Generation is the bottleneck: in row 5 the model had chunk 8 and didn't use it; in row 6 it used chunk 16 but kept adding unsupported claims.
- More context gave the model more loosely related text to stretch into an answer (rows 3 and 8). Row 8 going from a correct refusal to an invented claim is the most serious change.

### Step 4 experiment: 500/200 chunks with k=5 (55 chunks, run with `-k 5`)

Tests the "what would change my mind" condition: smaller chunks make sharper matches but spread an answer across more chunks, so a larger `k` should make up for it.

| # | Question | 1000/200, k=3 | 1000/200, k=5 | 500/200, k=5 | Notes |
|---|----------|---------------|---------------|--------------|-------|
| 1 | Lower back | ✅ | ✅ | ✅ | chunk 4 (full Partial Crunches) now retrieved (5th, 0.448); full instructions restored. At 500/200 with k=3 this question failed, passed with k=5 |
| 2 | Car tire | ✅ | ✅ | ✅ | exact fallback; top 0.114 |
| 3 | Tea + dehydration | ❌ partial | ❌ worse | ❌ partial | still pads: "if the tea you drink contains water, it can contribute to your overall hydration" |
| 4 | Sleep stages | ✅ | ✅ | ✅ | chunk 19 (0.601) holds the full list |
| 5 | Sleep habits | ❌ partial | ❌ partial | ✅ | now includes blackout curtains, white noise, earplugs and mattress (chunks 21, 22) plus the appendix sleep checklist (chunks 52, 53) |
| 6 | Immune meal plans | ❌ | ❌ partial | ❌ partial | uses the immunity nutrients (Vitamin C, D, Zinc, E), but still relabels the generic Ch. 5 sample day and attaches nutrients the guide doesn't (e.g. mixed greens for vitamin C); Elderberry missed |
| 7 | Iron deficiency | ✅ | ✅ | ✅ | exact fallback; top 0.294 |
| 8 | Sleep + social | ✅ | ❌ regression | ✅ | correct refusal again; no invented link |
| 9 | Habit + stress | ❌ | ❌ | ❌ | still a false refusal; top chunks 28 (long-term stress management) and 27 both 0.600 |
| 10 | Digital habits | ❌ partial | ❌ partial | ❌ partial | same added explanations of "20-20-20" and "digital sabbaths" |

**Tally:** 1000/200 k=3 gave 5 ✅. 1000/200 k=5 gave 4 ✅. **500/200 k=5 gives 6 ✅.**

Notes:

- The condition held: with smaller chunks, k=5 brought back the chunks that k=3 missed (chunk 4 for lower back) without the regression seen at 1000/200 with k=5 (row 8).
- Smaller chunks mean k=5 still sends about 2,500 characters of context, less than k=3 at 1000/200 (about 3,000), so the model has less loosely related text to stretch. This is a likely reason row 8 stopped inventing a link.
- Rows 3, 6, 9 and 10 are unchanged in kind: they are generation failures (padding, unsupported claims, false refusal) that no chunk or `k` setting fixed.
- `__main__.py` sets the `-k` option's default to 5 and always passes it, so `search`'s own default (3) has no effect on a plain run. These results were run with `-k 5` explicitly.
- **Note:** after this experiment I changed the app's defaults to match: `chunk_size` 1000 → 500 in `corpus.py` and the `-k` default 3 → 5 in `__main__.py`. A plain `uv run python -m retrieval_app "..."` now runs 500/200 with k=5 (55 chunks).

### Open ideas to test

- ~~k=5 on default settings~~: done above; net regression.
- ~~500/200 with `-k 5`~~: done above; 6/10, best so far.
- A stricter prompt ("respond **only** with the fallback") for question 3.
- A score threshold: decline questions scored 0.128 (car tire) and 0.440 (tea); real matches scored 0.546–0.748.



### My Learning:
1. What an embedding vector is
An embedding model turns a piece of text into a list of numbers that represents its meaning. With text-embedding-3-small, every text, whether one word or a 1000-character chunk, becomes exactly 1536 numbers:
"Lower back pain affects approximately 80%..."  →  [0.031, -0.017, 0.044, ..., 0.008]
                                                     └──────── 1536 numbers ────────┘
Each number is like a coordinate. Together they place the text at a point in a 1536-dimensional "meaning space", where texts about similar things land near each other. 

───────────────────────────────────────────────────────────

2.  How does cosine_similarity work?


The idea: compare directions, not lengths

Think of each vector as an arrow from the origin. Cosine similarity asks one question: do these two arrows point the same way?

- Same direction → 1.0 (very similar meaning)
- At right angles → 0.0 (unrelated)
- Opposite directions → −1.0 (opposite)

It ignores how long the arrows are and only looks at the angle between them.

In 2D, where you can picture it

        ↑ y
        │   b (2, 2)
        │  ↗
        │ ↗  a (3, 1)
        │↗ ⟋
        └──────────→ x

a and b point in fairly similar directions, so the angle between them is small and the cosine is close to 1. If b pointed straight up, (0, 2), the angle would be bigger and the cosine lower.

Embeddings work the same way, just with 1536 axes instead of 2. You can't picture it, but the maths is identical.
