from module3_memory.retriever import search_database
from .classifier import classify_query, LicensingStatus
from config import setup_logging

logger = setup_logging("query.gap_detector")

def audit_licensing_gaps(actions: list[str]) -> dict:
    """Audits planned actions to check if agreements exist on file."""
    cleared = []
    restricted = []
    gaps = []

    for action in actions:
        matches = search_database(action)
        status, relevant_matches, reasoning = classify_query(action, matches)
        
        report = {
            "planned_action": action,
            "status": status,
            "reasoning": reasoning,
            "sources": [{"file": m.filename, "clause": m.raw_clause_text[:150] + "..."} for m in relevant_matches]
        }
        
        if status == LicensingStatus.CLEARED: cleared.append(report)
        elif status == LicensingStatus.RESTRICTED: restricted.append(report)
        else: gaps.append(report)

    logger.info(f"Audit complete: {len(cleared)} cleared, {len(restricted)} restricted, {len(gaps)} gaps")
    
    return {
        "metrics": {
            "total_audited": len(actions),
            "cleared_actions": len(cleared),
            "restricted_actions": len(restricted),
            "missing_coverage_gaps": len(gaps)
        },
        "details": {"cleared": cleared, "restricted": restricted, "gaps": gaps}
    }
