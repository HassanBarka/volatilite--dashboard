"""Étape 1 — Sources : données de marché, CSV autorisé ou simulation."""

from datetime import datetime, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import yfinance as yf
import exchange_calendars as xcals

ASSETS = {"Siemens Energy": "ENR.DE", "SMA Solar Technology": "S92.DE"}


def last_safe_date():
    # Exclusion conservatrice de la séance du jour, même si elle est clôturée.
    return datetime.now(ZoneInfo("Europe/Paris")).date() - timedelta(days=1)


def sessions(start, end):
    """Séances Xetra, sans week-ends ni jours fériés de la place."""
    calendar = xcals.get_calendar("XETR", start=str(pd.Timestamp(start)-pd.Timedelta(days=14)),
                                  end=str(pd.Timestamp(end)+pd.Timedelta(days=14)))
    index = calendar.sessions_in_range(pd.Timestamp(start), pd.Timestamp(end))
    return index.tz_localize(None) if index.tz is not None else index


def fetch_yahoo(ticker, start, end):
    """Fin incluse dans notre contrat ; yfinance attend une fin exclusive."""
    if ticker not in ASSETS.values():
        raise ValueError("Ticker non pris en charge.")
    raw = yf.Ticker(ticker).history(start=str(pd.Timestamp(start).date()),
                                    end=str((pd.Timestamp(end)+pd.Timedelta(days=1)).date()),
                                    interval="1d", auto_adjust=False, actions=False,
                                    timeout=15, raise_errors=True)
    if raw.empty or "Adj Close" not in raw.columns:
        raise ValueError("Aucun cours ajusté disponible auprès de Yahoo Finance.")
    # La date est la date locale de la séance, pas un instant UTC.
    idx = pd.DatetimeIndex(raw.index)
    if idx.tz is not None:
        idx = idx.tz_convert("Europe/Paris").tz_localize(None)
    return pd.DataFrame({"date": idx.normalize(),
                         "adjusted_close": raw["Adj Close"].to_numpy()})


def read_csv(content):
    """CSV UTF-8 : date ISO YYYY-MM-DD, adjusted_close (EUR), un seul titre."""
    return pd.read_csv(BytesIO(content))


def demo_data(ticker, start, end):
    """Simulation déterministe, JAMAIS présentée comme une cotation réelle."""
    idx = sessions(start, end)
    rng = np.random.default_rng(42 if ticker == "ENR.DE" else 99)
    n = len(idx)
    t = np.arange(n)
    sigma = 0.015 + 0.012 * np.sin(t/85)**2 + 0.025 * ((t > n*.55) & (t < n*.63))
    sigma += 0.012 * (t > n*.96)
    if ticker == "S92.DE":
        sigma *= 1.3
    returns = rng.normal(0.00015, sigma)
    return pd.DataFrame({"date": idx, "adjusted_close": 100 * np.exp(np.cumsum(returns))})