
from app.config import (
    CHUNK_SIZE,
    CHUNK_OVERLAP
)


def split_into_chunks(
    text,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):

    if chunk_size <= 0:
        raise ValueError(
            "Chunk size must be positive"
        )

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Invalid chunk overlap"
        )

    words = text.split()

    if not words:
        return []

    chunks = []

    step = chunk_size - overlap

    for start in range(0, len(words), step):

        end = start + chunk_size

        chunk_words = words[start:end]

        chunks.append({
            "chunk_number": len(chunks) + 1,
            "text": " ".join(chunk_words),
            "word_count": len(chunk_words)
        })

        if end >= len(words):
            break

    return chunks
