# 🖨️ PrintDrop — Complete Setup & Free Permanent Link Guide

Welcome to **PrintDrop**! Follow this step-by-step guide to set up your self-service Xerox & print portal on any Windows shop PC—with **$0 monthly costs** and **no coding required**.

---

## Step 1: Download & Start PrintDrop (2 Minutes)

1. Go to the **Releases** page of this GitHub repository and download `PrintDrop-Windows-Portable.zip`.
2. Right-click the downloaded ZIP file and click **Extract All** (for example, to `C:\PrintDrop`).
3. **(Optional — Recommended for Word/Excel & 1-Click Silent Printing):**
   * **For `.docx`, `.xlsx`, `.pptx` files:** Install free [LibreOffice](https://www.libreoffice.org/).
   * **For silent 1-click Windows printing:** Download portable [SumatraPDF](https://www.sumatrapdfreader.org/) (`SumatraPDF.exe`) and place it inside `C:\PrintDrop\bin\SumatraPDF.exe`.
4. Double-click `PrintDrop.exe`.
   * Your browser will automatically open the **PrintDrop Admin Dashboard** at `http://127.0.0.1:8080/admin`.

---

## Step 2: Get a 100% Free Web Address (Domain)

To give your shop a permanent QR code that works on customers' mobile data (4G/5G) and never changes when your computer restarts, you need a domain name connected to Cloudflare.

### Option A: 100% Free Domain (Zero Cost)
* **GitHub Student Developer Pack** *(if you have a student/college email)*:
  Sign up free at [education.github.com](https://education.github.com) to get a free `.me`, `.tech`, or `.live` domain for 1 year from Namecheap or Name.com.
* **Free Subdomain Providers** *(no credit card required)*:
  Services like **Nic.eu.org** (`eu.org`), **DuckDNS**, or **FreeDNS** let you register a free domain/subdomain.

> [!NOTE]
> Cloudflare Named Tunnels require a root domain where you can set custom Nameservers (such as `.eu.org` or a low-cost `.in` / `.xyz` domain).

### Option B: Cheapest Permanent Domain (~₹99–₹150 / year)
* If you want instant activation in 5 minutes for a commercial shop, buy a `.xyz` or `.in` domain (e.g., `testshop.xyz`) on **Hostinger**, **Namecheap**, or **GoDaddy** for around ₹99–₹150/year.

---

## Step 3: Create Your Free Cloudflare Permanent Tunnel (3 Minutes)

Cloudflare acts as a secure, free bridge so customers can open your shop's upload page from anywhere without exposing your shop PC.

### 1. Add Your Domain to Cloudflare
1. Sign up for a free account at [dash.cloudflare.com](https://dash.cloudflare.com).
2. Click **Add a domain**, enter your domain name, and select the **Free ($0)** plan.
3. Copy the **2 Cloudflare Nameservers** shown on screen and paste them into your domain provider's **DNS / Nameservers** settings.
4. Wait ~10 minutes until Cloudflare shows **Active**.

### 2. Create the Tunnel & Copy the Secret Token
1. Go to [one.dash.cloudflare.com](https://one.dash.cloudflare.com) (Cloudflare Zero Trust — Free plan).
2. In the left menu, navigate to **Networks → Tunnels → Create a tunnel**.
3. Select **Cloudflared**, name it `printdrop`, and click **Save tunnel**.
4. Look inside the command box on the screen and copy the long token starting with `eyJhIjoi...` (located right after `--token`).

### 3. Connect Your Web Link to PrintDrop
1. Click **Next** to go to **Public Hostname** and fill in the following details:

   | Field | Value |
   | :--- | :--- |
   | **Subdomain** | `print` *(your shop link becomes `https://print.testshop.xyz`)* |
   | **Domain** | Select your domain from the dropdown |
   | **Service Type** | `HTTP` |
   | **URL** | `localhost:8080` |

2. Click **Save tunnel**.

---

## Step 4: Activate Your Shop & Print Your Counter QR Poster

1. Open `http://127.0.0.1:8080/admin` and click **⚙️ Setup, Tunnel & WhatsApp**.
2. Fill in your shop details:
   * **Shop Name:** e.g., `TestShop`
   * **Merchant UPI ID:** Your PhonePe Business / Paytm Business / GPay UPI ID *(0% transaction fee)*
   * **Cloudflare Tunnel Token:** Paste the `eyJhIjoi...` token from Step 3
   * **Permanent Public URL:** `https://print.testshop.xyz`
   * **Printers:** Select your B&W and Color printers from the dropdowns
3. Click **Save & Activate Shop**.
   * The top bar will turn green showing **🌐 Tunnel Active**.
4. Click **Print QR Poster** in the top-right corner, print it out, and paste it on your counter!

---

## 📶 Bonus: No-Internet / Offline Shop Wi-Fi Mode

> [!TIP]
> Even if your shop's internet disconnects, PrintDrop still works over your local shop Wi-Fi!

On the **Print QR Poster**, PrintDrop prints both your **Permanent Public QR** and your **Local Shop Wi-Fi Address** (e.g., `http://192.168.1.10:8080`) so customers connected to your shop Wi-Fi can keep printing without interruption.
