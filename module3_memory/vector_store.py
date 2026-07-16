import chromadb
from sentence_transformers import SentenceTransformer
from config import CHROMA_PERSIST_PATH, CHROMA_COLLECTION_NAME, setup_logging

logger = setup_logging("memory.vector_store")

# Load the mathematical embedding model (downloads on first run, ~30 seconds)
logger.info("Loading Multilingual-E5 Embedding Engine...")
EMBED_MODEL = SentenceTransformer("intfloat/multilingual-e5-base")

# Setup persistent ChromaDB. Data saves to disk!
chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_PATH)
collection = chroma_client.get_or_create_collection(
    name=CHROMA_COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)

def create_embedding(text: str) -> list[float]:
    return EMBED_MODEL.encode("passage: " + text).tolist()

def create_embeddings_batch(texts: list[str]) -> list[list[float]]:
    """Batch-encode multiple texts at once — much faster than one-at-a-time."""
    prefixed = ["passage: " + t for t in texts]
    return EMBED_MODEL.encode(prefixed).tolist()

def save_chunk_to_db(chunk) -> None:
    """Inserts a single contract chunk into ChromaDB."""
    collection.upsert(
        ids=[chunk.chunk_id],
        documents=[chunk.text],
        embeddings=[create_embedding(chunk.text)],
        metadatas=[{
            "field_name": chunk.field_name,
            "source_document": chunk.source_document,
            "filename": chunk.filename,
            "raw_clause_text": str(chunk.raw_clause_text)
        }]
    )

def save_all_chunks(chunks: list) -> None:
    """Batch-inserts all chunks into ChromaDB in a single operation."""
    if not chunks:
        logger.warning("No chunks to save.")
        return
    
    logger.info(f"Writing {len(chunks)} searchable clauses to storage...")
    
    ids = [c.chunk_id for c in chunks]
    documents = [c.text for c in chunks]
    embeddings = create_embeddings_batch(documents)
    metadatas = [{
        "field_name": c.field_name,
        "source_document": c.source_document,
        "filename": c.filename,
        "raw_clause_text": str(c.raw_clause_text)
    } for c in chunks]
    
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )
    
    logger.info(f"Complete. Database now has {collection.count()} items total.")


def list_documents() -> list[dict]:
    """Returns a summary of all unique documents currently stored in the database."""
    all_data = collection.get(include=["metadatas"])
    if not all_data or not all_data["metadatas"]:
        return []
    
    doc_map = {}
    for meta in all_data["metadatas"]:
        fname = meta.get("filename", "unknown")
        if fname not in doc_map:
            doc_map[fname] = {
                "filename": fname,
                "source_document": meta.get("source_document", ""),
                "chunk_count": 0,
                "fields": set()
            }
        doc_map[fname]["chunk_count"] += 1
        doc_map[fname]["fields"].add(meta.get("field_name", ""))
    
    # Convert sets to lists for JSON serialization
    for doc in doc_map.values():
        doc["fields"] = sorted(doc["fields"])
    
    return list(doc_map.values())


def delete_document(filename: str) -> int:
    """Deletes all chunks belonging to a specific document from the database.
    Returns the number of chunks deleted.
    """
    all_data = collection.get(include=["metadatas"])
    if not all_data or not all_data["ids"]:
        return 0
    
    ids_to_delete = [
        id_ for id_, meta in zip(all_data["ids"], all_data["metadatas"])
        if meta.get("filename") == filename
    ]
    
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)
        logger.info(f"Deleted {len(ids_to_delete)} chunks for '{filename}'.")
    
    return len(ids_to_delete)
