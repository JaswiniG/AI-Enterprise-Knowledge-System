import faiss
import pickle
from pathlib import Path
from sentence_transformers import SentenceTransformer

VECTOR_DB = Path("vector_db")

model = SentenceTransformer("all-MiniLM-L6-v2")

index = faiss.read_index(str(VECTOR_DB / "knowledge.index"))

with open(VECTOR_DB / "metadata.pkl", "rb") as f:
    metadata = pickle.load(f)


def retrieve(query, top_k=3):
    query_embedding = model.encode([query], convert_to_numpy=True)

    distances, indices = index.search(query_embedding.astype("float32"), top_k)

    results = []

    for idx in indices[0]:
        if idx != -1:
            results.append(metadata[idx])

    return results


if __name__ == "__main__":
    while True:
        question = input("\nAsk: ")

        if question.lower() == "exit":
            break

        docs = retrieve(question)

        print("\nRetrieved Documents:\n")

        for doc in docs:
            print("=" * 60)
            print("File :", doc["file"])
            print("Folder :", doc["folder"])
            print("\nPreview:\n")
            print("Text length:", len(doc.get("text", "")))
            print(doc.get("text", ""))  # Shows the first 500 characters
            print("\n")