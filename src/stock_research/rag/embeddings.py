
from sentence_transformers import SentenceTransformer


# Select the local embedding model.
MODEL_NAME = "BAAI/bge-small-en-v1.5"

# Keep the model unloaded until embeddings are requested.
embedding_model = None


def load_embedding_model():
    """
    Load the embedding model once and reuse it.
    """

    global embedding_model

    if embedding_model is None:
        print("Loading BGE embedding model...")

        embedding_model = SentenceTransformer(
            MODEL_NAME,
            device="cpu",
        )

        print("Embedding model loaded successfully.")

    return embedding_model


def embed_documents(
    texts: list[str],
) -> list[list[float]]:
    """
    Convert document chunks into normalized embeddings.

    Document text does not require the query instruction prefix.
    """

    model = load_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    return embeddings.tolist()


def embed_query(
    query: str,
) -> list[float]:
    """
    Convert a user question into an embedding.

    BGE uses an instruction prefix for retrieval queries.
    """

    model = load_embedding_model()

    query_with_instruction = (
        "Represent this sentence for searching relevant passages: "
        + query
    )

    embedding = model.encode(
        query_with_instruction,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    return embedding.tolist()
