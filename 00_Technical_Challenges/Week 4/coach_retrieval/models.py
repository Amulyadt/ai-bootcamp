"""Models and the course proxy - the parts that don't change.  ✅ GIVEN.

Same proxy as Sessions 7-8:

  - COACH  (``gpt-5.6-sol``)          - answers the member.
  - JUDGE  (``gpt-6.1-terra``)        - the cheaper model DeepEval uses to grade.
  - EMBED  (``text-embedding-3-small``) - the dense index and the store.

Deep Agents / DeepEval default to other providers, so we pin OpenAI explicitly.
You should not need to edit this file.
"""

from __future__ import annotations

from deepeval.models import OpenAIModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

COACH_MODEL = "gpt-5.6-sol"
JUDGE_MODEL = "gpt-6.1-terra"  # was gpt-5-mini (deprecated)
EMBED_MODEL = "text-embedding-3-small"


def coach_model() -> ChatOpenAI:
    """The model the coach answers with."""
    return ChatOpenAI(model=COACH_MODEL, use_responses_api=True)


def judge_model() -> OpenAIModel:
    """The judge DeepEval scores with.

    A bare name string makes DeepEval build its own ``OpenAIModel`` and send
    ``temperature=0``, which Terra rejects. DeepEval's model registry doesn't
    know ``gpt-6.1-terra`` yet, so it assumes temperature is supported; we
    tell it otherwise so no ``temperature`` parameter is sent at all.
    """
    judge = OpenAIModel(model=JUDGE_MODEL)
    judge.model_data.supports_temperature = False
    return judge


def embedder() -> OpenAIEmbeddings:
    """The embedding model behind the dense retriever."""
    return OpenAIEmbeddings(model=EMBED_MODEL)
