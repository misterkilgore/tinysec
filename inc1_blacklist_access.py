import json
import random
import time
import requests
import logging
from datetime import datetime
from pathlib import Path

# ================== CONFIGURAZIONE ==================
N8N_WEBHOOK_URL = "http://localhost:5678/webhook-test/access_monitor"  # Cambia con il tuo webhook n8n
LOG_FILE = "access_monitor.log"
BLACKLIST_FILE = "blacklist.txt"
PROBABILITY_BLACKLIST = 0.3  # 30% di probabilità di generare un accesso da IP in blacklist
SLEEP_INTERVAL = 10  # secondi tra un evento e l'altro (simula arrivo log in tempo reale)

# Lista di IP "normali" (simula dipendenti, collaboratori, etc.)
NORMAL_IPS = [
    "192.168.1.101",
    "192.168.1.102",
    "192.168.1.103",
    "87.12.34.56",
    "95.45.23.11"
]

# Nomi utente di esempio
USERS = ["mario_rossi", "luca_bianchi", "admin", "cliente_zjl", "extern_geometra"]
SERVICES = ["VPN", "Webmail", "Portale_clienti", "RDP", "FTP"]

# ================== INIZIALIZZAZIONE LOGGING ==================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)

# ================== FUNZIONI ==================
def load_blacklist():
    """Carica la blacklist da file .txt (un IP per riga)"""
    if not Path(BLACKLIST_FILE).exists():
        logging.error(f"File blacklist {BLACKLIST_FILE} non trovato. Crealo con IP malvagi.")
        return []
    with open(BLACKLIST_FILE, "r") as f:
        return [line.strip() for line in f if line.strip()]

def generate_event():
    """Genera un evento di accesso (normale o da blacklist)"""
    blacklist = load_blacklist()
    use_blacklist = random.random() < PROBABILITY_BLACKLIST

    if use_blacklist and blacklist:
        source_ip = random.choice(blacklist)
    else:
        source_ip = random.choice(NORMAL_IPS)

    event = {
        "timestamp": datetime.now().isoformat(),
        "user": random.choice(USERS),
        "source_ip": source_ip,
        "service": random.choice(SERVICES),
        "blocklisted": use_blacklist and source_ip in blacklist,
        "success": random.random() < 0.2 if use_blacklist else random.random() < 0.95  # se blacklist, più probabile fallimento
    }
    return event

def write_log(event):
    """Scrive l'evento nel file di log locale (formato JSON riga)"""
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(event) + "\n")
    logging.info(f"Evento registrato: {event['source_ip']} - {event['user']} - blacklist={event['blocklisted']}")

def send_to_n8n(event):
    """Invia l'evento a n8n via webhook POST"""
    try:
        response = requests.post(
            N8N_WEBHOOK_URL,
            json=event,
            headers={"Content-Type": "application/json"},
            timeout=5
        )
        if response.status_code == 200:
            logging.info(f"Inviato a n8n (status {response.status_code})")
        else:
            logging.warning(f"Risposta n8n non 200: {response.status_code}")
    except requests.exceptions.RequestException as e:
        logging.error(f"Errore invio a n8n: {e}")

# ================== MAIN LOOP ==================
if __name__ == "__main__":
    logging.info(f"Simulazione accessi avviata. Probabilità blacklist: {PROBABILITY_BLACKLIST*100}%")
    logging.info(f"Invio eventi a n8n su: {N8N_WEBHOOK_URL}")
    logging.info(f"Log locale: {LOG_FILE}")

    try:
        while True:
            event = generate_event()
            write_log(event)
            send_to_n8n(event)
            time.sleep(SLEEP_INTERVAL)
    except KeyboardInterrupt:
        logging.info("Simulazione interrotta dall'utente.")