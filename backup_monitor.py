import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go

# ------------------------------------------------------------
# Configurazione pagina
# ------------------------------------------------------------
st.set_page_config(page_title="Monitoraggio Backup", page_icon="💾", layout="wide")
st.title("💾 Dashboard Monitoraggio Backup")
st.markdown("*Simulazione dello stato dei backup aziendali con rilevazione di anomalie*")

# ------------------------------------------------------------
# Asset di backup (risorse da proteggere)
# ------------------------------------------------------------
ASSET_BACKUP = {
    "Server Progetti": {"tipo": "VM", "rpo_ore": 24, "rto_ore": 6, "dimensione_gb_normale": 85},
    "NAS Disegni": {"tipo": "File Server", "rpo_ore": 12, "rto_ore": 3, "dimensione_gb_normale": 210},
    "DB Pratiche": {"tipo": "Database", "rpo_ore": 6, "rto_ore": 2, "dimensione_gb_normale": 45},
    "Posta Elettronica": {"tipo": "Mail", "rpo_ore": 24, "rto_ore": 4, "dimensione_gb_normale": 30}
}

# ------------------------------------------------------------
# Generazione dati finti con anomalie (ultimi 15 giorni)
# ------------------------------------------------------------
@st.cache_data(ttl=120)
def genera_dati_backup():
    oggi = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    date = [oggi - timedelta(days=i) for i in range(15, -1, -1)]
    records = []
    
    # Anomalie predefinite (per rendere la demo significativa)
    # (nome_asset, giorno_offset, tipo_anomalia)
    anomalie_programmate = [
        ("Server Progetti", 2, "fallito"),      # 2 giorni fa fallito
        ("Server Progetti", 10, "troppo_lungo"),
        ("NAS Disegni", 5, "fallito"),
        ("NAS Disegni", 12, "dimensione_anomala"),
        ("DB Pratiche", 1, "troppo_lungo"),
        ("DB Pratiche", 8, "fallito"),
        ("Posta Elettronica", 14, "fallito")
    ]
    
    for asset, info in ASSET_BACKUP.items():
        for i, giorno in enumerate(date):
            dimensione_norm = info["dimensione_gb_normale"]
            durata_norm_min = dimensione_norm * 1.2   # ~ 1 min per GB circa
            # baseline con rumore
            dimensione = np.random.normal(dimensione_norm, dimensione_norm*0.1)
            durata_min = np.random.normal(durata_norm_min, durata_norm_min*0.15)
            stato = "successo"
            note = ""
            
            # Controllo anomalie programmate
            giorno_offset = (oggi - giorno).days
            for (a, offset, tipo) in anomalie_programmate:
                if a == asset and offset == giorno_offset:
                    if tipo == "fallito":
                        stato = "fallito"
                        note = "Backup fallito (errore connettività)"
                        dimensione = 0
                        durata_min = 0
                    elif tipo == "troppo_lungo":
                        stato = "successo_con_anomalia"
                        durata_min = durata_min * 4.5
                        note = "Durata eccessiva (> 4x media)"
                    elif tipo == "dimensione_anomala":
                        stato = "successo_con_anomalia"
                        dimensione = dimensione * 3.2
                        note = "Dimensione anomala (+200%)"
            
            # Assicura valori positivi
            dimensione = max(0, round(dimensione, 1))
            durata_min = max(0, round(durata_min, 1))
            
            records.append({
                "data": giorno,
                "asset": asset,
                "tipo_asset": info["tipo"],
                "stato": stato,
                "dimensione_gb": dimensione,
                "durata_minuti": durata_min,
                "rpo_ore": info["rpo_ore"],
                "rto_ore": info["rto_ore"],
                "note": note
            })
    
    df = pd.DataFrame(records)
    return df

df = genera_dati_backup()

# ------------------------------------------------------------
# KPI principali
# ------------------------------------------------------------
ultimo_giorno = df["data"].max()
df_ultimo = df[df["data"] == ultimo_giorno]
successi_oggi = len(df_ultimo[df_ultimo["stato"] == "successo"])
falliti_oggi = len(df_ultimo[df_ultimo["stato"] == "fallito"])
anomalie_oggi = len(df_ultimo[df_ultimo["stato"] == "successo_con_anomalia"])
media_rpo_rispettato = ((df_ultimo["stato"] != "fallito").mean() * 100)

