from app.models import Chunk
from app.services.ingestion import split
from app.services.retrieval import bm25, find, spread


def test_split_overlaps_and_covers_everything():
    text = " ".join(f"word{i}" for i in range(1000))
    parts = split(text)
    assert len(parts) > 1 and all(len(p) <= 1500 for p in parts)
    assert parts[0].startswith("word0") and parts[-1].endswith("word999")


def test_upload_then_ask(alice, document):
    assert alice.get(f"/documents/{document}").json()["status"] == "ready"
    res = alice.post(f"/chat/{document}", json={"question": "What is merge sort?"})
    assert res.status_code == 200 and res.json()["pages"] == [1]


def test_rejects_non_pdf(alice):
    assert alice.post("/documents", files={"file": ("a.pdf", b"hello", "application/pdf")}).status_code == 415


def test_short_document_is_returned_whole():
    class ShortDocument:
        chunks = [Chunk(page=1, text="Alpha explains recursion."),
                  Chunk(page=2, text="Beta explains base cases.")]

    assert find(ShortDocument(), "What does Alpha explain?") == ShortDocument.chunks


def test_bm25_ranks_keyword_matches():
    chunks = [Chunk(page=1, text="The rain cloud is grey."),
              Chunk(page=2, text="Merge sort divides and combines sorted lists."),
              Chunk(page=3, text="Merge sort complexity is n log n.")]

    result = bm25(chunks, "merge sort complexity", 2)
    assert [chunk.page for chunk in result] == [2, 3]


def test_bm25_uses_even_spacing_when_nothing_matches():
    chunks = [Chunk(page=i, text=f"Page {i} content.") for i in range(1, 11)]
    result = bm25(chunks, "quantum archaeology", 4)
    assert len(result) == 4
    assert [chunk.page for chunk in result] == [1, 4, 7, 10]


def test_spread_is_plain_evenly_spaced():
    chunks = [Chunk(page=i, text=str(i)) for i in range(1, 11)]
    assert [chunk.page for chunk in spread(chunks, 3)] == [1, 5, 10]


def test_generic_prompts_use_even_spacing():
    chunks = [Chunk(page=i, text=f"Page {i} key point example simply viva.") for i in range(1, 11)]
    for prompt in ("Give an example", "Explain this simply", "Summarise the key points", "What might be asked in a viva?"):
        result = bm25(chunks, prompt, 4)
        assert [chunk.page for chunk in result] == [1, 4, 7, 10]
