# PrintDrop — Complete Setup, Cloudflare Tunnel & Release Guide

## 1. Make Your Shop Live with a Permanent Counter QR Code ($0 Free)

1. Sign up free at https://one.dash.cloudflare.com/
2. Go to **Networks → Tunnels → Create a tunnel**, choose **Cloudflared**, name it `printdrop`, and copy the **Tunnel Token** (`eyJhIjoi...`).
3. Under **Public Hostname**, map your subdomain (e.g., `print.yourshop.com`) to Service Type **`HTTP`** and URL **`localhost:8080`**.
4. Open PrintDrop's **Setup, Tunnel & WhatsApp** modal, paste the **Tunnel Token** and **Permanent Public URL** (`https://print.yourshop.com`), and click **Save & Activate Shop**.
5. Click **Print QR Poster** in the top bar—your QR code is now permanent across reboots and internet reconnects.

## 2. Optional WhatsApp Print Bot ($0 Free)

1. **Local WhatsApp Web Bridge (`neonize`):**
   - Enable **WhatsApp Print Bot** in the Setup Wizard and scan the QR code using a dedicated shop WhatsApp Business phone (`Linked Devices`).
   - Customers who forward PDFs, Word docs, or photos to your shop's WhatsApp number receive an instant pre-loaded cart link (`https://yourshop.com/?session=WA-XXXX`) and automated Job ID (`XRX-101`) + pickup notifications.
2. **Official Meta WhatsApp Cloud API (Optional):**
   - Point your Meta Developer webhook to `https://yourshop.com/api/whatsapp/webhook` and enter your Phone Number ID, Verify Token, and Access Token in the Setup Wizard.

## 3. Auto-Build Windows `.exe` on GitHub

Whenever you push a version tag (`v1.0.0`, `v1.1.0`, etc.), `.github/workflows/release.yml` automatically builds **`PrintDrop.exe`** and **`PrintDrop-Windows-Portable.zip`** (with `cloudflared.exe` pre-bundled) and attaches them to your GitHub **Releases** page:
```bash
git tag v1.0.0
git push origin v1.0.0
```
