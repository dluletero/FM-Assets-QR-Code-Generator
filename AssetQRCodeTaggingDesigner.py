import os
import pandas as pd
import requests

from io import BytesIO
from PIL import Image

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.units import cm
from reportlab.lib import colors

from PyPDF2 import PdfMerger
from tqdm import tqdm  # <--- Added for progress bar tracking

# =========================================================
# CONFIGURATION
# =========================================================

EXCEL_FILE = "RSHAssetQRCode.xlsx"
OUTPUT_FOLDER = "asset_pdfs"
FINAL_PDF = "ALL_ASSETS_COMBINED.pdf"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)


# =========================================================
# DOWNLOAD QR IMAGE (IN-MEMORY BYTES)
# =========================================================

def get_qr_image_stream(qr_link, asset_code):
    """
    Downloads QR image and returns an in-memory BytesIO stream 
    to avoid unnecessary disk writes.
    """
    try:
        response = requests.get(qr_link, timeout=15)
        response.raise_for_status()

        img_stream = BytesIO(response.content)
        with Image.open(img_stream) as img:
            img.verify()  
            
        return BytesIO(response.content)

    except Exception:
        # Suppressed detailed print to avoid breaking the progress bar layout
        return None


# =========================================================
# CREATE PDF LAYOUT
# =========================================================

def create_pdf(asset, qr_stream, output_path):

    c = canvas.Canvas(output_path, pagesize=landscape(A4))
    width, height = landscape(A4)
    margin = 1.0 * cm

    text_top_y = height - 3 * cm
    text_x = 1.0 * cm + 16 * cm + 2 * cm

    qr_size = 16 * cm
    qr_x = margin
    
    font_height_cm = (36 / 72.0) * 2.54 * cm
    qr_y = text_top_y + font_height_cm - qr_size

    if qr_stream:
        try:
            c.drawImage(
                qr_stream,
                qr_x,
                qr_y,
                width=qr_size,
                height=qr_size,
                preserveAspectRatio=True,
                mask='auto'
            )
        except Exception:
            qr_stream = None

    if not qr_stream:
        c.setStrokeColor(colors.black)
        c.rect(qr_x, qr_y, qr_size, qr_size)
        c.setFont("Helvetica-Bold", 16)
        c.drawCentredString(qr_x + qr_size / 2, qr_y + qr_size / 2, "QR NOT FOUND")

    current_y = text_top_y

    fields = [
        ("NAME", asset.get("asset_description", "")),
        ("BUILDING", asset.get("building", "")),
        ("LOCATION", asset.get("location", "")),
        ("SYSTEM", asset.get("asset_system", ""))
    ]

    for label, value in fields:
        clean_value = str(value if pd.notna(value) else "").strip()
        if len(clean_value) > 30:
            clean_value = clean_value[:27] + "..."

        c.setFont("Helvetica-Bold", 36)
        c.drawString(text_x, current_y, f"{label}:")

        current_y -= 1.4 * cm
        c.setFont("Helvetica-Bold", 24)
        c.drawString(text_x, current_y, clean_value)

        current_y -= 3 * cm

    asset_code = str(asset.get("asset_code", ""))
    c.setFont("Helvetica-Bold", 44)

    title_y = qr_y - 1.8 * cm
    c.drawCentredString(width / 2, title_y, asset_code)

    c.save()


# =========================================================
# MAIN EXECUTION
# =========================================================

def main():
    if not os.path.exists(EXCEL_FILE):
        print(f"❌ Error: The file '{EXCEL_FILE}' does not exist in this directory.")
        return

    df = pd.read_excel(EXCEL_FILE)
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    print("\nDetected Excel Columns:", list(df.columns))

    if "qr_link" not in df.columns:
        print("❌ Error: Could not find a column named 'qr_link' in your Excel sheet!")
        return

    pdf_files = []

    print("\nProcessing assets and generating PDFs...")
    
    # Wrap the dataframe iterator with tqdm for a live visual progress bar
    # 'desc' provides a prefix text, 'unit' labels the items being processed
    for index, row in tqdm(df.iterrows(), total=len(df), desc="Generating Labels", unit="asset"):
        asset = row.to_dict()
        asset_code = str(asset.get("asset_code", f"ASSET_{index}"))

        qr_link = asset.get("qr_link", "")
        qr_stream = None
        
        if pd.notna(qr_link) and str(qr_link).strip().lower().startswith("http"):
            clean_url = str(qr_link).strip()
            qr_stream = get_qr_image_stream(clean_url, asset_code)

        pdf_path = os.path.join(OUTPUT_FOLDER, f"{asset_code}.pdf")
        create_pdf(asset, qr_stream, pdf_path)
        pdf_files.append(pdf_path)

    if pdf_files:
        print("\nMerging all assets into final document...")
        with PdfMerger() as merger:
            # We also add a quick progress bar for the merging phase
            for pdf in tqdm(pdf_files, desc="Merging PDFs     ", unit="pdf"):
                if os.path.exists(pdf):
                    merger.append(pdf)
            merger.write(FINAL_PDF)
            
        print(f"\n✅ DONE SUCCESSFULLY! Combined file generated: {FINAL_PDF}")


if __name__ == "__main__":
    main()
