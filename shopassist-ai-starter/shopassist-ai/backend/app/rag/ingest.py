from pathlib import Path
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import POLICY_DIR
from app.rag.retriever import get_vector_store

def ingest():
    # Read all .txt policy files and split them into retrievable chunks.
    documents = []
    for path in Path(POLICY_DIR).glob("*.txt"):
        text = path.read_text(encoding="utf-8")
        documents.append(Document(
            page_content=text,
            metadata={"source": path.name}
        ))

    if not documents:
        raise RuntimeError(f"No policy .txt files found in {POLICY_DIR}")

    splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)
    chunks = splitter.split_documents(documents)
    get_vector_store().add_documents(chunks)
    print(f"Ingested {len(chunks)} policy chunks.")

if __name__ == "__main__":
    ingest()
