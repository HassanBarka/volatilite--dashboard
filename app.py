"""Étape 6 — Orchestration de l'application Streamlit."""
import math
import pandas as pd
import streamlit as st
from src.data_loader import ASSETS, last_safe_date, fetch_yahoo, read_csv, demo_data
from src.data_quality import clean_prices
from src.indicators import compute_indicators
from src.risk_analysis import summarize
from src.visualization import price_chart, volatility_chart, distribution_chart, multi_window_chart, drawdown_chart

st.set_page_config(page_title="Equity Volatility Analytics", page_icon="📊", layout="wide")

@st.cache_data(ttl=3600, show_spinner=False)
def cached_market(ticker, start, end):
    return fetch_yahoo(ticker, start, end)

st.title("Equity Volatility Analytics")
st.caption("Analyse du risque réalisé · Actions européennes · Prototype de recherche")
with st.sidebar:
    st.header("Paramètres")
    asset = st.selectbox("Titre", list(ASSETS))
    ticker = ASSETS[asset]
    source = st.radio("Source", ["Yahoo Finance", "CSV autorisé", "Simulation"])
    uploaded = st.file_uploader("CSV du titre sélectionné", type=["csv"]) if source == "CSV autorisé" else None
    if source == "Yahoo Finance":
        st.caption("Source non officielle, usage soumis aux conditions de Yahoo. Pour un usage professionnel, privilégier un flux autorisé.")
        if st.button("Actualiser les données"):
            cached_market.clear()
    reference_years = st.selectbox("Historique de référence", [1,3,5], index=2, format_func=lambda x:f"{x} an(s)")
    display_months = st.selectbox("Période affichée", [6,12,36,60], index=1, format_func=lambda x:f"{x} mois")
    window = st.radio("Fenêtre de volatilité (séances)", [20,60,90], horizontal=True)
    asof = st.date_input("Date d'arrêt (incluse)", value=last_safe_date(), max_value=last_safe_date(), min_value=pd.Timestamp("2022-01-01").date())
    st.caption("Séance du jour exclue par prudence. Les filtres d'affichage ne changent pas la référence statistique.")

end = pd.Timestamp(asof)
reference_start = end - pd.DateOffset(years=reference_years)
view_start = end - pd.DateOffset(months=display_months)
# 240 jours calendaires de chauffe : généralement >90 séances Xetra.
start = min(reference_start, view_start) - pd.Timedelta(days=240)
if source == "Simulation":
    st.warning("SIMULATION — toutes les valeurs ci-dessous sont fictives, pas des données de marché.")
if source == "CSV autorisé" and uploaded is None:
    st.info("Importer un CSV : date (YYYY-MM-DD), adjusted_close (EUR), pour le titre sélectionné.")
    st.stop()
try:
    with st.spinner("Chargement et contrôle des données…"):
        if source == "Yahoo Finance":
            raw = cached_market(ticker,str(start.date()),str(end.date()))
        elif source == "CSV autorisé":
            raw = read_csv(uploaded.getvalue())
        else:
            raw = demo_data(ticker,start,end)
        prices, quality = clean_prices(raw,start,end)
        df = compute_indicators(prices)
except Exception as exc:
    st.error(f"Impossible de préparer les données : {exc}")
    st.info("Vérifier la connexion ou fournir un CSV autorisé. Le mode Simulation est disponible séparément et explicitement.")
    st.stop()

visible = df.loc[df.index >= view_start]
last = quality.last_expected
st.subheader(f"{asset} · {ticker}")
st.caption(f"Source : {source} | Dernière séance attendue : {last:%d/%m/%Y} | Dernier cours valide : {quality.last_valid:%d/%m/%Y}")
if quality.last_valid != last:
    st.warning("Données potentiellement périmées : dernière séance attendue sans cours valide.")
if quality.missing_sessions or quality.invalid_rows or quality.duplicate_rows or quality.outside_sessions:
    st.warning("Des anomalies ou séances absentes ont été détectées. Les fenêtres incomplètes ne sont pas calculées. Voir Qualité et méthode.")

try:
    summary, reference = summarize(df[f"vol_{window}"], reference_start, last)
