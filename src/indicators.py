"""Étape 3 — Rendements, volatilité réalisée, drawdown."""
import numpy as np

TRADING_DAYS = 252
WINDOWS = (20, 60, 90)


def log_returns(prices):
    """La différence conserve les NaN autour d'une séance manquante."""
    return np.log(prices).diff().rename("log_return")


def rolling_volatility(returns, window, annual_days=TRADING_DAYS):
    if window < 2 or annual_days <= 0:
        raise ValueError("Paramètres de volatilité invalides.")
    return returns.rolling(window, min_periods=window).std(ddof=1) * np.sqrt(annual_days)


def compute_indicators(prices):
    df = prices.to_frame("adjusted_close")
    df["log_return"] = log_returns(prices)
    for w in WINDOWS:
        df[f"vol_{w}"] = rolling_volatility(df["log_return"], w)
    # Drawdown par rapport au sommet observé depuis le début de l'historique.
    df["drawdown"] = prices / prices.cummax() - 1
    return df
