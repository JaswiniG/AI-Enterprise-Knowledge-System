from pathlib import Path
from pypdf import PdfReader
from docx import Document

DATA_PATH = Path(__file__).parent.parent / "data" / "raw_documents"

def read_file(file_path):
    if file_path.suffix == ".txt":
        return file_path.read_text(encoding="utf-8")

    elif file_path.suffix == ".pdf":
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text

    elif file_path.suffix == ".docx":
        doc = Document(file_path)
        return "\n".join([p.text for p in doc.paragraphs])

    return None


for folder in DATA_PATH.iterdir():
    if folder.is_dir():
        print(f"\n📂 {folder.name}")

        for file in folder.iterdir():
            if file.is_file():
                print(f"Reading: {file.name}")
                content = read_file(file)

                if content:
                    print(content[:200])
                    print("-" * 50)