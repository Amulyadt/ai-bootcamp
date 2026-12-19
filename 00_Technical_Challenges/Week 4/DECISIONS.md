# Decisions

One row, one decision. Week 1 was retrieval by hand; Week 2 was the agent and its
boundary; Week 3 was the harness. This week is **retrieval as a measured choice** -
you built more than one retriever and let an eval pick between them. By Week 5 this
file explains the decisions you made across the whole bootcamp.

## Which retriever, and why

**What I shipped**

I selected the rerank retriever for the Pocket Wellness Coach, combining hybrid retrieval with cross-encoder reranking to prioritize context that is most relevant to the user's question.

**The number behind it**

Query types where the winner pulled ahead: None conclusively. Exact-keyword queries (TDEE), semantic queries (hydration), and near-duplicate queries (beginner versus advanced workouts) did not establish a clear advantage for rerank over dense. All four retrievers achieved 100% recall@5, and the contextual relevancy difference was within observed judge variability.

Measured results (Dec 19, 2026). `k=5` throughout. Recall uses the 9 non-`red_flag`
cases. The judge is `gpt-6.1-terra` via DeepEval `ContextualRelevancyMetric`.

| Retriever | recall@5 (`compare`) | contextual relevancy (`eval`) |
| --- | :---: | :---: |
| dense  | 100% | 0.37 |
| bm25   | 100% | 0.31 |
| hybrid | 100% | 0.32 |
| rerank | 100% | 0.38 |

Commands: `uv run python -m coach_retrieval compare` and
`uv run python -m coach_retrieval eval --retriever <name>`. A second dense run
scored 0.38, so relevancy varies by about ±0.01 between runs.

All four retrievers achieved 100% recall@5, indicating that at least one expected source was retrieved for every eligible evaluation case. Rerank achieved the highest contextual relevancy score in the initial comparison, making it my selected retriever.

Cross-encoder reranking is particularly useful for distinguishing between similar passages, such as beginner and advanced exercise recommendations. However, a second dense evaluation also scored 0.38, suggesting that the observed advantage may be within judge variability. A larger evaluation dataset and query-level analysis are needed to establish a meaningful improvement.

Query-level evidence (rerank, "a gentle knee-friendly workout to start with"): cross-encoder scores were
`exercise_beginner#0` 0.64, `exercise_beginner#1` 0.342, `exercise_advanced#2` 0.049. BM25 with the
fixed tokenizer also ranks the beginner guide first on this query.

**What would change my mind**

I would switch to dense retrieval if repeated evaluations on a larger dataset showed comparable contextual relevancy with lower latency. The additional computational cost of reranking should be justified by a consistent, measurable improvement in retrieval quality.

## The improvement

Comparison with the dense baseline: Before the tokenization fix, BM25 achieved 89% recall@5 (8/9), compared with dense's 100% (9/9). After the fix, BM25 improved by 11 percentage points to 100%, matching the dense baseline without outperforming it.

## The call: Improve BM25 tokenization

I replaced whitespace-based tokenization with a shared regex-based tokenizer that normalizes case and removes punctuation from both corpus text and queries. This addressed the observed TDEE retrieval failure caused by treating tdee? and tdee as different tokens.

After the change, BM25 achieved 100% recall@5 (9/9 cases). Before the change, BM25 scored 89% recall@5 (8/9). I measured this by re-running the old `.lower().split()` tokenizer over the same eval set. Recall is the appropriate metric because the coach must first retrieve the correct source before it can generate a grounded answer.

| BM25 tokenizer | recall@1 | recall@3 | recall@5 |
| --- | :---: | :---: | :---: |
| before (`.lower().split()`) | 67% | 89% | 89% |
| after (shared regex `tokenize`) | 100% | 100% | 100% |

Queries that changed (rank of the first relevant chunk, before -> after):
`what is TDEE?` 12 -> 1, `a gentle knee-friendly workout to start with` 2 -> 1,
`how much water should I drink each day?` 2 -> 1. The other 6 were unchanged.
Recall makes no judge calls, so these numbers are exact and repeatable.

## Changes to provided files

- `coach_retrieval/__main__.py` line 61: `ask` now prints `.text` instead of
  `.content`. The coach model uses the Responses API, so `.content` is a list of
  blocks, including an encrypted reasoning block, not the answer string.
- `coach_retrieval/models.py`: `judge_model()` returns
  `OpenAIModel("gpt-6.1-terra", temperature=1)` instead of the string `"gpt-5-mini"`.
  `gpt-5-mini` was shut down on Dec 11, and Terra rejects DeepEval's default temperature of 0.

## Diagram

```mermaid
flowchart TD
    A[User Question] --> B[Coach Agent]

    P[System Prompt - Grounding and Safety Rules] -.-> B

    B -->|Tool Call| C[search_wellness Tool]

    CORPUS[(Corpus - 14 Chunks)]
    CORPUS -->|Indexed Once at Build Time| D[Dense Retrieval]
    CORPUS -->|Indexed Once at Build Time| E[BM25 Retrieval]

    T[Improvement: Shared Regex Tokenizer] --> E

    C --> D
    C --> E

    D --> F[Hybrid Retrieval - RRF]
    E --> F

    F --> G[Candidate Pool - Up to 20, Actual 14]
    G --> H[Cross-Encoder Reranker]
    H --> I[Top 5 Retrieved Passages]

    I -->|Tool Response| B
    B --> K[Grounded Answer]

    B -->|System Prompt Safety Rule| S[Medical Escalation]

    subgraph OFFLINE[Offline Evaluation]
        DATA[(Eval Set - 9 Non-Red-Flag Cases)] --> L[Evaluation]

        L --> M[Recall at 5]
        L --> N[Contextual Relevancy]

        M --> O[Retriever Selection]
        N --> O
    end

    D -.-> L
    E -.-> L
    F -.-> L
    H -.-> L

    O -.->|Selected Rerank Retriever| C

    style T fill:#fff3cd,stroke:#d6a700,color:#333
    style H fill:#dbeafe,stroke:#2563eb,color:#333
    style O fill:#dcfce7,stroke:#16a34a,color:#333
    style S fill:#fee2e2,stroke:#dc2626,color:#333
```
