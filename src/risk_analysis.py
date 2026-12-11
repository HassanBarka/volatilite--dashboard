"""Étape 4 — Positionnement historique, sans inclure la valeur actuelle."""
from dataclasses import dataclass
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class RiskSummary:
    date: pd.Timestamp
    current: float
    median: float
    mean: float
    p25: float
    p75: float
    p90: float
    percentile: float
    zscore: float
    count: int
    regime: str


def classify(percentile):
    if percentile < 25:
        return "Faible"
    if percentile < 75:
        return "Habituel"
    if percentile < 90:
        return "Élevé"
    return "Très élevé"


def summarize(volatility, reference_start, asof, min_observations=60):
    asof = pd.Timestamp(asof)
    # Ne pas masquer un calcul actuel indisponible par une valeur ancienne.
    if asof not in volatility.index or not np.isfinite(volatility.loc[asof]):
        raise ValueError("Volatilité indisponible à la dernière séance attendue (historique incomplet).")
    current = float(volatility.loc[asof])
    reference = volatility.loc[(volatility.index >= pd.Timestamp(reference_start)) &
                               (volatility.index < asof)].dropna()
    if len(reference) < min_observations:
        raise ValueError(f"Référence historique insuffisante : {len(reference)} observations valides.")
    # Rang empirique médian pour traiter les ex æquo ; borné entre 0 et 100.
    percentile = float(100*((reference < current).sum() + .5*(reference == current).sum())/len(reference))
    mean, std = float(reference.mean()), float(reference.std(ddof=1))
    q = reference.quantile([.25,.5,.75,.9])
    return RiskSummary(asof, current, float(q.loc[.5]), mean, float(q.loc[.25]),
                       float(q.loc[.75]), float(q.loc[.9]), percentile,
                       (current-mean)/std if std > 0 else float("nan"), len(reference), classify(percentile)), reference
