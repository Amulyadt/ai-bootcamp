"""Stage 1 and 2: load the source text, and split it into chunks.

YOUR CODE GOES HERE. Both functions below raise NotImplementedError.
You saw working versions of both in Session 2's `aimakerspace/text_utils.py`:
read it, understand it, then write your own. Copying it verbatim is allowed;
not being able to explain it is not.

Neither function knows or cares what your corpus is about. That is the point:
swap the .txt in data/ and nothing in this file should need to change.
"""

from pathlib import Path


def load_corpus(path: Path) -> str:
    """Read a .txt file and return its entire contents as one string.

    Args:
        path: the .txt file to read, whichever corpus the app was pointed at.

    Returns:
        The whole file as a single string.

    Hint: this is three lines. `open()`, or `Path.read_text()`. Mind the
    encoding: read it as utf-8, and your own corpus may need you to mean it.
    # Example (shipped guide):
    #   path   = Path("data/HealthWellnessGuide.txt")
    #   result = "The Personal Wellness Guide\n\nIntroduction: ..."   # str
    #   len(result) = 16206 characters
    """
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def split_corpus(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> list[str]:
    """Split one long string into a list of overlapping chunks.

    Args:
        text: the whole corpus, from load_corpus().
        chunk_size: how many characters in each chunk.
        chunk_overlap: how many characters each chunk repeats from the last one.

    Returns:
        A list of strings.

    Your check, for any corpus: a loop stepping by (chunk_size - chunk_overlap)
    over N characters produces ceil(N / (chunk_size - chunk_overlap)) chunks.
    The app prints both numbers, so you can verify the count without being told
    the answer. The shipped guide is 16,206 characters, which is 21 chunks on
    the defaults above.

    Hint: a range() that steps by (chunk_size - chunk_overlap), slicing as it
    goes. Why does the step subtract the overlap rather than add it?
    # Example (defaults: chunk_size=1000, chunk_overlap=200):
    #   len(text) = 16206
    #   step      = 1000 - 200 = 800
    #   range(0, 16206, 800) -> i = 0, 800, 1600, ..., 16000   (21 values)
    #
    #   chunk 0  = text[0:1000]
    #   chunk 1  = text[800:1800]      <- chars 800-999 repeated (the overlap)
    #   chunk 20 = text[16000:17000]   <- only 206 chars; slicing past the end is safe
    #
    #   result = ["The Personal Wellness Guide...", "...", ...]   # 21 strings
    """
    step = chunk_size - chunk_overlap
    chunks_list = []
    for i in range(0, len(text), step):
        chunks_list.append(text[i: i+chunk_size])

    return chunks_list
