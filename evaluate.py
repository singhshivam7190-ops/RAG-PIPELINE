"""
RAGAS Evaluation Script for the AdStitch RAG Pipeline.

Measures retrieval quality and answer faithfulness to detect hallucination.
Run this after processing at least one contract with `python main.py`.

Usage:
    python evaluate.py                  # Run with built-in test cases
    python evaluate.py --file tests.json  # Run with custom test cases

Custom test file format (JSON):
[
    {
        "query": "Can we stream content in India?",
        "expected_verdict": "CLEARED",
        "ground_truth_context": "The territory shall include India..."
    }
]
"""

import json
import argparse
import sys
from pathlib import Path
from dataclasses import asdict
from config import setup_logging

logger = setup_logging("evaluation")


def get_default_test_cases() -> list[dict]:
    """Built-in sanity-check queries. 
    These are generic — you should customize them based on your actual contracts.
    """
    return [
        {
            "query": "Can we stream content on social media?",
            "check_type": "retrieval",  # just check if retrieval returns relevant results
        },
        {
            "query": "What are the territorial restrictions?",
            "check_type": "retrieval",
        },
        {
            "query": "Is sub-licensing allowed?",
            "check_type": "retrieval",
        },
        {
            "query": "What is the contract duration and renewal terms?",
            "check_type": "retrieval",
        },
        {
            # This should return NO AGREEMENT since it's likely not in any contract
            "query": "Can we launch a satellite with the licensed content?",
            "expected_verdict": "NO AGREEMENT ON FILE",
            "check_type": "verdict",
        },
    ]


def evaluate_retrieval(query: str, search_fn, top_k: int = 3) -> dict:
    """Evaluates retrieval quality for a single query."""
    results = search_fn(query, top_k=top_k)
    
    if not results:
        return {
            "query": query,
            "status": "NO_RESULTS",
            "top_score": 0.0,
            "num_results": 0,
            "results": [],
        }
    
    scores = [r.similarity_score for r in results]
    
    return {
        "query": query,
        "status": "OK",
        "top_score": max(scores),
        "avg_score": round(sum(scores) / len(scores), 3),
        "num_results": len(results),
        "results": [
            {
                "text": r.matched_text[:120],
                "field": r.field_name,
                "file": r.filename,
                "score": r.similarity_score,
            }
            for r in results
        ],
    }


def evaluate_faithfulness(query: str, search_fn, classify_fn) -> dict:
    """Evaluates whether the LLM verdict is grounded in the retrieved clauses.
    
    Faithfulness check: Does the reasoning reference actual clause text?
    """
    results = search_fn(query, top_k=3)
    status, matches, reasoning = classify_fn(query, results)
    
    # Collect all raw clause text from matches
    all_clause_text = " ".join(
        m.raw_clause_text.lower() for m in matches if m.raw_clause_text
    )
    
    # Basic faithfulness heuristic: check if reasoning contains words from the clauses
    reasoning_lower = reasoning.lower()
    
    # Check if reasoning appears to quote or reference the source material
    has_grounding = False
    grounding_signals = []
    
    # Signal 1: Reasoning contains substantial overlap with clause text
    reasoning_words = set(reasoning_lower.split())
    clause_words = set(all_clause_text.split())
    # Remove common stop words from overlap check
    stop_words = {"the", "a", "an", "is", "are", "was", "were", "in", "on", "at", "to", "for", 
                  "of", "and", "or", "not", "no", "this", "that", "it", "be", "as", "with"}
    meaningful_overlap = (reasoning_words - stop_words) & (clause_words - stop_words)
    overlap_ratio = len(meaningful_overlap) / max(len(reasoning_words - stop_words), 1)
    
    if overlap_ratio > 0.3:
        has_grounding = True
        grounding_signals.append(f"word_overlap={overlap_ratio:.0%}")
    
    # Signal 2: Reasoning uses quoting patterns
    if '"' in reasoning or "'" in reasoning or "states that" in reasoning_lower or "clause" in reasoning_lower:
        has_grounding = True
        grounding_signals.append("contains_quote_pattern")
    
    # Signal 3: If verdict is NO AGREEMENT, that's inherently safe (not hallucinating a right)
    if status == "NO AGREEMENT ON FILE":
        has_grounding = True
        grounding_signals.append("safe_no_agreement")
    
    return {
        "query": query,
        "verdict": status,
        "reasoning": reasoning,
        "faithfulness_grounded": has_grounding,
        "grounding_signals": grounding_signals,
        "word_overlap_ratio": round(overlap_ratio, 3),
        "num_matched_clauses": len(matches),
    }


