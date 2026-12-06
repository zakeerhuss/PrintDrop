🖨️ PrintDrop — Complete Setup & Free Permanent Link Guide
Welcome to PrintDrop! Follow this simple, step-by-step guide to set up your self-service Xerox & print portal on any Windows shop PC—with $0 monthly costs and no coding required.
Step 1: Download & Start PrintDrop (2 Minutes)
Go to the Releases page of this GitHub repository and download PrintDrop-Windows-Portable.zip.
Right-click the downloaded ZIP file and click Extract All (for example, to C:\PrintDrop).
(Optional — Recommended for Word/Excel & 1-Click Silent Printing):
For .docx, .xlsx, .pptx files: Install free LibreOffice.
For silent 1-click Windows printing: Download portable SumatraPDF (SumatraPDF.exe) and place it inside C:\PrintDrop\bin\SumatraPDF.exe.
Double-click PrintDrop.exe.
Your browser will automatically open the PrintDrop Admin Dashboard (http://127.0.0.1:8080/admin).
Step 2: Get a 100% Free Web Address (Domain)
To give your shop a permanent QR code that works on customers' mobile data (4G/5G) and never changes when your computer restarts, you need a domain name connected to Cloudflare.
Option A: 100% Free Domain (Zero Cost)
GitHub Student Developer Pack (If you have a student/college email):
Sign up free at education.github.com to get a free .me, .tech, or .live domain for 1 year from Namecheap or Name.com.
Free Subdomain Providers (No credit card required):
Services like Nic.eu.org (eu.org) or DuckDNS / FreeDNS let you register a free domain/subdomain. (Note: Cloudflare Named Tunnels require a root domain where you can set Nameservers, such as .eu.org or a cheap .in / .xyz domain).
Option B: Cheapest Permanent Domain (~₹99–₹150 / year)
If you want instant activation in 5 minutes for a commercial shop, buy a .xyz or .in domain (e.g., myxeroxshop.xyz) on Hostinger, Namecheap, or GoDaddy for around ₹99–₹150/year.
Step 3: Create Your Free Cloudflare Permanent Tunnel (3 Minutes)
Cloudflare acts as a secure, free bridge so customers can open your shop's upload page from anywhere without exposing your shop PC.
Add Your Domain to Cloudflare:
Sign up for a free account at dash.cloudflare.com.
Click Add a domain, enter your domain name, and select the Free ($0) plan.
Copy the 2 Cloudflare Nameservers shown on screen and paste them into your domain provider's DNS / Nameservers settings.
Wait ~10 minutes until Cloudflare shows Active.
Create the Tunnel & Copy the Secret Token:
Go to one.dash.cloudflare.com (Cloudflare Zero Trust — Free plan).
In the left menu, click Networks → Tunnels → Create a tunnel.
Select Cloudflared, name it printdrop, and click Save tunnel.
Look inside the command box on the screen and copy the long code starting with eyJhIjoi... (right after --token).
Connect Your Web Link to PrintDrop:
Click Next to go to Public Hostname and fill in:
Subdomain: print (your shop link becomes https://print.yourdomain.com)
Domain: Select your domain from the dropdown
Service Type: HTTP
URL: localhost:8080
Click Save tunnel.
Step 4: Activate Your Shop & Print Your Counter QR Poster
Open http://127.0.0.1:8080/admin and click ⚙️ Setup, Tunnel & WhatsApp.
Enter:
Shop Name: e.g., Sharma Xerox & Print Center
Merchant UPI ID: Your PhonePe Business / Paytm Business / GPay UPI ID (0% transaction fee)
Cloudflare Tunnel Token: Paste the eyJhIjoi... code from Step 3
Permanent Public URL: https://print.yourdomain.com
Printers: Select your B&W and Color printers from the dropdowns
Click Save & Activate Shop.
The top bar will turn green showing 🌐 Tunnel Active.
Click Print QR Poster in the top-right corner, print it out, and paste it on your counter!
Bonus: No-Internet / Offline Shop Wi-Fi Mode
Even if your shop's internet disconnects, PrintDrop still works over your local shop Wi-Fi!
On the Print QR Poster, PrintDrop prints both your Permanent Public QR and your Local Shop Wi-Fi Address (e.g., http://192.168.1.10:8080) so customers connected to your shop Wi-Fi can keep printing without interruption.
