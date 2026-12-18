"""Models and the course proxy - the parts that don't change.  ✅ GIVEN.

Same proxy as Sessions 7-8:

  - COACH  (``gpt-5.6-sol``)          - answers the member.
  - JUDGE  (``gpt-6.1-terra``)        - the model DeepEval uses to grade.
  - EMBED  (``text-embedding-3-small``) - the dense index and the store.

Deep Agents / DeepEval default to other providers, so we pin OpenAI explicitly.
You should not need to edit this file.
"""

from __future__ import annotations

from deepeval.models import OpenAIModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

COACH_MODEL = "gpt-5.6-sol"
JUDGE_MODEL = "gpt-6.1-terra"   # gpt-5-mini was shut down on Dec 11
EMBED_MODEL = "text-embedding-3-small"


def coach_model() -> ChatOpenAI:
    """The model the coach answers with."""
    return ChatOpenAI(model=COACH_MODEL, use_responses_api=True)


def judge_model() -> OpenAIModel:
    """The judge model DeepEval scores with.

    Returned as an ``OpenAIModel`` rather than a name string: given a string,
    DeepEval sets temperature=0, which Terra rejects, so pin temperature=1.
    """
    return OpenAIModel(model=JUDGE_MODEL, temperature=1)


def embedder() -> OpenAIEmbeddings:
    """The embedding model behind the dense retriever."""
    return OpenAIEmbeddings(model=EMBED_MODEL)
