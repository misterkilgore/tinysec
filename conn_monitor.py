import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ------------------------------------------------------------
# Configurazione pagina Streamlit
# ------------------------------------------------------------
st.set_page_config(
    page_title="Monitoraggio Connettività Asset",
    page_icon="📡",
    layout="wide"
)

st.title("📡 Dashboard di Monitoraggio della Connettività")
st.markdown("*Simulazione di traffico di rete con anomalie (picchi di traffico e interruzioni)*")

# ------------------------------------------------------------
# Parametri fissi e semi per riproducibilità
# ------------------------------------------------------------
np.random.seed(42)
DURATA_MINUTI = 120          # ultime 2 ore
FREQ_MINUTI = 1              # campionamento ogni minuto

ASSET = [
    "Router Principale",
    "Server Web",
    "Firewall",
    "Database Server"
]

# ------------------------------------------------------------
# Definizione manuale delle anomalie (per garantire esempi chiari)
# ------------------------------------------------------------
# struttura: per ogni asset, lista di (minuto_inizio, minuto_fine, tipo_anomalia)
ANOMALIE = {
    "Router Principale": [
        (30, 45, "high_traffic"),     # picco di traffico intenso
        (75, 80, "interruption")      # interruzione completa
    ],
    "Server Web": [
        (15, 20, "interruption"),
        (60, 70, "high_traffic")
    ],
    "Firewall": [
        (85, 90, "high_traffic")
    ],
    "Database Server": [
        (45, 50, "interruption"),
        (100, 110, "high_traffic")
    ]
}

# ------------------------------------------------------------
# Generazione dati sintetici per un singolo asset
def genera_dati_asset(nome_asset, timestamps, anomalie_asset):
    n = len(timestamps)
    throughput_base = np.random.uniform(40, 120)
    latenza_base = np.random.uniform(10, 30)

    throughput = np.random.normal(throughput_base, 15, n)
    throughput = np.clip(throughput, 10, 200)
    latenza = np.random.normal(latenza_base, 5, n)
    latenza = np.clip(latenza, 5, 60)
    connettivita = np.array(["Up"] * n)   # <--- CORREZIONE QUI

    for start, end, tipo in anomalie_asset:
        mask = (np.arange(n) >= start) & (np.arange(n) <= end)
        if tipo == "high_traffic":
            throughput[mask] = throughput[mask] * np.random.uniform(4, 7, size=np.sum(mask))
            throughput[mask] = np.clip(throughput[mask], 200, 900)
            latenza[mask] = latenza[mask] * np.random.uniform(2, 3, size=np.sum(mask))
            latenza[mask] = np.clip(latenza[mask], 40, 120)
        elif tipo == "interruption":
            throughput[mask] = 0
            latenza[mask] = np.nan
            connettivita[mask] = "Down"

    df = pd.DataFrame({
        "timestamp": timestamps,
        "asset": nome_asset,
        "throughput_mbps": np.round(throughput, 1),
        "latenza_ms": np.round(latenza, 1),
        "connettivita": connettivita
    })
    return df

# ------------------------------------------------------------
# Generazione completa dei dati per tutti gli asset
# ------------------------------------------------------------
@st.cache_data(ttl=60)   # i dati vengono ricreati ogni minuto (simula flusso live)
def genera_tutti_dati():
    # timeline da "DURATA_MINUTI" minuti fa a ora
    ora_fine = datetime.now().replace(second=0, microsecond=0)
    ora_inizio = ora_fine - timedelta(minutes=DURATA_MINUTI)
    timestamps = [ora_inizio + timedelta(minutes=i) for i in range(DURATA_MINUTI+1)]
    
    dfs = []
    for asset in ASSET:
        anomalie_asset = ANOMALIE.get(asset, [])
        df_asset = genera_dati_asset(asset, timestamps, anomalie_asset)
        dfs.append(df_asset)
    
    df_completo = pd.concat(dfs, ignore_index=True)
    return df_completo

df = genera_tutti_dati()

