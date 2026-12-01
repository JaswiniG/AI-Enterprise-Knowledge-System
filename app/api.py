from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents.planner_agent import PlannerAgent
from agents.retriever_agent import RetrieverAgent
from agents.answer_agent import generate_answer
from agents.validator_agent import ValidatorAgent


app = FastAPI(
    title="Enterprise AI Knowledge Management API"
)


# ---------------------------------------------------------
# CORS
# ---------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------
# REQUEST MODEL
# ---------------------------------------------------------

class ChatRequest(BaseModel):
    question: str


# ---------------------------------------------------------
# CREATE AGENTS
# ---------------------------------------------------------

planner = PlannerAgent()
retriever_agent = RetrieverAgent(top_k=3)
validator = ValidatorAgent()


# ---------------------------------------------------------
# FRONTEND PAGES
# ---------------------------------------------------------

@app.get("/")
def root():
    return FileResponse("static/login.html")


@app.get("/login.html")
def login_page():
    return FileResponse("static/login.html")


@app.get("/dashboard.html")
def dashboard_page():
    return FileResponse("static/dashboard.html")


# ---------------------------------------------------------
# CHAT API
# ---------------------------------------------------------

@app.post("/api/chat")
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        return {
            "answer": "Please enter a question.",
            "sources": [],
            "validation": "Needs Review"
        }

    # -----------------------------------------------------
    # STEP 1: PLANNER AGENT
    # -----------------------------------------------------

    plan = planner.plan(question)

    # -----------------------------------------------------
    # STEP 2: DIRECT RESPONSE
    # -----------------------------------------------------

    if not plan.needs_retrieval:

        answer = generate_answer(
            question,
            ""
        )

        return {
            "answer": answer,
            "sources": [],
            "validation": "Not Applicable"
        }

    # -----------------------------------------------------
    # STEP 3: RETRIEVER AGENT
    # -----------------------------------------------------

    retrieval_result = retriever_agent.retrieve(
        question,
        plan.target_categories
    )

    docs = retrieval_result.documents

    if not docs:

        return {
            "answer": "No relevant documents were found in the enterprise knowledge base.",
            "sources": [],
            "validation": "Needs Review"
        }

    # -----------------------------------------------------
    # STEP 4: BUILD CONTEXT
    # -----------------------------------------------------

    context = ""
    sources = []

    for doc in docs:

        context += (
            doc.get("text", "")
            + "\n\n"
        )

        file_name = doc.get(
            "file",
            "Unknown"
        )

        if file_name not in sources:
            sources.append(file_name)

    # -----------------------------------------------------
    # STEP 5: ANSWER AGENT
    # -----------------------------------------------------

    answer = generate_answer(
        question,
        context
    )

    # -----------------------------------------------------
    # STEP 6: VALIDATOR AGENT
    # -----------------------------------------------------

    validation = validator.validate(
        question,
        context,
        answer
    )

    # -----------------------------------------------------
    # STEP 7: RETURN RESULT
    # -----------------------------------------------------

    return {
        "answer": answer,
        "sources": sources,
        "validation": validation.status
    }


# ---------------------------------------------------------
# SERVE FRONTEND STATIC FILES
# ---------------------------------------------------------
# IMPORTANT:
# This MUST be AFTER the /api/chat route.
# Otherwise the "/" mount can catch /api/chat.

app.mount(
    "/",
    StaticFiles(directory="static"),
    name="frontend"
)