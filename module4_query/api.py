from fastapi import FastAPI
from pydantic import BaseModel
from module3_memory.retriever import search_database
from module3_memory.vector_store import list_documents, delete_document, collection
from .classifier import classify_query
from .gap_detector import audit_licensing_gaps
from config import setup_logging

logger = setup_logging("api")

app = FastAPI(title="AdStitch Licensing Intelligence API")

# ── Request Models ──

class QueryInput(BaseModel):
    action_description: str 

class AuditInput(BaseModel):
    actions: list[str]

class DeleteInput(BaseModel):
    filename: str

# ── Endpoints ──

@app.get("/health")
def check_status():
    return {
        "status": "operational",
        "message": "AdStitch AI Engine is ready.",
        "documents_in_db": collection.count()
    }

@app.post("/query")
def run_query(payload: QueryInput):
    search_matches = search_database(payload.action_description, top_k=3)
    status, final_matches, reasoning = classify_query(payload.action_description, search_matches)
    
    return {
        "searched_action": payload.action_description,
        "verdict": status,
        "reasoning": reasoning,
        "citations": [
            {
                "field": m.field_name,
                "contract_document": m.filename,
                "confidence_match": m.similarity_score,
                "raw_legal_quote": m.raw_clause_text
            } for m in final_matches
        ]
    }

@app.post("/audit-gaps")
def run_audit(payload: AuditInput):
    return audit_licensing_gaps(payload.actions)

# ── Document Management ──

@app.get("/documents")
def get_documents():
    """Lists all documents currently indexed in the vector database."""
    docs = list_documents()
    return {
        "total_documents": len(docs),
        "documents": docs
    }

@app.delete("/documents")
def remove_document(payload: DeleteInput):
    """Deletes all chunks for a specific document from the database."""
    deleted_count = delete_document(payload.filename)
    if deleted_count == 0:
        return {"status": "not_found", "message": f"No document named '{payload.filename}' was found."}
    return {
        "status": "deleted",
        "filename": payload.filename,
        "chunks_removed": deleted_count,
        "remaining_items": collection.count()
    }
