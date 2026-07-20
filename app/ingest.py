from __future__ import annotations

import logging
from pathlib import Path

import fitz  # PyMuPDF
from llama_index.core import Document, SimpleDirectoryReader, VectorStoreIndex

from app.config import config
from app.services.llm import configure_models

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _load_pdf_with_pymupdf(file_path: Path) -> list[Document]:
    """Extract text from a PDF using PyMuPDF, which handles complex fonts better than pypdf."""
    documents = []
    with fitz.open(str(file_path)) as pdf:
        full_text = ""
        for page in pdf:
            full_text += page.get_text()

    if full_text.strip():
        documents.append(
            Document(
                text=full_text,
                metadata={"file_name": file_path.name},
            )
        )
    return documents


def build_index() -> None:
    configure_models()

    data_path = Path(config.data_dir)
    storage_path = Path(config.storage_dir)
    storage_path.mkdir(parents=True, exist_ok=True)

    documents = []
    for pdf_file in data_path.glob("*.pdf"):
        documents.extend(_load_pdf_with_pymupdf(pdf_file))

    # Load any non-PDF files normally (txt, docx, etc.)
    other_files = [f for f in data_path.iterdir() if f.is_file() and f.suffix.lower() != ".pdf"]
    if other_files:
        documents.extend(SimpleDirectoryReader(input_files=other_files).load_data())

    if not documents:
        raise RuntimeError(
            f"No documents found in '{data_path}'. "
            f"Add at least one file before running ingestion."
        )

    for document in documents:
        file_name = document.metadata.get("file_name", "unknown")
        document.metadata["source_type"] = Path(file_name).suffix.lower()
        document.metadata["collection"] = "neom_knowledge"

    index = VectorStoreIndex.from_documents(documents, show_progress=True)
    index.storage_context.persist(persist_dir=str(storage_path))

    logger.info("Indexed %d document(s) into %s.", len(documents), storage_path)
    print(f"Indexed {len(documents)} document(s) into {storage_path}.")


if __name__ == "__main__":
    build_index()