from app.services.chunking_service import (
    split_into_chunks
)


def test_empty_text():

    assert split_into_chunks("") == []


def test_single_chunk():

    chunks = split_into_chunks(
        "Artificial intelligence is useful",
        chunk_size=10,
        overlap=2
    )

    assert len(chunks) == 1


def test_multiple_chunks():

    text = " ".join(
        str(i) for i in range(100)
    )

    chunks = split_into_chunks(
        text,
        chunk_size=20,
        overlap=5
    )

    assert len(chunks) > 1

    assert all(
        chunk["word_count"] <= 20
        for chunk in chunks
    )