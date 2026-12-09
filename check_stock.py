import os
import time
import random
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests

URL = "https://www.playstation.com/it-it/ps5/ps5-pro/buy-now/?smcid=pdc%3Ait-it%3Aweb-pdc-ps5-ps5-pro%3Abuttonblock-buy-now"
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()


HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "it-IT,it;q=0.9,en-US;q=0.8",
    "Cache-Control": "no-cache"
}

NON_DISPONIBILE = ["scorte attualmente esaurite", "non disponibile", "esaurite", "out of stock"]
DISPONIBILE = ["aggiungi al carrello", "acquista ora", "add to cart"]



class MiniServer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Monitor PS5 Pro attivo!")
    def log_message(self, format, *args):
        pass

def avvia_server_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), MiniServer).serve_forever()

def notifica(msg):
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            data={"chat_id": TELEGRAM_CHAT_ID, "text": msg},
            timeout=10
        )
        print(f"Risposta Telegram: {r.status_code} {r.text}", flush=True)

    except Exception as e:
        print(f"Errore Telegram: {e}", flush=True)

def avvia():
    threading.Thread(target=avvia_server_web, daemon=True).start()
    session = requests.Session()
    session.headers.update(HEADERS)
    gia_avvisato = False
    errori_blocco = 0

    print("Monitoraggio avviato...", flush=True)
    notifica("🤖 Monitor PS5 Pro attivo! Controllo ogni 60 secondi.")

    while True:
        try:
            r = session.get(URL, timeout=15)

            if r.status_code in (403, 429):
                errori_blocco += 1
                print(f"Blocco temporaneo ({r.status_code}). Pausa 3 minuti...", flush=True)
                if errori_blocco == 3:
                    notifica("⚠️ Sony sta rallentando le richieste, attendo qualche minuto.")
                time.sleep(180)
                continue

            r.raise_for_status()
            errori_blocco = 0
            testo = r.text.lower()

            ha_si = any(p in testo for p in DISPONIBILE)
            ha_no = any(p in testo for p in NON_DISPONIBILE)

            if ha_si and not ha_no:
                if not gia_avvisato:
                    notifica(f"🚨 PS5 PRO DISPONIBILE SU PS DIRECT!\nCorri qui: {URL}")
                    gia_avvisato = True
                    print("DISPONIBILE! Messaggio inviato.", flush=True)
            else:
                gia_avvisato = False
                print("Ancora esaurita.", flush=True)

        except Exception as e:
            print(f"Errore controllo: {e}", flush=True)

        time.sleep(random.uniform(50, 70))

if __name__ == "__main__":
    avvia()
