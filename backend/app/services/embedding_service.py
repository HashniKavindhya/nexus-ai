
from functools import lru_cache

from sentence_transformers import (
    SentenceTransformer
)

from app.config import (
    EMBEDDING_MODEL,
    EMBEDDING_BATCH_SIZE
)


@lru_cache(maxsize=1)
def get_embedding_model():

    return SentenceTransformer(
        EMBEDDING_MODEL,
        device="cpu"
    )


def generate_embeddings(texts):

    if not texts:
        return []

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=EMBEDDING_BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    return embeddings.tolist()


def generate_query_embedding(question):

    return generate_embeddings(
        [question]
    )[0]