def evaluate_verdict_accuracy(query: str, expected_verdict: str, search_fn, classify_fn) -> dict:
    """Checks if the pipeline produces the expected verdict."""
    results = search_fn(query, top_k=3)
    status, matches, reasoning = classify_fn(query, results)
    
    correct = status.value == expected_verdict or status == expected_verdict
    
    return {
        "query": query,
        "expected": expected_verdict,
        "actual": status.value if hasattr(status, 'value') else str(status),
        "correct": correct,
        "reasoning": reasoning,
    }


def run_evaluation(test_cases: list[dict] = None):
    """Runs the full evaluation suite."""
    # Import pipeline components
    from module3_memory.retriever import search_database
    from module4_query.classifier import classify_query
    from module3_memory.vector_store import collection
    
    # Check database has data
    db_count = collection.count()
    if db_count == 0:
        logger.error("Database is empty! Run 'python main.py' first to process contracts.")
        sys.exit(1)
    
    logger.info(f"Database has {db_count} indexed chunks.")
    
    if test_cases is None:
        test_cases = get_default_test_cases()
    
    print("\n" + "=" * 60)
    print("  ADSTITCH RAG PIPELINE — EVALUATION REPORT")
    print("=" * 60)
    
    retrieval_results = []
    faithfulness_results = []
    verdict_results = []
    
    for i, tc in enumerate(test_cases):
        query = tc["query"]
        check_type = tc.get("check_type", "retrieval")
        
        print(f"\n-- Test {i+1}: {query[:70]}...")
        
        # Always run retrieval eval
        ret_eval = evaluate_retrieval(query, search_database)
        retrieval_results.append(ret_eval)
        print(f"   Retrieval: {ret_eval['num_results']} results, top_score={ret_eval['top_score']}")
        
        # Run faithfulness eval
        faith_eval = evaluate_faithfulness(query, search_database, classify_query)
        faithfulness_results.append(faith_eval)
        grounded = "[PASS] GROUNDED" if faith_eval["faithfulness_grounded"] else "[FAIL] UNGROUNDED"
        print(f"   Faithfulness: {grounded} (overlap={faith_eval['word_overlap_ratio']:.0%})")
        print(f"   Verdict: {faith_eval['verdict']} - {faith_eval['reasoning'][:100]}")
        
        # Run verdict accuracy if expected is provided
        if "expected_verdict" in tc:
            verd_eval = evaluate_verdict_accuracy(
                query, tc["expected_verdict"], search_database, classify_query
            )
            verdict_results.append(verd_eval)
            symbol = "[PASS]" if verd_eval["correct"] else "[FAIL]"
            print(f"   Accuracy: {symbol} expected={verd_eval['expected']}, got={verd_eval['actual']}")
    
    # ── Summary ──
    print("\n" + "=" * 60)
    print("  SUMMARY")
    print("=" * 60)
    
    avg_top_score = sum(r["top_score"] for r in retrieval_results) / max(len(retrieval_results), 1)
    empty_retrievals = sum(1 for r in retrieval_results if r["status"] == "NO_RESULTS")
    grounded_count = sum(1 for f in faithfulness_results if f["faithfulness_grounded"])
    correct_verdicts = sum(1 for v in verdict_results if v["correct"]) if verdict_results else "N/A"
    total_verdicts = len(verdict_results) if verdict_results else "N/A"
    
    print(f"\n  Retrieval:")
    print(f"    Average top similarity score: {avg_top_score:.3f}")
    print(f"    Empty retrievals: {empty_retrievals}/{len(retrieval_results)}")
    
    print(f"\n  Faithfulness (Anti-Hallucination):")
    print(f"    Grounded responses: {grounded_count}/{len(faithfulness_results)}")
    avg_overlap = sum(f["word_overlap_ratio"] for f in faithfulness_results) / max(len(faithfulness_results), 1)
    print(f"    Average word overlap with source: {avg_overlap:.0%}")
    
    if verdict_results:
        print(f"\n  Verdict Accuracy:")
        print(f"    Correct: {correct_verdicts}/{total_verdicts}")
    
    # Save full report
    report = {
        "database_chunks": db_count,
        "test_cases_run": len(test_cases),
        "retrieval": retrieval_results,
        "faithfulness": faithfulness_results,
        "verdict_accuracy": verdict_results,
        "summary": {
            "avg_retrieval_score": round(avg_top_score, 3),
            "empty_retrievals": empty_retrievals,
            "grounded_responses": grounded_count,
            "total_faithfulness_checks": len(faithfulness_results),
        }
    }
    
    report_path = Path("data/processed/evaluation_report.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"\n  Full report saved to: {report_path}")
    print("=" * 60)
    
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate RAG pipeline quality")
    parser.add_argument("--file", type=str, help="Path to custom test cases JSON file")
    args = parser.parse_args()
    
    custom_tests = None
    if args.file:
        with open(args.file) as f:
            custom_tests = json.load(f)
    
    run_evaluation(custom_tests)
