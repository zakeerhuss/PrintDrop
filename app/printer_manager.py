import os
import platform
import subprocess
from app.pdf_engine import parse_page_ranges, apply_nup_layout, merge_id_card_front_back

BASE_DIR = os.environ.get("PRINTDROP_BASE_DIR", os.getcwd())

def list_installed_printers() -> list[str]:
    system = platform.system()
    printers = []
    try:
        if system == "Windows":
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", "Get-Printer | Select-Object -ExpandProperty Name"],
                text=True, timeout=8, stderr=subprocess.DEVNULL
            )
            printers = [line.strip() for line in out.splitlines() if line.strip()]
        else:
            out = subprocess.check_output(["lpstat", "-a"], text=True, timeout=8, stderr=subprocess.DEVNULL)
            printers = [line.split()[0] for line in out.splitlines() if line.strip()]
    except Exception:
        pass
    return printers

def find_sumatra() -> str | None:
    candidates = [
        os.path.join(BASE_DIR, "bin", "SumatraPDF.exe"),
        os.path.join(BASE_DIR, "SumatraPDF.exe"),
        r"C:\Program Files\SumatraPDF\SumatraPDF.exe",
        r"C:\Users\%USERNAME%\AppData\Local\SumatraPDF\SumatraPDF.exe",
    ]
    for path in candidates:
        expanded = os.path.expandvars(path)
        if os.path.exists(expanded):
            return expanded
    return None

def send_pdf_to_printer(pdf_path: str, printer_name: str, copies: int, duplex: bool, color: bool):
    system = platform.system()
    if not printer_name:
        raise RuntimeError("No target printer configured for this job type.")

    if system == "Windows":
        sumatra = find_sumatra()
        if not sumatra:
            raise RuntimeError("SumatraPDF.exe not found in /bin folder for silent Windows printing.")
        settings = [f"{copies}x", "duplex" if duplex else "simplex", "color" if color else "monochrome"]
        cmd = [sumatra, "-print-to", printer_name, "-print-settings", ",".join(settings), "-silent", pdf_path]
        subprocess.run(cmd, check=True, timeout=30)
    else:
        cmd = [
            "lp",
            "-d", printer_name,
            "-n", str(copies),
            "-o", "sides=two-sided-long-edge" if duplex else "sides=one-sided",
            "-o", f"ColorModel={'RGB' if color else 'Gray'}",
            pdf_path
        ]
        subprocess.run(cmd, check=True, timeout=30)

def execute_job_print(items: list[dict], settings: dict, processed_dir: str, override_printer: str = ""):
    bw_printer = override_printer or settings.get("printer_bw") or settings.get("printer_color")
    color_printer = override_printer or settings.get("printer_color") or bw_printer
    a3_printer = override_printer or settings.get("printer_a3") or color_printer or bw_printer

    for item in items:
        copies = max(1, int(item.get("copies", 1)))
        duplex = bool(item.get("duplex", False))
        nup = int(item.get("nup", 1))
        color_mode = item.get("color_mode", "bw")
        paper_size = item.get("paper_size", "A4")

        if item.get("is_id_card"):
            merged = merge_id_card_front_back(item["pdf_path"], item.get("back_pdf_path", ""), processed_dir)
            target = color_printer if color_mode != "bw" else bw_printer
            send_pdf_to_printer(merged, target, copies, False, color_mode != "bw")
            continue

        selected = parse_page_ranges(item.get("page_range", "all"), int(item["total_pages"]))

        if color_mode == "mixed":
            color_set = set(parse_page_ranges(item.get("color_pages", ""), int(item["total_pages"])))
            c_pages = [p for p in selected if p in color_set]
            bw_pages = [p for p in selected if p not in color_set]
            if bw_pages:
                bw_pdf = apply_nup_layout(item["pdf_path"], nup, bw_pages, processed_dir)
                send_pdf_to_printer(bw_pdf, a3_printer if paper_size == "A3" else bw_printer, copies, duplex, False)
            if c_pages:
                c_pdf = apply_nup_layout(item["pdf_path"], nup, c_pages, processed_dir)
                send_pdf_to_printer(c_pdf, a3_printer if paper_size == "A3" else color_printer, copies, duplex, True)
        else:
            final_pdf = apply_nup_layout(item["pdf_path"], nup, selected, processed_dir)
            is_color = (color_mode == "color")
            target = a3_printer if paper_size == "A3" else (color_printer if is_color else bw_printer)
            send_pdf_to_printer(final_pdf, target, copies, duplex, is_color)
