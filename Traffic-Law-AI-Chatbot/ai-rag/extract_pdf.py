
import fitz
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PDF_FOLDER = ROOT / "knowledge-base" / "raw-data" / "acts"
OUTPUT_FOLDER = ROOT / "knowledge-base" / "extracted-text"

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

pdf_files = list(PDF_FOLDER.glob("*.pdf"))

if not pdf_files:
    raise FileNotFoundError("No PDF files found in raw-data/acts")

for pdf_path in pdf_files:
    print(f"\nProcessing: {pdf_path.name}")

    document = fitz.open(pdf_path)
    extracted_pages = []

    for page_number, page in enumerate(document, start=1):
        text = page.get_text("text")

        extracted_pages.append({
            "page": page_number,
            "text": text
        })

    output_file = OUTPUT_FOLDER / f"{pdf_path.stem}_extracted.txt"

    with open(output_file, "w", encoding="utf-8") as file:
        for page in extracted_pages:
            file.write(f"\n\n--- PAGE {page['page']} ---\n")
            file.write(page["text"])

    print("Total Pages:", len(document))
    print("Output:", output_file)

    document.close()

print("\nPDF extraction completed!")
