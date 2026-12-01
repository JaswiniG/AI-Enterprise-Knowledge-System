import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from retriever import retrieve
from agents.answer_agent import generate_answer


def main():
    print("=" * 60)
    print(" Enterprise AI Knowledge Assistant")
    print("=" * 60)

    while True:
        question = input("\nAsk your question (type 'exit' to quit): ")

        if question.lower() == "exit":
            print("\nGoodbye!")
            break

        docs = retrieve(question)

        if not docs:
            print("\nNo relevant documents found.")
            continue

        context = ""

        print("\nRetrieved Sources:")
        for doc in docs:
            print(f"- {doc['file']}")
            context += doc["text"] + "\n\n"

        print("\nGenerating Answer...\n")

        answer = generate_answer(question, context)

        print("=" * 60)
        print(answer)
        print("=" * 60)


if __name__ == "__main__":
    main()