"""Étape 5 — Graphiques interactifs, unités explicites."""
import plotly.graph_objects as go

NAVY = "#235789"
TEAL = "#149E92"
ORANGE = "#D97706"


def base(title, ylabel):
    fig = go.Figure()
    fig.update_layout(title=title, yaxis_title=ylabel, margin=dict(l=12,r=12,t=52,b=12),
                      height=340, hovermode="x unified", legend=dict(orientation="h",y=-.2))
    return fig


def price_chart(df):
    fig = base("Cours de clôture ajusté", "EUR")
    fig.add_scatter(x=df.index, y=df.adjusted_close, name="Cours ajusté", mode="lines",
                    line=dict(color=NAVY), connectgaps=False)
    return fig


def volatility_chart(df, window, summary=None):
    fig = base(f"Volatilité réalisée annualisée — {window} séances", "% annualisé")
    fig.add_scatter(x=df.index, y=100*df[f"vol_{window}"], name=f"Volatilité {window}j", mode="lines",
                    line=dict(color=NAVY,width=2), connectgaps=False)
    if summary is not None:
        for val, label, color in [(summary.median,"Médiane",TEAL),(summary.p90,"P90",ORANGE)]:
            fig.add_hline(y=100*val,line_dash="dash",line_color=color,annotation_text=label)
    fig.update_yaxes(rangemode="tozero")
    return fig


def distribution_chart(reference, summary):
    fig = base("Distribution historique de la volatilité", "Nombre de séances")
    fig.add_histogram(x=100*reference, nbinsx=35, marker_color=NAVY, name="Historique")
    fig.add_vline(x=100*summary.current, line_color=ORANGE, line_width=3, annotation_text="Actuelle")
    fig.update_xaxes(title="Volatilité annualisée (%)")
    return fig


def multi_window_chart(df):
    fig = base("Sensibilité à la fenêtre de calcul", "% annualisé")
    for w,c in [(20,NAVY),(60,TEAL),(90,ORANGE)]:
        fig.add_scatter(x=df.index,y=100*df[f"vol_{w}"],name=f"{w} séances",mode="lines",line=dict(color=c),connectgaps=False)
    return fig


def drawdown_chart(df):
    fig = base("Drawdown depuis le sommet observé", "%")
    fig.add_scatter(x=df.index,y=100*df.drawdown,name="Drawdown",mode="lines",fill="tozeroy",line=dict(color=ORANGE),connectgaps=False)
    return fig
