"""
validator_agent.py
====================
Validator Agent - the "fact-checker" of the multi-agent system.

Role in the Objective:
    Compare retrieved context vs AI-generated answer. Verify the
    answer matches the documents and flag anything unsupported.
    Return: Valid / Needs Review.

Design note - merging with the real backend:
    This agent has TWO interchangeable validation modes so it drops
    into the real system with zero changes to its public interface,
    ValidatorAgent.validate(question, context, answer):

      1. LLM mode (production): uses the same Groq client/API key
         already configured in the main pipeline's LLM Integration
         step. This is the mode that will run automatically once
         GROQ_API_KEY is available in the real setup.
      2. Rule-based fallback (offline/testing): used automatically
         when no Groq API key is present (e.g. on this machine), so
         the agent can still be developed and unit-tested standalone.

    Whichever mode is active, the return type is identical: a
    ValidationResult with status "Valid" or "Needs Review" - so
    nothing downstream needs to know or care which mode ran.
"""

import os
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ValidationResult:
    status: str  # "Valid" or "Needs Review"
    reason: str
    mode_used: str  # "llm" or "rule_based"


class ValidatorAgent:
    def __init__(self, groq_api_key: Optional[str] = None, model: str = "llama-3.3-70b-versatile"):
        self.groq_api_key = groq_api_key or os.environ.get("GROQ_API_KEY")
        self.model = model

    # -----------------------------------------------------------------
    # Public interface
    # -----------------------------------------------------------------
    def validate(self, question: str, context: str, answer: str) -> ValidationResult:
        if self.groq_api_key:
            try:
                return self._validate_with_llm(question, context, answer)
            except Exception as e:
                # If the live call fails for any reason, don't crash the
                # pipeline - fall back to the rule-based check and say so.
                fallback = self._validate_rule_based(context, answer)
                fallback.reason = f"LLM validation failed ({e}); used rule-based fallback. " + fallback.reason
                return fallback
        return self._validate_rule_based(context, answer)

    # -----------------------------------------------------------------
    # Mode 1: LLM-based validation (production - Groq)
    # -----------------------------------------------------------------
    def _validate_with_llm(self, question: str, context: str, answer: str) -> ValidationResult:
        from groq import Groq  # imported here so this file still loads without the package installed

        client = Groq(api_key=self.groq_api_key)

        prompt = f"""You are a strict fact-checking validator for an enterprise knowledge system.

Question: {question}

Retrieved document context:
\"\"\"{context}\"\"\"

AI-generated answer:
\"\"\"{answer}\"\"\"

Task: Determine if the answer is fully supported by the context.
- If every claim in the answer is backed by the context, respond exactly: VALID
- If the answer contradicts the context, or states something the context does not support, respond exactly: NEEDS REVIEW
Then on a new line, give a one-sentence reason.
"""
        completion = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        raw = completion.choices[0].message.content.strip()
        status = "Valid" if raw.upper().startswith("VALID") else "Needs Review"
        reason_line = raw.split("\n", 1)[1].strip() if "\n" in raw else raw
        return ValidationResult(status=status, reason=reason_line, mode_used="llm")

    # -----------------------------------------------------------------
    # Mode 2: Rule-based validation (offline/testing fallback)
    # -----------------------------------------------------------------
    def _validate_rule_based(self, context: str, answer: str) -> ValidationResult:
        context_l, answer_l = context.lower(), answer.lower()

        # Direct contradiction check for common policy yes/no phrasing
        negations_in_context = bool(re.search(r"\b(no|not|prohibited|cannot|must not|strictly prohibited)\b", context_l))
        affirmation_in_answer = bool(re.search(r"\b(yes|you can|allowed|permitted)\b", answer_l))
        negation_in_answer = bool(re.search(r"\b(no|not allowed|cannot|prohibited)\b", answer_l))

        if negations_in_context and affirmation_in_answer and not negation_in_answer:
            return ValidationResult(
                status="Needs Review",
                reason="Context contains a restriction/negation, but the answer affirms the opposite.",
                mode_used="rule_based",
            )

        # Keyword overlap check - flags answers that introduce content
        # not present anywhere in the retrieved context at all.
        context_words = set(re.findall(r"\w+", context_l))
        answer_words = set(re.findall(r"\w+", answer_l))
        overlap_ratio = len(context_words & answer_words) / max(len(answer_words), 1)

        if overlap_ratio < 0.15:
            return ValidationResult(
                status="Needs Review",
                reason="Answer shares very little vocabulary with the retrieved context; possible unsupported claim.",
                mode_used="rule_based",
            )

        return ValidationResult(
            status="Valid",
            reason="Answer's claims are consistent with, and grounded in, the retrieved context.",
            mode_used="rule_based",
        )


# ---------------------------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    validator = ValidatorAgent()  # no GROQ_API_KEY set here -> rule-based mode

    context = (
        "Password Policy: Passwords must be changed every 90 days. "
        "Reuse of the last 5 passwords is strictly prohibited."
    )

    test_cases = [
        ("Can I reuse my old password?", "Yes, you can reuse your old password anytime."),
        ("Can I reuse my old password?", "No, reusing your last 5 passwords is not allowed."),
    ]

    for q, a in test_cases:
        result = validator.validate(q, context, a)
        print(f"\nQ: {q}")
        print(f"A: {a}")
        print(f"  -> {result.status} ({result.mode_used}): {result.reason}")
