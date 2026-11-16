"""Stage 3 and 4: embed the chunks, store them, and search them.

YOUR CODE GOES HERE. `Hit` and the OpenAI client are written for you, because
plumbing is not the lesson. `embed_texts`, `cosine_similarity`, `build_index`
and `search` are the lesson.
"""

from dataclasses import dataclass

import numpy as np
from openai import OpenAI

EMBEDDING_MODEL = "text-embedding-3-small"

_cached: OpenAI | None = None


def client() -> OpenAI:
    """The OpenAI client, built on first use and reused after that.

    It is built lazily, not at import time, so that .env has already been
    loaded by the time it looks for OPENAI_API_KEY.
    """
    global _cached
    if _cached is None:
        _cached = OpenAI()
    return _cached


@dataclass
class Hit:
    """One retrieved chunk, and everything you need to cite it.

    `chunk_id` is what makes an answer traceable: when an answer is wrong in
    Week 4, this is how you find out which chunk caused it. Keep it.
    """

    chunk_id: int
    text: str
    score: float

    def citation(self) -> str:
        """A short, human-readable label for this chunk. Printed under answers."""
        preview = " ".join(self.text.split())[:60]
        return f"[chunk {self.chunk_id}] {preview}... (score {self.score:.3f})"


def embed_texts(texts: list[str]) -> np.ndarray:
    """Turn a list of strings into a matrix of embedding vectors.

    Args:
        texts: the strings to embed. One API call can take many at once —
            do NOT loop and call once per chunk.

    Returns:
        An array of shape (len(texts), 1536), one row per input string,
        in the same order as `texts`.

    Hint: `client().embeddings.create(input=texts, model=EMBEDDING_MODEL)`.
    The response has a `.data` list; each item has an `.embedding`. Wrap the
    result in np.array(). Print `response.usage` once — knowing what a corpus
    costs to embed is the number that decides architecture at scale.
    # Example: texts = ["hello", "world"]
    #   response.data    = [Embedding(embedding=[0.012, -0.034, ...]),   # 1536 floats
    #                       Embedding(embedding=[-0.008, 0.022, ...])]
    #   response.usage   = Usage(prompt_tokens=2, total_tokens=2)
    #   vector           = [[0.012, -0.034, ...], [-0.008, 0.022, ...]]   # list of lists
    #   np.array(vector).shape = (2, 1536)
    #
    # Whole guide: 21 chunks -> shape (21, 1536), ~4467 tokens, ONE API call.
    """
    response  = client().embeddings.create(input=texts, model=EMBEDDING_MODEL)
    vector = []
    for i in response.data:
        vector.append(i.embedding)
    print(response.usage)
    return np.array(vector)



def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """How similar are two vectors? 1.0 is identical, 0.0 is unrelated.

    Hint: the dot product, divided by the product of the two norms.
    NumPy has `np.dot` and `np.linalg.norm`.

    """
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def build_index(chunks: list[str]) -> np.ndarray:
    """Embed every chunk once, and return the matrix to search against.

    Args:
        chunks: from corpus.split_corpus().

    Returns:
        The embedding matrix. Row i corresponds to chunks[i] — that
        correspondence is the only thing holding your citations together,
        so do not sort or filter one without the other.

    Hint: this is mostly a call to embed_texts(). Notice that it happens once
    per process, and that a fresh process has no memory of the last one.
    """
    return embed_texts(chunks)

def search(query: str, chunks: list[str], matrix: np.ndarray, k: int = 3) -> list[Hit]:
    """Find the k chunks most similar to the query.

    Args:
        query: the user's question, as typed.
        chunks: the chunk texts.
        matrix: the embedding matrix from build_index().
        k: how many hits to return.

    Returns:
        Up to k Hits, most similar first.

    Hints:
      - Embed the query with the SAME model you built the index with. A query
        embedded by a different model is not comparable, and the failure is
        silent — you get plausible-looking nonsense, not an error.
      - Score the query against every row, then sort.
      - Read the signature again: it says "up to k". Nothing here forces you to
        return exactly k. That freedom is the whole of Step 4's threshold option.
    # Example: query = "What exercises help with lower back pain?", k = 3
    #
    #   embed_query = embed_texts([query])[0]
    #       [query] -> one-item list -> result shape (1, 1536)
    #       [0]     -> the single row -> shape (1536,), ~8 tokens
    #
    #   scores = [(0, 0.21), (1, 0.38), (2, 0.29), (3, 0.33), (4, 0.61), ...]
    #       one (chunk position, similarity) pair per row of matrix - 21 pairs
    #       the position is kept so we still know which chunk it was after sorting
    #
    #   ranked = [(4, 0.61), (5, 0.49), (1, 0.38)]
    #       sorted by pair[1] (the score), highest first, then sliced to [:k]
    #
    #   loop, first pass: x = 4, y = 0.61
    #       chunks[x]      -> "...Lower back pain affects millions..."  (str)  <- used
    #       matrix[x]      -> chunk 4's vector, 1536 floats             (not text)
    #       embed_query[x] -> one float from the QUESTION's vector       (unrelated)
    #
    #   hits = [Hit(chunk_id=4, text="...Lower back pain...", score=0.61),
    #           Hit(chunk_id=5, text="...",                    score=0.49),
    #           Hit(chunk_id=1, text="...",                    score=0.38)]
    """
    embed_query = embed_texts([query])[0]
    scores = []
    for index in range(len(matrix)):
        scores.append((index, cosine_similarity(matrix[index], embed_query)))
    ranked = sorted(scores, key=lambda pair: pair[1], reverse=True)[:k]
    hits = []
    for x, y in ranked:
        hits.append(Hit(chunk_id=x, text=chunks[x], score=y))
    return hits

