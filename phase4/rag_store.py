import os
import re
import shutil
from typing import cast
from dotenv import load_dotenv
import chromadb
from chromadb.api.types import Embeddable, EmbeddingFunction
from chromadb.utils import embedding_functions
from pypdf import PdfReader

# Anchor everything to this file's directory so the script behaves the same
# regardless of which directory it is launched from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"))

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_BASE = os.getenv("OPENAI_API_BASE")

SOP_DIR = os.path.join(BASE_DIR, "data", "trade_sops")
VECTORSTORE_DIR = os.path.join(BASE_DIR, "data", "vectorstore")

# Embeddings are capped at 8191 tokens, and whole-document vectors retrieve
# poorly, so split each SOP into overlapping chunks.
CHUNK_SIZE = 1500
CHUNK_OVERLAP = 200

# Initialize Chroma DB
chroma_client = chromadb.PersistentClient(path=VECTORSTORE_DIR)

# Chroma types its embedding functions as EmbeddingFunction[Documents], but the
# collection API asks for the wider EmbeddingFunction[Embeddable]. The parameter
# is contravariant, so the two do not line up even though text embedding is
# exactly what this collection uses. Cast to satisfy the checker.
openai_ef = cast(
    EmbeddingFunction[Embeddable],
    embedding_functions.OpenAIEmbeddingFunction(
        api_key=OPENAI_API_KEY,
        api_base=OPENAI_API_BASE,
        model_name="text-embedding-3-small"
    )
)

collection = chroma_client.get_or_create_collection(
    name="trade_sops",
    embedding_function=openai_ef
)


def chunk_text(text: str) -> list[str]:
    """Split text into overlapping chunks so retrieval returns passages, not whole files."""
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start + CHUNK_SIZE])
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def read_document(path: str) -> str:
    """Read an SOP as text.

    Some SOPs in this folder are plain text saved with a .pdf extension, so
    sniff the PDF magic bytes rather than trusting the extension.
    """
    with open(path, "rb") as f:
        is_pdf = f.read(5) == b"%PDF-"

    if is_pdf:
        reader = PdfReader(path)
        return "\n".join((page.extract_text() or "") for page in reader.pages)

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _sanitize_filename(name: str) -> str:
    base, ext = os.path.splitext(os.path.basename(name or "document"))
    safe_base = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._") or "document"
    return f"{safe_base}{ext.lower()}"


def _index_text_document(file_name: str, text: str) -> int:
    if not text.strip():
        raise ValueError("No selectable text found in document.")

    chunks = chunk_text(text)
    collection.upsert(
        documents=chunks,
        metadatas=[{"filename": file_name, "chunk": i} for i in range(len(chunks))],
        ids=[f"{file_name}::chunk{i}" for i in range(len(chunks))],
    )
    return len(chunks)


def upload_document_to_store(file_path: str, destination_name: str | None = None) -> dict:
    """Save a document into the SOP folder and index it in the vector store."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    os.makedirs(SOP_DIR, exist_ok=True)
    destination_name = _sanitize_filename(destination_name or os.path.basename(file_path))
    destination_path = os.path.join(SOP_DIR, destination_name)

    shutil.copyfile(file_path, destination_path)

    text = read_document(destination_path)
    indexed_chunks = _index_text_document(destination_name, text)

    return {
        "filename": destination_name,
        "path": destination_path,
        "indexed_chunks": indexed_chunks,
        "collection_count": collection.count(),
    }


def build_vector_db():
    """Index every SOP in SOP_DIR into the vector store. Safe to re-run."""
    if not os.path.isdir(SOP_DIR):
        raise FileNotFoundError(
            f"SOP directory not found: {SOP_DIR}. Create it and add your SOP PDFs."
        )

    supported = (".pdf", ".txt", ".md")
    files = sorted(f for f in os.listdir(SOP_DIR) if f.lower().endswith(supported))
    if not files:
        print(f"No SOP documents found in {SOP_DIR} - nothing to index.")
        return 0

    indexed = 0
    for fname in files:
        # One unreadable file should not abort the whole build
        try:
            text = read_document(os.path.join(SOP_DIR, fname))
        except Exception as e:
            print(f"Skipping {fname}: could not read it ({type(e).__name__}: {e}).")
            continue

        try:
            indexed += _index_text_document(fname, text)
            print(f"Indexed {fname} ({len(chunk_text(text))} chunks)")
        except ValueError as e:
            print(f"Skipping {fname}: {e}")

    print(f"Done. {indexed} chunks added (collection total: {collection.count()}).")
    return indexed


def search_sops(query: str, top_k=3):
    """Retrieve the most relevant SOP passages.

    Chroma nests results one level per query; flatten to a single list so
    callers can join the documents directly.
    """
    results = collection.query(query_texts=[query], n_results=top_k)

    def first(key):
        value = results.get(key) or [[]]
        return value[0] if value else []

    return {
        "documents": first("documents"),
        "metadatas": first("metadatas"),
        "distances": first("distances"),
    }


if __name__ == "__main__":
    build_vector_db()
