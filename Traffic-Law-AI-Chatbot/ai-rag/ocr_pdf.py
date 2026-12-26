
import pymupdf
import pytesseract
import io
from PIL import Image
from pathlib import Path

PDF_PATH = Path("knowledge-base/raw-data/acts/5327.pdf")
OUTPUT_PATH = Path("knowledge-base/extracted-text/5327_ocr.txt")

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

doc = pymupdf.open(PDF_PATH)

with open(OUTPUT_PATH, "w", encoding="utf-8") as output:

    for page_number, page in enumerate(doc, start=1):

        print(f"OCR Processing: Page {page_number}/{len(doc)}")

        pix = page.get_pixmap(dpi=300)
        image = Image.open(
            io.BytesIO(pix.tobytes("png"))
        )

        text = pytesseract.image_to_string(
            image,
            lang="sin+eng"
        )

        output.write(
            f"\n\n{'=' * 30}\n"
            f"PAGE {page_number}\n"
            f"{'=' * 30}\n"
        )

        output.write(text)

print("\nOCR COMPLETED!")
print(f"Output saved to: {OUTPUT_PATH}")
