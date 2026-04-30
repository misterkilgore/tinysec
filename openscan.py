import streamlit as st
import pandas as pd
import plotly.express as px
import nmap
import time
from datetime import datetime

# --- Configurazione della Pagina ---
st.set_page_config(page_title="VulnScanX - Emulatore OpenVAS", layout="wide")
st.title("🛡️ VulnScanX: Emulatore OpenVAS per Laboratorio")
st.caption("Simula una scansione di vulnerabilità su Metasploitable-2 (solo per uso didattico).")

# --- Funzioni Core (Il Motore dello Scanner) ---
def run_nmap_scan(target: str):
    """
    Esegue una scansione Nmap aggressiva per ottenere le versioni dei servizi.
    """
    nm = nmap.PortScanner()
    # --version-intensity 9 forza Nmap a provare più probe per rilevare la versione esatta
    # -T4 per velocità accettabile in laboratorio
    scan_args = '-sV --version-intensity 9 -T4'
    scan_result = nm.scan(hosts=target, arguments=scan_args)
    port_list = []

    try:
        for proto in nm[target].all_protocols():
            lport = nm[target][proto].keys()
            for port in lport:
                service_info = nm[target][proto][port]
                # Stampa di debug (puoi rimuovere il commento per vedere nei log del terminale)
                # print(f"DEBUG: Port {port} -> service: {service_info.get('name')} version: {service_info.get('version')}")
                port_list.append({
                    'port': port,
                    'protocol': proto,
                    'service': service_info.get('name', 'unknown').lower(),
                    'version': service_info.get('version', '').strip(),
                    'state': service_info.get('state', 'unknown')
                })
        return port_list, f"Scansione completata su {target}"
    except KeyError:
        return [], f"Host {target} non raggiungibile o nessuna porta aperta."

def simulate_vulnerability_assessment(service_port: int, service_name: str, version_str: str):
    """
    Correla i servizi di Metasploitable-2 ai relativi CVE noti e fornisce note sull'exploit.
    Migliorata per gestire casi di versione 'unknown'.
    """
    cve_list = []
    risk_level = "INFO"
    exploit_note = ""
    service_lower = service_name.lower()
    version_lower = version_str.lower()

    # --- FTP (vsftpd 2.3.4) ---
    # Condizione 1: versione esplicita trovata
    if service_port == 21 and ('vsftpd' in service_lower or 'ftp' in service_lower):
        if '2.3.4' in version_lower:
            cve_list.append("CVE-2011-2523")
            risk_level = "CRITICAL"
            exploit_note = "Metasploit: exploit/unix/ftp/vsftpd_234_backdoor (shell root diretta!)"
        elif version_lower == '' or version_lower == 'unknown':
            # Anche se la versione non è stata rilevata, su Metasploitable è quasi certamente vsftpd 2.3.4
            cve_list.append("CVE-2011-2523 (presunto)")
            risk_level = "CRITICAL"
            exploit_note = "Versione non rilevata con precisione, ma su Metasploitable 2 è vsftpd 2.3.4. Exploit: exploit/unix/ftp/vsftpd_234_backdoor"

    # --- Telnet (Permette login anonimo) ---
    if service_port == 23:
        cve_list.append("CWE-319")
        risk_level = "HIGH"
        exploit_note = "Login anonimo spesso abilitato. Possibile brute‑force su credenziali deboli."

    # --- Samba / SMB (Samba 3.x) ---
    if service_port in [139, 445] and 'samba' in service_lower:
        if version_lower.startswith('3.') or version_lower == '':
            cve_list.append("CVE-2007-2447")
            risk_level = "CRITICAL"
            exploit_note = "Metasploit: exploit/multi/samba/usermap_script"

    # --- Backdoor Root (porta 1524) ---
    if service_port == 1524:
        cve_list.append("BACKDOOR-ROOT")
        risk_level = "CRITICAL"
        exploit_note = "Shell root senza autenticazione. Connessione netcat diretta."

    # --- UnrealIRCd (Porta 6667) ---
    if service_port == 6667:
        cve_list.append("CVE-2010-2075")
        risk_level = "CRITICAL"
        exploit_note = "Metasploit: exploit/unix/irc/unreal_ircd_3281_backdoor"

    # --- Java RMI (Porta 1099) ---
    if service_port == 1099:
        cve_list.append("CVE-2011-3556")
        risk_level = "HIGH"
        exploit_note = "RMI Registry lookup exploit. Possibile esecuzione codice remoto."

    return cve_list, risk_level, exploit_note

