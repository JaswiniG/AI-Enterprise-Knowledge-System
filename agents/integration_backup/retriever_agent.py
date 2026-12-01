"""
retriever_agent.py
===================
Retriever Agent - fetches the context needed to answer a question.

Role in the Objective:
    Receive a query, retrieve relevant information.

IMPORTANT - Backend note:
    This machine does not have access to the project's FAISS index /
    embedding backend, so this agent runs on a small SIMULATED
    document store built from real TechNova document excerpts
    (matching the ORG/HR/IT/FIN/ENG series from the documentation
    corpus).

    The public interface - retrieve(query, categories) - is written to
    match what a real retriever would expose (query in, ranked text
    chunks + source metadata out). When this is merged with the actual
    system, only the internals of this file need to change (swap
    SAMPLE_CORPUS + keyword search for a FAISS
    `index.similarity_search()` call); the Planner and Validator
    agents do not need to change at all.
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class RetrievedChunk:
    doc_id: str
    category: str
    text: str
    score: float  # 0-1, simulated relevance score


# ---------------------------------------------------------------------------
# Simulated document store
# ---------------------------------------------------------------------------
# Small representative excerpts standing in for the real 31-document
# corpus (ORG-01 ... ENG-03). Replace this with a real FAISS lookup when
# merging with the backend team's pipeline.
SAMPLE_CORPUS = [
    {
        "doc_id": "IT-03",
        "category": "IT",
        "text": (
            "Password Policy: Employees must use passwords of at least 12 characters, "
            "combining uppercase, lowercase, numbers, and symbols. Passwords must be "
            "changed every 90 days. Reuse of the last 5 passwords is strictly prohibited."
        ),
    },
    {
        "doc_id": "IT-08",
        "category": "IT",
        "text": (
            "Change Management SOP: All production changes must be submitted to the "
            "Change Advisory Board (CAB) at least 3 business days in advance, except for "
            "emergency changes, which require post-facto CAB review within 24 hours."
        ),
    },
    {
        "doc_id": "HR-04",
        "category": "HR",
        "text": (
            "Leave Policy: Employees are entitled to 18 casual/sick leaves and 12 earned "
            "leaves per calendar year. Unused earned leave may be carried forward up to a "
            "maximum of 30 days."
        ),
    },
    {
        "doc_id": "FIN-02",
        "category": "FIN",
        "text": (
            "Expense Reimbursement Policy: Employees must submit reimbursement claims "
            "within 30 days of expenditure, with original receipts attached. Claims above "
            "INR 10,000 require manager approval before processing."
        ),
    },
    {
        "doc_id": "ORG-01",
        "category": "ORG",
        "text": (
            "TechNova Solutions Pvt. Ltd. is structured into five departments: Executive, "
            "HR, IT, Finance, and Engineering, each governed under the principles outlined "
            "in this Enterprise Organization & Governance Manual."
        ),
    },
    {
        "doc_id": "ENG-02",
        "category": "ENG",
        "text": (
            "Release Management: All production deployments require a passing test suite, "
            "code review approval, and sign-off from the Engineering Lead before merge to "
            "the main branch."
        ),
    },
]


class RetrieverAgent:
    """Retrieves relevant context chunks for a given query."""

    def __init__(self, corpus: Optional[List[dict]] = None):
        self.corpus = corpus or SAMPLE_CORPUS

    def retrieve(self, query: str, categories: Optional[List[str]] = None, top_k: int = 2) -> List[RetrievedChunk]:
        """
        Simulated retrieval using keyword overlap scoring.
        `categories` narrows the search (as decided by the Planner Agent);
        pass None or ["ALL"] to search everything.
        """
        query_terms = set(query.lower().split())
        candidates = self.corpus
        if categories and "ALL" not in categories:
            candidates = [d for d in self.corpus if d["category"] in categories]

        scored = []
        for doc in candidates:
            doc_terms = set(doc["text"].lower().split())
            overlap = len(query_terms & doc_terms)
            score = overlap / max(len(query_terms), 1)
            if score > 0:
                scored.append(RetrievedChunk(doc["doc_id"], doc["category"], doc["text"], round(score, 2)))

        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:top_k] if scored else self._fallback(candidates, top_k)

    def _fallback(self, candidates: List[dict], top_k: int) -> List[RetrievedChunk]:
        """If no keyword overlap is found, return the top-k docs anyway with score 0."""
        return [
            RetrievedChunk(d["doc_id"], d["category"], d["text"], 0.0)
            for d in candidates[:top_k]
        ]


# ---------------------------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    retriever = RetrieverAgent()

    for q, cats in [
        ("What is the password policy?", ["IT"]),
        ("Leave policy", ["HR"]),
        ("Can I reuse my old password?", ["IT"]),
    ]:
        results = retriever.retrieve(q, cats)
        print(f"\nQ: {q}")
        for r in results:
            print(f"  [{r.doc_id}] (score={r.score}) {r.text[:80]}...")