except ValueError as exc:
    summary, reference = None, None
    st.warning(str(exc))

tabs = st.tabs(["Synthèse", "Analyse détaillée", "Qualité et méthode"])
with tabs[0]:
    c1,c2,c3,c4 = st.columns(4)
    if summary:
        c1.metric("Volatilité actuelle",f"{summary.current:.1%}")
        c2.metric("Médiane historique",f"{summary.median:.1%}")
        c3.metric("Rang percentile",f"{summary.percentile:.1f} / 100")
        c4.metric("Régime",summary.regime)
        st.markdown(f"**Lecture métier :** au {summary.date:%d/%m/%Y}, la volatilité réalisée sur {window} séances se situe au rang percentile {summary.percentile:.1f} sur {summary.count} observations historiques valides. Régime : **{summary.regime.lower()}**. Une volatilité élevée indique une dispersion importante des rendements, pas leur direction future.")
    else:
        c1.metric("Volatilité actuelle", "N/D")
        c2.metric("Médiane historique", "N/D")
        c3.metric("Rang percentile", "N/D")
        c4.metric("Régime", "N/D")
    st.plotly_chart(volatility_chart(visible,window,summary),width="stretch",key="vol")
    st.caption("Repères historiques fixes calculés à la date d'arrêt : lecture rétrospective, pas un signal de backtest.")
    st.plotly_chart(price_chart(visible),width="stretch",key="price")
with tabs[1]:
    st.plotly_chart(multi_window_chart(visible),width="stretch",key="multi")
    if summary:
        st.plotly_chart(distribution_chart(reference,summary),width="stretch",key="hist")
        st.caption(f"Moyenne : {summary.mean:.2%} · P25 : {summary.p25:.2%} · P75 : {summary.p75:.2%} · P90 : {summary.p90:.2%} · Z-score : {summary.zscore:.2f}" if math.isfinite(summary.zscore) else "Z-score non défini : dispersion historique nulle.")
    st.plotly_chart(drawdown_chart(visible),width="stretch",key="dd")
    st.caption("Drawdown calculé depuis le début des données chargées, pas seulement la période affichée.")
    st.dataframe(visible.tail(20), width="stretch")
    if source != "Yahoo Finance":
        st.download_button("Exporter les indicateurs (CSV)",visible.to_csv().encode("utf-8"),file_name=f"{ticker}-indicators.csv",mime="text/csv")
with tabs[2]:
    st.subheader("Contrôles de qualité")
    st.write({"Séances attendues":quality.expected_sessions,"Séances manquantes":quality.missing_sessions,
              "Lignes invalides":quality.invalid_rows,"Doublons identiques":quality.duplicate_rows,
              "Lignes hors période ou calendrier":quality.outside_sessions})
    st.subheader("Méthodologie")
    st.latex(r"r_t=\ln(P_t/P_{t-1})")
    st.latex(r"\sigma_{t,w}=\sqrt{252}\sqrt{\frac{1}{w-1}\sum_{i=t-w+1}^{t}(r_i-\bar r)^2}")
    st.markdown("""- Cours ajustés des opérations sur titres ; calendrier Xetra.
- 252 séances/an : convention d'annualisation, non prévision.
- Aucun remplissage artificiel des cours ; les trous invalident les rendements et fenêtres concernés.
- Historique : même titre, même fenêtre, date actuelle exclue ; minimum 60 valeurs valides (seuil choisi).
- Rang empirique : (valeurs strictement inférieures + moitié des ex æquo) / nombre de valeurs × 100.
- Régimes : faible < 25 ; habituel [25,75[ ; élevé [75,90[ ; très élevé ≥ 90. Seuils descriptifs choisis, non normatifs.
- Fenêtres chevauchantes : les observations sont dépendantes ; ce rang n'est pas une probabilité ni un test de significativité.
- Risque historique uniquement ; aucune recommandation d'investissement. Le fournisseur peut réviser les cours ajustés.
- Yahoo Finance via yfinance : source non officielle sans garantie de disponibilité ; vérifier droits d'utilisation et disposer d'un flux autorisé en production.""")