# --- Interfaccia Utente (Streamlit) ---
col1, col2 = st.columns([1, 2])

with col1:
    st.header("🎯 Configurazione Target")
    target_ip = st.text_input("Indirizzo IP di Metasploitable-2:", "192.168.1.10")
    scan_button = st.button("▶️ Avvia Scansione", type="primary")
    st.divider()
    st.info(
        """
        **🧪 Istruzioni per il laboratorio:**
        1. Avvia la VM **Metasploitable-2**.
        2. Inserisci il suo IP nel campo qui sopra.
        3. Clicca su **Avvia Scansione**.
        4. Analizza i risultati e le vulnerabilità simulate.
        """
    )
    st.warning(
        """
        **🎓 Nota sulla backdoor FTP (vsftpd 2.3.4)**
        Se la scansione rileva il servizio FTP sulla porta 21, potrai dimostrare l'exploit
        con Metasploit Framework:
        `exploit/unix/ftp/vsftpd_234_backdoor`
        """
    )

# Stato della sessione per memorizzare i risultati
if 'scan_results' not in st.session_state:
    st.session_state.scan_results = None

if scan_button:
    if not target_ip:
        st.error("❌ Inserire un indirizzo IP valido.")
    else:
        with st.spinner(f"🔍 Scansione di {target_ip} in corso (fingerprinting aggressivo)..."):
            start_time = time.time()
            ports, message = run_nmap_scan(target_ip)
            if not ports:
                st.error(f"⚠️ {message}")
                st.session_state.scan_results = None
            else:
                report = []
                st.session_state.scan_results = []

                for p in ports:
                    cves, risk, note = simulate_vulnerability_assessment(p['port'], p['service'], p['version'])
                    report_entry = {
                        "Port": p['port'],
                        "Protocollo": p['protocol'].upper(),
                        "Servizio": p['service'].title(),
                        "Versione": p['version'] if p['version'] else "sconosciuta",
                        "CVE / ID": ", ".join(cves) if cves else "Nessuno negli archivi simulati",
                        "Gravità": risk,
                        "Exploit Note": note,
                        "Stato": "Vulnerabile" if cves else "Sconosciuto"
                    }
                    report.append(report_entry)
                    st.session_state.scan_results.append(report_entry)

                elapsed_time = time.time() - start_time
                st.success(f"✅ Scansione completata in {elapsed_time:.2f} secondi.")

# Visualizzazione dei Risultati
if st.session_state.scan_results:
    df = pd.DataFrame(st.session_state.scan_results)
    with col2:
        st.header("📊 Report delle Vulnerabilità (Simulato)")
        st.caption("Risultati basati su servizi noti di Metasploitable-2")
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Banner specifico per FTP backdoor
        ftp_vuln = df[(df['Port'] == 21) & (df['Gravità'].str.contains('CRITICAL'))]
        if not ftp_vuln.empty:
            st.success("🎯 **Backdoor FTP rilevata!** Usa Metasploit: `exploit/unix/ftp/vsftpd_234_backdoor` per una shell di root.")

        # Grafico a torta per la distribuzione della gravità
        st.divider()
        st.subheader("📈 Severità delle Vulnerabilità Rilevate")
        severity_counts = df[df['Gravità'] != 'INFO']['Gravità'].value_counts().reset_index()
        severity_counts.columns = ['Gravità', 'Numero']

        color_map = {"CRITICAL": "#D32F2F", "HIGH": "#F57C00", "MEDIUM": "#FBC02D", "LOW": "#388E3C"}
        fig = px.pie(severity_counts, values='Numero', names='Gravità', color='Gravità', color_discrete_map=color_map)
        fig.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig, use_container_width=True)

        # Esporta report
        st.subheader("📄 Esporta il Report")
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="⬇️ Scarica Report CSV",
            data=csv,
            file_name=f"vulnscanx_report_{target_ip}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
        )
else:
    with col2:
        st.header("📊 Report delle Vulnerabilità (Simulato)")
        st.info("Inserisci un IP e avvia la scansione per visualizzare i risultati.")