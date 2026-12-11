import numpy as np
import pandas as pd
import pytest
from src.data_loader import sessions, demo_data, read_csv
from src.data_quality import clean_prices
from src.indicators import log_returns, rolling_volatility, compute_indicators
from src.risk_analysis import summarize, classify
from src.visualization import volatility_chart, distribution_chart


def test_constant_prices():
    r = log_returns(pd.Series([100.]*25))
    assert rolling_volatility(r,20).iloc[-1] == 0


def test_log_return_and_sample_std():
    prices = pd.Series([100.,105.,99.,108.])
    r = log_returns(prices)
    assert r.iloc[1] == pytest.approx(np.log(1.05))
    expected = np.std(np.diff(np.log(prices)),ddof=1)*np.sqrt(252)
    assert rolling_volatility(r,3).iloc[-1] == pytest.approx(expected)


def test_missing_session_breaks_returns_and_window():
    idx = sessions("2026-11-02","2026-11-30")
    raw = pd.DataFrame({"date":idx.delete(3),"adjusted_close":100.})
    p,q = clean_prices(raw,idx[0],idx[-1])
    r = log_returns(p)
    assert q.missing_sessions == 1
    assert pd.isna(r.iloc[3]) and pd.isna(r.iloc[4])
    assert pd.isna(rolling_volatility(r,3).iloc[5])
    assert rolling_volatility(r,3).iloc[7] == 0


def test_duplicate_handling():
    idx = sessions("2026-11-02","2026-11-06")
    raw = pd.DataFrame({"date":list(idx)+[idx[0]],"adjusted_close":[100.]* (len(idx)+1)})
    assert clean_prices(raw,idx[0],idx[-1])[1].duplicate_rows == 1
    raw.loc[len(raw)-1,"adjusted_close"] = 101
    with pytest.raises(ValueError,match="contradictoires"):
        clean_prices(raw,idx[0],idx[-1])


def test_percentile_excludes_current_and_ties():
    idx = pd.date_range("2025-01-01",periods=5)
    v = pd.Series([.1,.2,.2,.4,.2],index=idx)
    s,ref = summarize(v,idx[0],idx[-1],min_observations=4)
    assert len(ref)==4 and s.percentile == 50 and s.regime == "Habituel"
    assert s.current == .2


def test_unavailable_latest():
    idx = pd.date_range("2025-01-01",periods=4)
    with pytest.raises(ValueError,match="indisponible"):
        summarize(pd.Series([.1,.2,.3,np.nan],index=idx),idx[0],idx[-1],min_observations=2)

@pytest.mark.parametrize("p,expected",[(0,"Faible"),(25,"Habituel"),(75,"Élevé"),(90,"Très élevé"),(100,"Très élevé")])
def test_regimes(p,expected):
    assert classify(p)==expected


def test_csv():
    raw=read_csv(b"date,adjusted_close\n2026-11-02,100\n2026-11-03,101\n")
    assert len(raw)==2


def test_demo_pipeline_and_figures():
    raw=demo_data("ENR.DE","2023-01-01","2026-12-08")
    prices,q=clean_prices(raw,"2023-01-01","2026-12-08")
    df=compute_indicators(prices)
    s,ref=summarize(df.vol_20,"2024-01-01",q.last_expected)
    assert q.missing_sessions==0 and s.count>60 and 0<=s.percentile<=100
    assert len(volatility_chart(df,20,s).data)==1
    assert len(distribution_chart(ref,s).data)==1