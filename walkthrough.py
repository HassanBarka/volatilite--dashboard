"""Exécuter python walkthrough.py pour générer un rapport HTML de démonstration."""

import pandas as pd
from src.data_loader import demo_data
from src.data_quality import clean_prices
from src.indicators import compute_indicators
from src.risk_analysis import summarize
from src.visualization import volatility_chart

START, END = "2021-03-01", "2026-12-08"
print("SIMULATION — aucune donnée réelle de marché")
raw = demo_data("ENR.DE", START, END)
print("\n1. Extraction :", raw.shape, "\n", raw.head())
prices, quality = clean_prices(raw, START, END)
print("\n2. Qualité :", quality)
df = compute_indicators(prices)
print("\n3. Rendements et volatilités (en fractions) :\n", df.tail())
summary, reference = summarize(df.vol_20, "2021-12-08", quality.last_expected)
print("\n4. Statistiques :", summary)
print(f"\n5. Lecture métier : volatilité {summary.current:.2%}, médiane {summary.median:.2%}, rang {summary.percentile:.1f}/100, régime {summary.regime}.")
fig = volatility_chart(df.loc['2025-12-08':],20,summary)
fig.write_html('demo_volatilite.html',include_plotlyjs=True)
print("\n6. Ouvrir demo_volatilite.html dans un navigateur.")