# ------------------------------------------------------------
# Sidebar - Filtri e informazioni
# ------------------------------------------------------------
st.sidebar.header("🔍 Filtri e controlli")
asset_selezionati = st.sidebar.multiselect(
    "Seleziona gli asset da visualizzare",
    options=ASSET,
    default=ASSET
)

soglia_traffico = st.sidebar.slider(
    "Soglia per traffico anomalo (Mbps)",
    min_value=100, max_value=600, value=300, step=20,
    help="Valori di throughput sopra questa soglia vengono evidenziati come picchi di traffico"
)

st.sidebar.markdown("---")
st.sidebar.info(
    "**Anomalie simulate:**\n"
    "- 🔴 **Interruzione** → throughput = 0, stato 'Down'\n"
    "- 🟠 **Traffico intenso** → throughput elevato (4-7 volte il normale)"
)

# ------------------------------------------------------------
# KPI principali (sull'intero dataset o sull'ultimo timestamp)
# ------------------------------------------------------------
df_ultimo = df[df["timestamp"] == df["timestamp"].max()]
asset_down_ora = df_ultimo[df_ultimo["connettivita"] == "Down"]["asset"].tolist()
throughput_max_ora = df_ultimo["throughput_mbps"].max()
latenza_media_ora = df_ultimo["latenza_ms"].mean()

col1, col2, col3, col4 = st.columns(4)
col1.metric("📡 Asset totali", len(ASSET))
col2.metric("⚠️ Asset disconnessi (ora)", len(asset_down_ora),
            delta=f"{len(asset_down_ora)} down" if asset_down_ora else "tutto ok")
col3.metric("📈 Throughput max (ora)", f"{throughput_max_ora:.1f} Mbps")
col4.metric("⏱️ Latenza media (ora)", f"{latenza_media_ora:.1f} ms" if not np.isnan(latenza_media_ora) else "N/D")

if asset_down_ora:
    st.error(f"🚨 **Allarme connettività** - Asset attualmente irraggiungibili: {', '.join(asset_down_ora)}")

st.markdown("---")

# ------------------------------------------------------------
# Visualizzazione per singolo asset (grafici separati)
# ------------------------------------------------------------
if not asset_selezionati:
    st.warning("Seleziona almeno un asset dalla sidebar per visualizzare i grafici.")
