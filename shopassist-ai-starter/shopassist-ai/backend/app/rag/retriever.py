from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from app.config import CHROMA_DIR

# Embeddings run locally; the first run downloads the model weights.
_embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
)

def get_vector_store():
    return Chroma(
        collection_name="shopassist_policies",
        persist_directory=CHROMA_DIR,
        embedding_function=_embeddings
    )

def search_policy(query: str) -> str:
    store = get_vector_store()
    docs = store.similarity_search(query, k=3)
    if not docs:
        return "No matching policy passages were found. Do not guess policy details."
    return "\n\n".join(
        f"Source: {doc.metadata.get('source', 'policy')}\n{doc.page_content}"
        for doc in docs
    )
