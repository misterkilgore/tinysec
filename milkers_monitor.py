import streamlit as st
import pandas as pd
from datetime import datetime
import random
import time

# Configurazione della pagina
st.set_page_config(
    page_title="MILKERS Security Dashboard",
    page_icon="🥛",
    layout="wide"
)

st.title("🥛 MILKERS Inc. - Security Monitoring Dashboard")
st.markdown("### Panoramica della Sicurezza degli Asset")

# 1. SEZIONE METRICHE KPI (in alto)
col1, col2, col3, col4 = st.columns(4)

# Simula il numero di asset per categoria (dall'inventario)
total_assets = 7  # Dai nostri asset di esempio
critical_assets = 3  # plc-01, iot-sens-05, srv-log-01

col1.metric("Totale Asset Monitorati", total_assets)
col2.metric("Asset Critici", critical_assets, delta="Alta Priorità")
col3.metric("Eventi di Sicurezza (ultime 24h)", "12", delta="+3 rispetto alla media")
col4.metric("Connessioni VPN Remote Attive", "2", delta="Manutentori esterni collegati")

st.divider()

# 2. SEZIONE TABELLA INTERATTIVA (Asset e connettività)
st.subheader("📋 Inventario Asset e Connettività")
asset_data = {
    "ID Asset": ["plc-01", "iot-sens-05", "srv-log-01", "pc-admin-01", "vpn-gw-01", "fw-01"],
    "Nome": ["Silo-Control-Unit", "Temp-Sensor-Fermentazione", "Logistics-DB", "Workstation-Contabilita", "VPN Gateway", "Perimeter Firewall"],
    "IP": ["192.168.10.50", "192.168.10.101", "10.0.0.10", "192.168.20.15", "172.16.0.1", "10.0.0.254"],
    "VLAN": ["OT-Production (10)", "OT-Production (10)", "Server-Farm (30)", "IT-Office (20)", "VPN Access (172.16.0.0/24)", "Perimeter"],
    "Stato Connettività": ["🟢 Attivo", "🟢 Attivo", "🟢 Attivo", "🟡 Limitato", "🟢 Attivo", "🟢 Attivo"],
    "Ultimo Log Security": ["2024-05-20 10:23:45", "2024-05-20 10:45:12", "2024-05-20 11:02:30", "2024-05-20 09:15:22", "2024-05-20 11:30:01", "2024-05-20 11:28:15"]
}
df_assets = pd.DataFrame(asset_data)
st.dataframe(df_assets, use_container_width=True)

# 3. SEZIONE GRAFICI (Semplici statistiche)
st.subheader("📊 Statistiche Connessioni di Rete")

# Creiamo dei dati di esempio per i collegamenti OSPITATI tra VLAN e IP
connection_data = pd.DataFrame({
    'Connessione': ['OT → Server', 'IT → Cloud', 'VPN → OT', 'Server → Cloud', 'IT → OT (🔥 Bloccato!)'],
    'Conteggio': [7, 15, 3, 22, 2]
})
st.bar_chart(connection_data, x='Connessione', y='Conteggio')

st.subheader("⚠️ Ultimi Eventi di Sicurezza (Alert)")
alert_data = {
    "Timestamp": ["2024-05-20 11:35:22", "2024-05-20 10:58:11", "2024-05-20 09:44:03"],
    "Evento": ["Tentativo di accesso non autorizzato (IT → OT)", "Login VPN riuscito (Manutentore Esterno)", "Policy Firewall Aggiornata"],
    "Severità": ["🔴 Alta", "🟡 Media", "🟢 Bassa"],
    "Sorgente": ["192.168.20.15 (pc-admin-01)", "79.42.31.87 (IP Remoto)", "admin@local"]
}
df_alerts = pd.DataFrame(alert_data)
st.dataframe(df_alerts, use_container_width=True)

st.caption("Dati in tempo reale aggiornati ogni 30 secondi (simulazione laboratorio).")