else:
    for asset in asset_selezionati:
        df_asset = df[df["asset"] == asset].copy()
        
        # Individua gli intervalli di anomalia per questo asset
        anomalie_asset = ANOMALIE.get(asset, [])
        intervalli_high = [(s, e) for (s, e, t) in anomalie_asset if t == "high_traffic"]
        intervalli_interruzione = [(s, e) for (s, e, t) in anomalie_asset if t == "interruption"]
        
        # Crea figura con due subplot: throughput (sopra) e latenza (sotto)
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.12,
            subplot_titles=(f"{asset} - Throughput (Mbps)", f"{asset} - Latenza (ms)")
        )
        
        # ---- Traccia throughput ----
        # Colore in base alla connettività: rosso se Down
        colori_throughput = df_asset["connettivita"].map({"Up": "#1f77b4", "Down": "#d62728"})
        fig.add_trace(
            go.Scatter(
                x=df_asset["timestamp"], y=df_asset["throughput_mbps"],
                mode="lines+markers",
                name="Throughput",
                marker=dict(color=colori_throughput, size=4),
                line=dict(color="#1f77b4", width=1.5),
                hovertemplate="%{x|%H:%M}<br>Throughput: %{y} Mbps<extra></extra>"
            ),
            row=1, col=1
        )
        
        # Evidenzia soglia traffico anomalo (linea orizzontale)
        fig.add_hline(y=soglia_traffico, line_dash="dash", line_color="orange", row=1, col=1,
                      annotation_text=f"soglia {soglia_traffico} Mbps", annotation_position="top right")
        
        # ---- Traccia latenza ----
        # Nasconde i NaN (interruzioni)
        fig.add_trace(
            go.Scatter(
                x=df_asset["timestamp"], y=df_asset["latenza_ms"],
                mode="lines+markers",
                name="Latenza",
                marker=dict(color="darkgreen", size=4),
                line=dict(color="green", width=1.5),
                connectgaps=False,
                hovertemplate="%{x|%H:%M}<br>Latenza: %{y} ms<extra></extra>"
            ),
            row=2, col=1
        )
        
        # ---- Aggiunta rettangoli di anomalia sullo sfondo ----
        # Traffico intenso (arancione chiaro)
        for start, end in intervalli_high:
            # converte gli indici in timestamp
            start_ts = df_asset["timestamp"].iloc[start]
            end_ts = df_asset["timestamp"].iloc[end]
            fig.add_vrect(x0=start_ts, x1=end_ts, fillcolor="orange", opacity=0.2,
                          layer="below", line_width=0, row=1, col=1)
            fig.add_vrect(x0=start_ts, x1=end_ts, fillcolor="orange", opacity=0.2,
                          layer="below", line_width=0, row=2, col=1)
        
        # Interruzione (rosso chiaro)
        for start, end in intervalli_interruzione:
            start_ts = df_asset["timestamp"].iloc[start]
            end_ts = df_asset["timestamp"].iloc[end]
            fig.add_vrect(x0=start_ts, x1=end_ts, fillcolor="red", opacity=0.2,
                          layer="below", line_width=0, row=1, col=1)
            fig.add_vrect(x0=start_ts, x1=end_ts, fillcolor="red", opacity=0.2,
                          layer="below", line_width=0, row=2, col=1)
        
        # Layout comune
        fig.update_layout(
            height=400,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            hovermode="x unified"
        )
        fig.update_yaxes(title_text="Mbps", row=1, col=1)
        fig.update_yaxes(title_text="ms", row=2, col=1)
        fig.update_xaxes(title_text="Orario", row=2, col=1)
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Tabella riassuntiva delle anomalie per questo asset
        with st.expander(f"🔍 Dettaglio anomalie per {asset}"):
            anomalie_trovate = []
            for idx, row in df_asset.iterrows():
                if row["throughput_mbps"] > soglia_traffico:
                    anomalie_trovate.append({
                        "Timestamp": row["timestamp"].strftime("%H:%M:%S"),
                        "Tipo": "Traffico intenso",
                        "Throughput (Mbps)": row["throughput_mbps"],
                        "Latenza (ms)": row["latenza_ms"] if not pd.isna(row["latenza_ms"]) else "N/D",
                        "Connettività": row["connettivita"]
                    })
                elif row["connettivita"] == "Down":
                    anomalie_trovate.append({
                        "Timestamp": row["timestamp"].strftime("%H:%M:%S"),
                        "Tipo": "Interruzione",
                        "Throughput (Mbps)": 0,
                        "Latenza (ms)": "N/D",
                        "Connettività": "Down"
                    })
            if anomalie_trovate:
                df_anomalie = pd.DataFrame(anomalie_trovate)
                st.dataframe(df_anomalie, use_container_width=True)
            else:
                st.success("Nessuna anomalia rilevata per questo asset nel periodo visualizzato.")
        
        st.markdown("---")

# ------------------------------------------------------------
# Note didattiche finali
# ------------------------------------------------------------
st.markdown("""
### 📘 Spiegazione didattica (per il corso di cybersicurezza)

- **Asset**: Qualsiasi risorsa informatica (server, router, database) che deve essere protetta.
- **Monitoraggio della connettività** → rilevare tempestivamente interruzioni o degrado delle prestazioni.
- **Anomalie simulate**:
  - 🔴 *Interruzione*: throughput = 0, stato "Down" → possibile attacco DoN, guasto hardware.
  - 🟠 *Traffico intenso*: picchi anomali → possibile attacco DDoS, saturazione della banda.
- **Cosa osservare nella dashboard**:
  - Le aree colorate (arancione = traffico alto, rosso = interruzione)
  - La linea della soglia personalizzabile
  - La tabella dettaglio anomalie elenca automaticamente gli eventi sospetti.

Utilizzando dati sintetici e anomalie predefinite, si capisce l'importanza di strumenti di monitoring per la **sicurezza proattiva**.
""")