col1, col2, col3, col4 = st.columns(4)
col1.metric("✅ Backup riusciti oggi", successi_oggi)
col2.metric("❌ Backup falliti oggi", falliti_oggi, delta="allarme" if falliti_oggi>0 else None)
col3.metric("⚠️ Anomalie rilevate oggi", anomalie_oggi)
col4.metric("📊 RPO rispettato (oggi)", f"{media_rpo_rispettato:.0f}%")

# ------------------------------------------------------------
# Filtro laterale
# ------------------------------------------------------------
st.sidebar.header("Filtri")
asset_scelti = st.sidebar.multiselect("Seleziona asset", options=ASSET_BACKUP.keys(), default=list(ASSET_BACKUP.keys()))
mostra_solo_falliti = st.sidebar.checkbox("Mostra solo backup falliti o con anomalie")
st.sidebar.info("""
**📘 Legenda anomalie**  
- **Fallito** → nessuna copia di backup disponibile  
- **Durata eccessiva** → rischia di violare RPO  
- **Dimensione anomala** → possibile corruzione o dati extra inaspettati
""")

if mostra_solo_falliti:
    df = df[df["stato"] != "successo"]

if asset_scelti:
    df = df[df["asset"].isin(asset_scelti)]

# ------------------------------------------------------------
# Grafico timeline stato backup
# ------------------------------------------------------------
st.subheader("📅 Cronologia stato backup (ultimi 15 giorni)")
fig_stati = px.scatter(df, x="data", y="asset", color="stato",
                       symbol="stato", size="durata_minuti",
                       color_discrete_map={"successo": "green", 
                                           "fallito": "red", 
                                           "successo_con_anomalia": "orange"},
                       hover_data=["dimensione_gb", "durata_minuti", "note"],
                       title="Stato dei backup per asset")
fig_stati.update_layout(height=400)
st.plotly_chart(fig_stati, use_container_width=True)

# ------------------------------------------------------------
# Grafico dimensione vs durata con anomalie evidenziate
# ------------------------------------------------------------
st.subheader("📊 Analisi dimensioni / durata (anomalie in evidenza)")
fig_scatter = px.scatter(df, x="dimensione_gb", y="durata_minuti", 
                         color="stato", size="dimensione_gb",
                         facet_col="asset", facet_col_wrap=2,
                         hover_name="data",
                         color_discrete_map={"successo": "green", 
                                             "fallito": "red", 
                                             "successo_con_anomalia": "orange"},
                         title="Ogni punto = un backup. Anomalie = fuori dalla nuvola normale")
st.plotly_chart(fig_scatter, use_container_width=True)

# ------------------------------------------------------------
# Tabella dettaglio ultimi backup + violazioni RPO
# ------------------------------------------------------------
st.subheader("📋 Dettaglio ultimi backup (più recenti per asset)")
df_ultimi = df.sort_values("data", ascending=False).groupby("asset").head(3)
st.dataframe(df_ultimi[["data", "asset", "stato", "dimensione_gb", "durata_minuti", "note"]], use_container_width=True)

# ------------------------------------------------------------
# Simulazione di violazioni RTO/RPO (solo esempi didattici)
# ------------------------------------------------------------
st.markdown("---")
st.markdown("""
### 🎯 Perché il monitoraggio dei backup è critico per uno studio di geometri

| Asset di backup | RPO (obiettivo perdita max) | RTO (tempo max ripristino) | Rischio se fallisce |
|----------------|-----------------------------|----------------------------|---------------------|
| Server Progetti (disegni CAD) | 24 ore | 6 ore | Perdita di giorni di lavoro, ritardo consegne |
| NAS Disegni storici | 12 ore | 3 ore | Perdita di documenti legali, richieste risarcimento |
| DB Pratiche clienti | 6 ore | 2 ore | Violazione privacy? No, ma perdita referenze tecniche |
| Posta Elettronica | 24 ore | 4 ore | Mancata comunicazione con clienti e fornitori |

Le **anomalie** nella dashboard (pallini arancioni/rossi) segnalano:
- **Backup fallito** → azienda a rischio perdita dati.
- **Durata eccessiva** → il backup non termina entro la finestra temporale, espone a buco di protezione.
- **Dimensione anomala** → possibile malware che cifra file (ransomware) o dati duplicati.

Con questa dashboard i non esperti possono immediatamente vedere **quali asset sono protetti male** e intervenire.
""")