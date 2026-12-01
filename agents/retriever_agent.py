"""
retriever_agent.py
==================
Retriever Agent for the multi-agent enterprise knowledge system.

This agent connects the multi-agent workflow to the project's
existing FAISS-based retriever in app/retriever.py.

It does NOT create a new vector database or sample corpus.
It uses the real enterprise knowledge base.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

from app.retriever import retrieve


@dataclass
class RetrievalResult:
    """
    Stores the documents retrieved from the enterprise knowledge base.
    """

    question: str
    documents: List[Dict[str, Any]] = field(default_factory=list)
    target_categories: List[str] = field(default_factory=list)


class RetrieverAgent:
    """
    Retrieves relevant enterprise documents using the existing FAISS
    retriever from app/retriever.py.
    """

    def __init__(self, top_k: int = 3):
        self.top_k = top_k

    def retrieve_documents(
        self,
        question: str,
        target_categories: Optional[List[str]] = None
    ) -> RetrievalResult:

        # Use the existing FAISS retrieval function.
        documents = retrieve(question, top_k=self.top_k)

        target_categories = target_categories or []

        return RetrievalResult(
            question=question,
            documents=documents,
            target_categories=target_categories,
        )

    def retrieve(
        self,
        question: str,
        target_categories: Optional[List[str]] = None
    ) -> RetrievalResult:

        return self.retrieve_documents(
            question,
            target_categories
        )


# ---------------------------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------------------------

if __name__ == "__main__":

    agent = RetrieverAgent(top_k=3)

    question = input("Ask: ")

    result = agent.retrieve(question)

    print("\nRetrieved Documents:\n")

    if not result.documents:
        print("No documents found.")
    else:
        for i, doc in enumerate(result.documents, start=1):

            print("=" * 60)
            print(f"Document {i}")

            print("File   :", doc.get("file", "Unknown"))
            print("Folder :", doc.get("folder", "Unknown"))

            print("\nPreview:\n")
            print(doc.get("text", "")[:500])

            print()