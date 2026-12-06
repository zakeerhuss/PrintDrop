import os
import re
import uuid
import shutil
import subprocess
import pymupdf
from PIL import Image

ALLOWED_EXTS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".jpg", ".jpeg", ".png", ".webp"}

def find_libreoffice() -> str | None:
    for cmd in ["soffice", "libreoffice",
                "/Applications/LibreOffice.app/Contents/MacOS/soffice",
                r"C:\Program Files\LibreOffice\program\soffice.exe",
                r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"]:
        if shutil.which(cmd) or os.path.exists(cmd):
            return cmd
    return None

def convert_to_pdf(input_path: str, output_dir: str) -> dict:
    ext = os.path.splitext(input_path)[1].lower()
    if ext not in ALLOWED_EXTS:
        return {"status": "ERROR", "error": f"Unsupported file type: {ext}"}

    out_pdf = os.path.join(output_dir, f"{uuid.uuid4().hex}.pdf")

    try:
        if ext == ".pdf":
            doc = pymupdf.open(input_path)
            if doc.needs_pass:
                doc.close()
                return {"status": "LOCKED", "pdf_path": input_path, "page_count": 0}
            doc.save(out_pdf)
            doc.close()

        elif ext in {".jpg", ".jpeg", ".png", ".webp"}:
            img = Image.open(input_path).convert("RGB")
            img.save(out_pdf, "PDF", resolution=150.0)

        else:
            soffice = find_libreoffice()
            if not soffice:
                return {"status": "ERROR", "error": "LibreOffice not installed on shop PC for Office docs."}
            temp_conv = os.path.join(output_dir, uuid.uuid4().hex)
            os.makedirs(temp_conv, exist_ok=True)
            subprocess.run(
                [soffice, "--headless", "--norestore", "--convert-to", "pdf", "--outdir", temp_conv, input_path],
                check=True, timeout=45, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            pdfs = [f for f in os.listdir(temp_conv) if f.lower().endswith(".pdf")]
            if not pdfs:
                return {"status": "ERROR", "error": "Document conversion failed."}
            shutil.move(os.path.join(temp_conv, pdfs[0]), out_pdf)
            shutil.rmtree(temp_conv, ignore_errors=True)

        return inspect_pdf(out_pdf)
    except Exception as e:
        return {"status": "ERROR", "error": str(e)}

def unlock_pdf(locked_path: str, password: str, output_dir: str) -> dict:
    try:
        doc = pymupdf.open(locked_path)
        if not doc.authenticate(password):
            doc.close()
            return {"status": "LOCKED", "error": "Incorrect PDF password."}
        out_pdf = os.path.join(output_dir, f"{uuid.uuid4().hex}.pdf")
        doc.save(out_pdf)
        doc.close()
        return inspect_pdf(out_pdf)
    except Exception as e:
        return {"status": "ERROR", "error": str(e)}

def inspect_pdf(pdf_path: str) -> dict:
    doc = pymupdf.open(pdf_path)
    pages = len(doc)
    rect = doc[0].rect if pages > 0 else pymupdf.Rect(0, 0, 595, 842)
    w, h = min(rect.width, rect.height), max(rect.width, rect.height)
    if w > 750:
        size_label = "A3"
    elif h > 900:
        size_label = "Legal"
    else:
        size_label = "A4"
    doc.close()
    return {"status": "OK", "pdf_path": pdf_path, "page_count": pages, "page_size": size_label}

def render_preview_png(pdf_path: str, page_num: int = 0) -> bytes:
    doc = pymupdf.open(pdf_path)
    idx = max(0, min(page_num, len(doc) - 1))
    pix = doc[idx].get_pixmap(dpi=96)
    data = pix.tobytes("png")
    doc.close()
    return data

def parse_page_ranges(range_str: str, max_pages: int) -> list[int]:
    if not range_str or range_str.strip().lower() == "all":
        return list(range(max_pages))
    pages = set()
    for part in range_str.split(","):
        part = part.strip()
        if "-" in part:
            m = re.match(r"^(\d+)\s*-\s*(\d+)$", part)
            if m:
                start, end = int(m.group(1)), int(m.group(2))
                for p in range(max(1, start), min(max_pages, end) + 1):
                    pages.add(p - 1)
        elif part.isdigit():
            p = int(part)
            if 1 <= p <= max_pages:
                pages.add(p - 1)
    return sorted(pages) if pages else list(range(max_pages))

def merge_id_card_front_back(front_pdf: str, back_pdf: str, output_dir: str) -> str:
    out_path = os.path.join(output_dir, f"id_{uuid.uuid4().hex}.pdf")
    out_doc = pymupdf.open()
    a4 = out_doc.new_page(width=595, height=842)
    card_w, card_h = 242.6, 153.0
    x = (595 - card_w) / 2

    f_doc = pymupdf.open(front_pdf)
    a4.show_pdf_page(pymupdf.Rect(x, 120, x + card_w, 120 + card_h), f_doc, 0)
    f_doc.close()

    if back_pdf and os.path.exists(back_pdf):
        b_doc = pymupdf.open(back_pdf)
        a4.show_pdf_page(pymupdf.Rect(x, 310, x + card_w, 310 + card_h), b_doc, 0)
        b_doc.close()

    out_doc.save(out_path)
    out_doc.close()
    return out_path

def apply_nup_layout(src_pdf: str, nup: int, page_indices: list[int], output_dir: str) -> str:
    subset_path = os.path.join(output_dir, f"sub_{uuid.uuid4().hex}.pdf")
    src = pymupdf.open(src_pdf)
    sub = pymupdf.open()
    for idx in page_indices:
        if 0 <= idx < len(src):
            sub.insert_pdf(src, from_page=idx, to_page=idx)
    src.close()

    if nup not in (2, 4) or len(sub) == 0:
        sub.save(subset_path)
        sub.close()
        return subset_path

    nup_path = os.path.join(output_dir, f"nup_{uuid.uuid4().hex}.pdf")
    out = pymupdf.open()
    w, h = 595, 842
    slots = (
        [pymupdf.Rect(0, 0, w, h / 2), pymupdf.Rect(0, h / 2, w, h)]
        if nup == 2 else
        [pymupdf.Rect(0, 0, w / 2, h / 2), pymupdf.Rect(w / 2, 0, w, h / 2),
         pymupdf.Rect(0, h / 2, w / 2, h), pymupdf.Rect(w / 2, h / 2, w, h)]
    )
    for i in range(0, len(sub), nup):
        page = out.new_page(width=w, height=h)
        for s_idx, slot in enumerate(slots):
            if i + s_idx < len(sub):
                page.show_pdf_page(slot, sub, i + s_idx)
    sub.close()
    out.save(nup_path)
    out.close()
    return nup_path

def calculate_item_price(item: dict, rates: dict) -> float:
    copies = max(1, int(item.get("copies", 1)))
    nup = int(item.get("nup", 1))
    duplex = bool(item.get("duplex", False))
    color_mode = item.get("color_mode", "bw")
    paper_size = item.get("paper_size", "A4")
    is_id_card = bool(item.get("is_id_card", False))
    spiral = bool(item.get("spiral_binding", False))
    lamination = bool(item.get("lamination", False))
    total_pages = max(1, int(item.get("total_pages", 1)))

    if is_id_card:
        base = float(rates.get("id_card_merge", 10.0)) * copies
    else:
        selected = parse_page_ranges(item.get("page_range", "all"), total_pages)
        effective_pages = max(1, (len(selected) + nup - 1) // nup)

        if color_mode == "mixed":
            color_set = set(parse_page_ranges(item.get("color_pages", ""), total_pages))
            c_pages = len([p for p in selected if p in color_set])
            bw_pages = max(0, len(selected) - c_pages)
            c_sheets = (c_pages + 1) // 2 if duplex else c_pages
            bw_sheets = (bw_pages + 1) // 2 if duplex else bw_pages
            c_rate = rates["color_duplex"] if duplex else rates["color_single"]
            bw_rate = rates["bw_duplex"] if duplex else rates["bw_single"]
            base = (c_sheets * c_rate + bw_sheets * bw_rate) * copies
        elif color_mode == "color":
            sheets = (effective_pages + 1) // 2 if duplex else effective_pages
            rate = rates["color_duplex"] if duplex else rates["color_single"]
            base = sheets * rate * copies
        else:
            sheets = (effective_pages + 1) // 2 if duplex else effective_pages
            rate = rates["bw_duplex"] if duplex else rates["bw_single"]
            base = sheets * rate * copies

        if paper_size == "A3":
            base *= float(rates.get("a3_multiplier", 2.0))

    extras = 0.0
    if spiral:
        extras += float(rates.get("spiral_binding", 30.0)) * copies
    if lamination:
        extras += float(rates.get("lamination", 20.0)) * copies

    return round(base + extras, 2)
