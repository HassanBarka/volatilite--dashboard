"""Étape 2 — Validation et alignement sur les séances attendues."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from src.data_loader import sessions


@dataclass(frozen=True)
class QualityReport:
    invalid_rows: int
    duplicate_rows: int
    outside_sessions: int
    missing_sessions: int
    expected_sessions: int
    last_valid: pd.Timestamp
    last_expected: pd.Timestamp


def clean_prices(raw, start, end):
    required = {"date", "adjusted_close"}
    if not required.issubset(raw.columns):
        raise ValueError("Colonnes requises : date, adjusted_close.")
    df = raw[["date", "adjusted_close"]].copy()
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    # Les CSV doivent avoir des dates sans fuseau ; le loader Yahoo les normalise.
    if getattr(df["date"].dt, "tz", None) is not None:
        raise ValueError("Les dates CSV doivent être des dates locales sans fuseau.")
    df["date"] = df["date"].dt.normalize()
    df["adjusted_close"] = pd.to_numeric(df["adjusted_close"], errors="coerce")
    bad = df["date"].isna() | ~np.isfinite(df["adjusted_close"]) | (df["adjusted_close"] <= 0)
    invalid = int(bad.sum())
    df = df.loc[~bad].copy()
    expected = sessions(start, end)
    outside = int((~df["date"].isin(expected)).sum())
    df = df.loc[df["date"].isin(expected)]
    # Deux prix différents pour une même date : pas de choix arbitraire.
    if (df.groupby("date")["adjusted_close"].nunique() > 1).any():
        raise ValueError("Cours contradictoires pour une même séance.")
    duplicates = int(df.duplicated("date").sum())
    prices = df.drop_duplicates("date").set_index("date").sort_index()["adjusted_close"]
    prices = prices.reindex(expected).astype(float).rename("adjusted_close")
    prices.index.name = "date"
    if prices.notna().sum() < 2:
        raise ValueError("Historique exploitable insuffisant.")
    # Les séances absentes restent NaN : aucun forward-fill de cours.
    report = QualityReport(invalid, duplicates, outside, int(prices.isna().sum()),
                           len(expected), prices.last_valid_index(), expected[-1])
    return prices, report
