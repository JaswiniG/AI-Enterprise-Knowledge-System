"""
planner_agent.py
================
Planner Agent - the "router" of the multi-agent system.

Role in the Objective:
    Receive the user's question and decide:
      - Which documents are needed?
      - Which agent should act next?
      - Whether the query needs retrieval or a direct response.

This agent does NOT retrieve or answer anything itself. It only
inspects the incoming user question and produces a PLAN that tells
the rest of the pipeline (Retriever Agent -> Answer Agent ->
Validator Agent) what to do next.

Designed to be backend-agnostic: it works purely on the text of the
question, so it can be dropped into the real system (FAISS + Groq)
without any changes.
"""

from dataclasses import dataclass, field
from typing import List


# ---------------------------------------------------------------------------
# Document category map
# ---------------------------------------------------------------------------
# Mirrors the five document series in the TechNova knowledge base
# (ORG, HR, IT, FIN, ENG). Each category has trigger keywords used for
# lightweight intent classification. In the real system this could be
# swapped for an embedding-based classifier, but keyword routing keeps
# the Planner fast, transparent, and dependency-free.

CATEGORY_KEYWORDS = {
    "ORG": [
        "organization",
        "governance",
        "hierarchy",
        "department",
        "policy manual",
        "structure",
        "mission",
        "vision",
    ],
    "HR": [
        "leave",
        "holiday",
        "attendance",
        "payroll",
        "onboarding",
        "resignation",
        "appraisal",
        "employee",
        "benefits",
        "recruitment",
    ],
    "IT": [
        "password",
        "vpn",
        "network",
        "software",
        "hardware",
        "access",
        "login",
        "system",
        "change management",
        "it support",
        "security",
    ],
    "FIN": [
        "reimbursement",
        "expense",
        "budget",
        "invoice",
        "payment",
        "finance",
        "purchase",
        "procurement",
    ],
    "ENG": [
        "deployment",
        "code",
        "release",
        "engineering",
        "development",
        "testing",
        "architecture",
        "sprint",
    ],
}


# Greetings / meta questions that don't need any document at all.
DIRECT_RESPONSE_PATTERNS = [
    "hi",
    "hello",
    "hey",
    "who are you",
    "what can you do",
    "thanks",
    "thank you",
    "bye",
]


# ---------------------------------------------------------------------------
# Plan data structure
# ---------------------------------------------------------------------------

@dataclass
class Plan:
    question: str
    needs_retrieval: bool
    target_categories: List[str] = field(default_factory=list)
    next_agent: str = "retriever_agent"
    reason: str = ""


# ---------------------------------------------------------------------------
# Planner Agent
# ---------------------------------------------------------------------------

class PlannerAgent:
    """Routes a user question to the correct next step in the pipeline."""

    def __init__(self, category_keywords=None):
        self.category_keywords = category_keywords or CATEGORY_KEYWORDS

    def plan(self, question: str) -> Plan:
        q = question.lower().strip()

        # Step 1: filter out chit-chat / meta questions -> no retrieval needed
        if any(q.startswith(p) or q == p for p in DIRECT_RESPONSE_PATTERNS):
            return Plan(
                question=question,
                needs_retrieval=False,
                target_categories=[],
                next_agent="answer_agent",
                reason="Greeting or meta question detected; answering directly without document lookup.",
            )

        # Step 2: match question against category keywords
        matched = [
            category
            for category, keywords in self.category_keywords.items()
            if any(kw in q for kw in keywords)
        ]

        if not matched:
            # Unknown topic - still send to retriever, but flag as broad/unscoped
            return Plan(
                question=question,
                needs_retrieval=True,
                target_categories=["ALL"],
                next_agent="retriever_agent",
                reason="No specific category matched; performing a broad search across all document series.",
            )

        return Plan(
            question=question,
            needs_retrieval=True,
            target_categories=matched,
            next_agent="retriever_agent",
            reason=f"Question matched keyword(s) belonging to {', '.join(matched)} document series.",
        )


# ---------------------------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    planner = PlannerAgent()

    test_questions = [
        "What is the password policy?",
        "How many casual leaves am I entitled to?",
        "Can I reuse my old password?",
        "What is the process for expense reimbursement?",
        "Hello, what can you do?",
    ]

    for tq in test_questions:
        result = planner.plan(tq)

        print(f"\nQ: {tq}")
        print(f"  needs_retrieval : {result.needs_retrieval}")
        print(f"  categories      : {result.target_categories}")
        print(f"  next_agent      : {result.next_agent}")
        print(f"  reason          : {result.reason}")