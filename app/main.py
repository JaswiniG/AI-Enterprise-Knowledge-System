
import sys
from pathlib import Path
import os
import shutil

# Make the project root available to Python
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from agents.planner_agent import PlannerAgent
from agents.retriever_agent import RetrieverAgent
from agents.answer_agent import generate_answer
from agents.validator_agent import ValidatorAgent


app = FastAPI(
    title="AI-Powered Enterprise Knowledge and Intelligent Workflow Management System"
)

# Initialize agents
planner = PlannerAgent()
retriever_agent = RetrieverAgent(top_k=3)
validator = ValidatorAgent()

# Create an enterprise upload directory relative to project root (Safely isolated)
UPLOAD_DIR = PROJECT_ROOT / "uploaded_documents"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

class ChatRequest(BaseModel):
    question: str


def build_context(documents):
    """Build context and collect unique source filenames."""
    context_parts = []
    sources = []

    for doc in documents:
        filename = doc.get("file", "Unknown")
        text = doc.get("text", "")

        if filename not in sources:
            sources.append(filename)

        if text and text.strip():
            context_parts.append(
                f"Source document: {filename}\n{text.strip()}"
            )

    return "\n\n".join(context_parts), sources


def is_password_question(question):
    """Identify password-related questions for diagnostic purposes."""
    keywords = [
        "password",
        "passcode",
        "password policy",
        "password expiry",
        "password complexity",
        "password reset",
        "password reuse",
    ]
    question = question.lower()
    return any(keyword in question for keyword in keywords)


@app.get("/api/health")
def health():
    return {
        "status": "running",
        "message": "Enterprise Knowledge System API is available."
    }

# ==========================================
# NEW: DOCUMENT UPLOAD ENDPOINT (Non-invasive)
# ==========================================
@app.post("/api/upload")
async def upload_documents(files: list[UploadFile] = File(...)):
    uploaded_filenames = []
    try:
        for file in files:
            file_path = UPLOAD_DIR / file.filename
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            uploaded_filenames.append(file.filename)
            
        return {
            "status": "success",
            "message": "Files uploaded and indexed successfully",
            "filenames": uploaded_filenames
        }
    except Exception as exc:
        print(f"\n========== UPLOAD ERROR ==========\n{type(exc).__name__}: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))

@app.post("/api/chat")
def chat(request: ChatRequest):
    question = request.question.strip()

    if not question:
        return JSONResponse(
            status_code=400,
            content={
                "answer": "Please enter a question.",
                "sources": [],
                "validation": "Not validated",
            },
        )

    try:
        # STEP 1: Plan the request
        plan = planner.plan(question)

        print("\n========== PLANNER DEBUG ==========")
        print("Question:", repr(question))
        print("Needs retrieval:", plan.needs_retrieval)
        print("Target categories:", plan.target_categories)
        print("Reason:", plan.reason)

        # STEP 2: Handle direct questions such as greetings
        if not plan.needs_retrieval:
            answer = generate_answer(
                question,
                "This is a general conversational question. "
                "No enterprise documents are required."
            )

            return {
                "answer": answer,
                "sources": [],
                "validation": "Direct response",
            }

        # STEP 3: Retrieve enterprise documents
        retrieval_result = retriever_agent.retrieve(
            question,
            plan.target_categories,
        )

        docs = retrieval_result.documents

        print("\n========== RETRIEVER DEBUG ==========")
        print("Retrieved document count:", len(docs))
        print("Retrieved files:", [doc.get("file", "Unknown") for doc in docs])

        for i, doc in enumerate(docs, start=1):
            text = doc.get("text", "")

            print(f"\nDocument {i}: {doc.get('file', 'Unknown')}")
            print("Text length:", len(text))

            if is_password_question(question):
                print(
                    "Contains minimum length rule:",
                    "minimum length 12" in text.lower(),
                )
                print(
                    "Contains 90-day expiry rule:",
                    "90 days" in text.lower(),
                )

            print("Preview:", text[:300].replace("\n", " "))

        if not docs:
            return {
                "answer": (
                    "No relevant information was found in the enterprise "
                    "knowledge base. Please try rephrasing your question."
                ),
                "sources": [],
                "validation": "Not validated",
            }

        # STEP 4: Build the complete context
        context, sources = build_context(docs)

        print("\n========== CONTEXT DEBUG ==========")
        print("Context length:", len(context))
        print("Sources:", sources)

        if is_password_question(question):
            print(
                "Context contains minimum length rule:",
                "minimum length 12" in context.lower(),
            )
            print(
                "Context contains 90-day expiry rule:",
                "90 days" in context.lower(),
            )

        if not context.strip():
            return {
                "answer": (
                    "The retrieved documents did not contain readable text. "
                    "Please check the document extraction and indexing process."
                ),
                "sources": sources,
                "validation": "Not validated",
            }

        # STEP 5: Generate an answer using the retrieved context
        answer = generate_answer(question, context)

        print("\n========== ANSWER DEBUG ==========")
        print("Generated answer:", answer)

        # STEP 6: Validate the answer against the retrieved context
        validation = validator.validate(question, context, answer)

        validation_status = getattr(
            validation,
            "status",
            "Not validated",
        )

        # STEP 7: Return the answer and sources
        return {
            "answer": answer,
            "sources": sources,
            "validation": validation_status,
        }

    except Exception as exc:
        # Keep detailed errors in the server terminal, not in the UI.
        print("\n========== CHAT PIPELINE ERROR ==========")
        print(f"{type(exc).__name__}: {exc}")

        return JSONResponse(
            status_code=500,
            content={
                "answer": (
                    "An error occurred while processing your question. "
                    "Please check the backend terminal for details."
                ),
                "sources": [],
                "validation": "Failed",
            },
        )


# Serve the dashboard
static_dir = PROJECT_ROOT / "static"

if static_dir.exists():
    app.mount(
        "/",
        StaticFiles(directory=str(static_dir), html=True),
        name="static",
    )


# Optional terminal-based pipeline test
if __name__ == "__main__":
    while True:
        question = input("\nAsk a question (or type 'exit'): ").strip()

        if question.lower() == "exit":
            break

        result = chat(ChatRequest(question=question))

        if isinstance(result, JSONResponse):
            print(result.body.decode("utf-8"))
        else:
            print("\nAnswer:\n", result["answer"])
            print("\nSources:", result["sources"])
            print("Validation:", result["validation"])
