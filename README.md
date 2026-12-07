# PrintDrop

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Zero-Cloud, Open-Source Self-Service Xerox & Print Shop Portal (Web QR + Free WhatsApp Bot + Zero-Fee UPI + Auto Data Deletion)**

PrintDrop turns any Windows, macOS, or Linux shop PC into a self-service print kiosk—with **$0 cloud hosting costs**, **$0 payment gateway fees**, **permanent QR posters** via free Cloudflare Named Tunnels, **optional WhatsApp forwarding**, **direct GPay / PhonePe / Paytm UPI deep links**, and **automatic multi-printer routing**.

---

## 1-Click Windows Installation (For Shop Owners — No Coding Required)

1. Go to the [**Releases**](../../releases) page on the right side of this GitHub repository and download **`PrintDrop-Windows-Portable.zip`** (or **`PrintDrop.exe`**).
2. Extract the ZIP folder (e.g., to `C:\PrintDrop`).
3. *(Optional for Office & Silent Printing)*:
   - Install free **LibreOffice** (`libreoffice.org`) to auto-convert `.docx`, `.xlsx`, and `.pptx` files.
   - Download portable **`SumatraPDF.exe`** (`sumatrapdfreader.org`) and place it inside `C:\PrintDrop\bin\SumatraPDF.exe` for 1-click silent printing.
4. Double-click **`PrintDrop.exe`** — your browser opens automatically to **`http://127.0.0.1:8080/admin`** with the **Setup Wizard**.
5. Enter your **Shop Name**, **Merchant UPI ID** (PhonePe Business / Paytm Business / GPay Business), **Cloudflare Tunnel Token + Public URL** (for a permanent counter QR code that never changes), and map your printers.
6. Click **Print QR Poster**, laminate it, and paste it on your shop counter!

---

## Run from Source (macOS / Linux / Windows)

```bash
git clone https://github.com/YOUR_USERNAME/PrintDrop.git
cd PrintDrop
python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
python run_printdrop.py
```

*(Optional for Free Local WhatsApp QR Pairing)*: Run `pip install neonize` before starting `run_printdrop.py`.

See **`LAUNCH_GUIDE.md`** for full Cloudflare Named Tunnel and WhatsApp pairing steps.

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

```text
MIT License

Copyright (c) 2026 [Your Name / PrintDrop Contributors]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
