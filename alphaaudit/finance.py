"""Calculs financiers utilisés par les outils de l'agent ET par l'évaluation (vérité terrain)."""
import math

import numpy as np
import pandas as pd

from .config import RETURNS_PATH


def load_returns(path=RETURNS_PATH):
    """Renvoie un dictionnaire {signal: série des rendements mensuels en %, indexée par AAAA-MM}."""
    df = pd.read_csv(path, dtype={"date": str})
    missing = {"signal", "date", "ret"} - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes absentes de {path} : {sorted(missing)}. Relancez scripts/download_data.py.")
    df = df.dropna(subset=["ret"])
    return {s: g.set_index("date")["ret"].sort_index() for s, g in df.groupby("signal")}


def filter_years(series, start=None, end=None):
    years = series.index.str[:4].astype(int)
    mask = np.ones(len(series), dtype=bool)
    if start is not None:
        mask &= years >= int(start)
    if end is not None:
        mask &= years <= int(end)
    return series[mask]


def p_value(t):
    """p-valeur bilatérale (approximation normale, valable avec beaucoup de mois)."""
    return math.erfc(abs(t) / math.sqrt(2))


def max_drawdown(series):
    """Perte maximale en % de la valeur cumulée (rendements en % composés)."""
    wealth = (1 + series / 100).cumprod()
    peak = wealth.cummax()
    return float(((wealth / peak) - 1).min() * -100)


def stats(series):
    n = len(series)
    if n < 2:
        return {"n_mois": n, "erreur": "pas assez de mois pour calculer des statistiques"}
    mean = series.mean()
    std = series.std(ddof=1)
    if std == 0:
        return {"n_mois": n, "erreur": "rendements constants : t-stat et Sharpe non définis"}
    t = mean / (std / math.sqrt(n))
    return {
        "debut": series.index[0],
        "fin": series.index[-1],
        "n_mois": n,
        "rendement_moyen_mensuel_pct": round(mean, 4),
        "rendement_moyen_annualise_pct": round(mean * 12, 4),
        "ecart_type_mensuel_pct": round(std, 4),
        "t_stat": round(t, 4),
        "p_valeur": round(p_value(t), 6),
        "sharpe_annualise": round(mean / std * math.sqrt(12), 4),
        "perte_maximale_pct": round(max_drawdown(series), 4),
    }


def pre_post_publication(series, sample_start, sample_end, pub_year):
    """Découpage de McLean et Pontiff (2016) : in-sample, hors échantillon avant publication, après publication."""
    in_s = filter_years(series, sample_start, sample_end)
    oos = filter_years(series, sample_end + 1, pub_year)
    post = filter_years(series, pub_year + 1, None)
    out = {
        "periode_article": f"{sample_start}-{sample_end}",
        "annee_publication": int(pub_year),
        "in_sample": stats(in_s),
        "hors_echantillon_avant_publication": stats(oos),
        "apres_publication": stats(post),
    }
    m_in = in_s.mean() if len(in_s) else float("nan")
    m_post = post.mean() if len(post) else float("nan")
    if len(in_s) and len(post) and m_in != 0:
        out["baisse_apres_publication_pct"] = round((m_in - m_post) / m_in * 100, 2)
    return out


def holm(p_values, alpha=0.05):
    """Correction de Holm écrite à la main. p_values : {nom: p}. Renvoie {nom: (p_ajustée, significatif)}."""
    items = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(items)
    adjusted, running_max = {}, 0.0
    for i, (name, p) in enumerate(items):
        adj = min(1.0, (m - i) * p)
        running_max = max(running_max, adj)  # les p ajustées restent croissantes
        adjusted[name] = (round(running_max, 6), running_max < alpha)
    return adjusted
