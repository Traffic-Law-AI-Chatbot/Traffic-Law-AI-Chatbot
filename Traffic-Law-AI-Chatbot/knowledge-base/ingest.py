"""
Sri Lanka Traffic Law AI Chatbot - Knowledge Base Ingestion Script
Processes extracted legal documents and structured catalogs, splits into chunks,
and indexes into ChromaDB vector store.
"""

import os
import json
import logging
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("ingest")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXTRACTED_DIR = os.path.join(BASE_DIR, "extracted-text")
PROCESSED_DIR = os.path.join(BASE_DIR, "processed-data")
CHROMA_DB_DIR = os.path.join(BASE_DIR, "chroma_db")
CATALOG_PATH = os.path.join(PROCESSED_DIR, "traffic_laws_catalog.json")
MANIFEST_PATH = os.path.join(PROCESSED_DIR, "indexed_manifest.json")


def load_catalog() -> List[Dict[str, Any]]:
    """Load structured legal catalog."""
    if os.path.exists(CATALOG_PATH):
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def load_extracted_texts() -> List[Dict[str, Any]]:
    """Load extracted text files from extracted-text directory."""
    documents = []
    if not os.path.exists(EXTRACTED_DIR):
        return documents

    for filename in sorted(os.listdir(EXTRACTED_DIR)):
        if filename.endswith(".txt"):
            filepath = os.path.join(EXTRACTED_DIR, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            documents.append({
                "filename": filename,
                "content": content
            })
    return documents


def create_chunks_from_extracted(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Split extracted text into structured chunks by section/topic."""
    chunks = []
    chunk_index = 100

    for doc in extracted_docs:
        filename = doc["filename"]
        content = doc["content"]

        # Split by markdown headers
        sections = content.split("### ")
        header_context = sections[0] if len(sections) > 0 else ""

        # Determine category from header or filename
        category = "General"
        if "traffic_rules" in filename:
            category = "Traffic Rules"
        elif "traffic_violations" in filename:
            category = "Traffic Violations"
        elif "fines_and_penalties" in filename:
            category = "Fines and Penalties"
        elif "road_signs" in filename:
            category = "Road Signs"
        elif "driving_regulations" in filename:
            category = "Driving Regulations"
        elif "frequently_asked_questions" in filename:
            category = "Frequently Asked Questions"

        for sec in sections[1:]:
            lines = sec.strip().split("\n")
            title = lines[0].strip()
            body = "\n".join(lines[1:]).strip()
            if not body:
                continue

            chunk_id = f"CHK-TXT-{chunk_index}"
            chunk_index += 1

            # Extract section reference if present
            section_ref = "Motor Traffic Act"
            if "Section " in title:
                parts = title.split(":")
                section_ref = parts[0].strip()

            chunks.append({
                "chunk_id": chunk_id,
                "title": title,
                "text": f"[{category}] {title}\n{body}",
                "category": category,
                "section": section_ref,
                "act": "Motor Traffic Act (Chapter 203)",
                "gazette": "Gazette No. 2352/29 (2023)",
                "source": filename,
                "verified": True
            })

    return chunks


def build_all_chunks() -> List[Dict[str, Any]]:
    """Combine catalog items and extracted text chunks."""
    all_chunks = []

    # 1. Add catalog items (high-priority verified structured data)
    catalog = load_catalog()
    for item in catalog:
        text_content = (
            f"Category: {item.get('category')}\n"
            f"Title: {item.get('title')}\n"
            f"Legal Section: {item.get('section')} of {item.get('act')}\n"
            f"Gazette Notification: {item.get('gazette')}\n"
            f"Fine Type: {item.get('fine_type')}\n"
            f"Fine Amount: {item.get('fine_range')}\n"
            f"Summary: {item.get('summary')}\n"
            f"Keywords: {', '.join(item.get('keywords', []))}\n"
            f"Sinhala Terms: {', '.join(item.get('sinhala_keywords', []))}"
        )
        all_chunks.append({
            "chunk_id": item["id"],
            "title": item["title"],
            "text": text_content,
            "category": item.get("category", "General"),
            "section": item.get("section", "N/A"),
            "act": item.get("act", "Motor Traffic Act"),
            "gazette": item.get("gazette", "Gazette No. 2352/29"),
            "fine_type": item.get("fine_type", "N/A"),
            "fine_amount_lkr": str(item.get("fine_amount_lkr", 0)),
            "fine_range": item.get("fine_range", "N/A"),
            "source": "traffic_laws_catalog.json",
            "verified": item.get("verified", True)
        })


    # 2. Add text chunks, excluding duplicates already covered by catalog
    extracted = load_extracted_texts()
    text_chunks = create_chunks_from_extracted(extracted)

    catalog_ids = {item.get("id") for item in catalog}

    duplicate_mapping = {
        "VIO-002": "LAW-006",
        "VIO-003": "LAW-007",
        "VIO-007": "LAW-013"
    }

    filtered_text_chunks = []

    for chunk in text_chunks:
        title = chunk.get("title", "").strip()

        duplicate_catalog_id = next(
            (
                law_id
                for vio_id, law_id in duplicate_mapping.items()
                if title.startswith(vio_id + ":")
            ),
            None
        )

        if duplicate_catalog_id and duplicate_catalog_id in catalog_ids:
            logger.info(
                f"Skipping duplicate chunk: {title} "
                f"(covered by {duplicate_catalog_id})"
            )
            continue

        filtered_text_chunks.append(chunk)

    all_chunks.extend(filtered_text_chunks)
    return all_chunks




def index_knowledge_base():
    """Index all chunks into ChromaDB."""
    os.makedirs(CHROMA_DB_DIR, exist_ok=True)
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    collection_name = "sri_lanka_traffic_laws"
    # Delete existing collection if exists for clean index
    try:
        client.delete_collection(name=collection_name)
        logger.info(f"Existing collection '{collection_name}' deleted for fresh indexing.")
    except Exception:
        pass

    collection = client.create_collection(
        name=collection_name,
        metadata={"description": "Sri Lanka Traffic Laws, Fines, Violations and Road Signs"}
    )

    chunks = build_all_chunks()
    logger.info(f"Building index with {len(chunks)} knowledge chunks...")

    ids = []
    documents = []
    metadatas = []

    for chunk in chunks:
        ids.append(chunk["chunk_id"])
        documents.append(chunk["text"])
        metadatas.append({
            "category": chunk.get("category", "General"),
            "section": chunk.get("section", "N/A"),
            "act": chunk.get("act", "Motor Traffic Act"),
            "gazette": chunk.get("gazette", "Gazette No. 2352/29"),
            "title": chunk.get("title", "Traffic Regulation"),
            "source": chunk.get("source", "knowledge_base"),
            "verified": str(chunk.get("verified", True)),
            "fine_range": str(chunk.get("fine_range", "N/A"))
        })

    # Batch add
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )

    # Save manifest
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "total_chunks": len(chunks),
            "collection_name": collection_name,
            "chunks": chunks
        }, f, indent=2, ensure_ascii=False)

    logger.info(f"Knowledge base successfully indexed into ChromaDB! Total chunks: {len(chunks)}")
    return len(chunks)


if __name__ == "__main__":
    count = index_knowledge_base()
    print(f"Indexing complete: {count} chunks added.")
