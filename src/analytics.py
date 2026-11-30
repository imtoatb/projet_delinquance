import numpy as np
import pandas as pd
import streamlit as st

from .constants import DEPARTEMENTS, MAJOR_CITIES
from .data import load_data


def pct(cur, prev):
    """Percentage change, None when it cannot be computed."""
    if prev is None or cur is None or pd.isna(prev) or pd.isna(cur) or prev == 0:
        return None
    return (cur - prev) / prev * 100


def fmt_pct(value, ref=None):
    if value is None or pd.isna(value):
        return None
    return f"{value:+.1f}% vs {ref}" if ref else f"{value:+.1f}%"


def minmax(s):
    rng = s.max() - s.min()
    return (s - s.min()) / rng if rng > 0 else s * 0.0


@st.cache_data(show_spinner=False)
def commune_snapshot(year, regions, indicators, depts):
    """One row per commune for a given year (crime grain commune x indicator is collapsed here)."""
    df = load_data()["com"]
    m = ((df["annee"] == year) & df["indicateur"].isin(indicators)
         & df["Region_Name"].isin(regions) & df["Code_departement"].isin(depts))
    sub = df.loc[m]
    if sub.empty:
        return pd.DataFrame()
    snap = sub.groupby("CODGEO_2026", as_index=False).agg(
        taux_pour_mille=("taux_pour_mille", "mean"),
        nombre=("nombre", "sum"),
        agents_police=("agents_police", "first"),
        asvp=("asvp", "first"),
        pop_police=("pop_police", "first"),
        latitude=("latitude", "first"),
        longitude=("longitude", "first"),
        Commune=("Commune", "first"),
        Code_Postal=("Code_Postal", "first"),
        Code_departement=("Code_departement", "first"),
        Region_Name=("Region_Name", "first"),
    )
    snap["in_police_scope"] = snap["pop_police"].notna()
    return snap


@st.cache_data(show_spinner=False)
def major_city_data(year, indicators):
    df = load_data()["com"]
    m = (df["annee"] == year) & df["indicateur"].isin(indicators) & df["Commune"].isin(MAJOR_CITIES)
    return df.loc[m].groupby(["Commune", "indicateur"], as_index=False)["nombre"].sum()


def dept_scorecard(snap, w_crime=0.7, min_communes=1):
    """Composite priority score per department, on the police survey perimeter only."""
    if snap.empty:
        return pd.DataFrame()
    s = snap[snap["in_police_scope"] & (snap["pop_police"] > 0)].copy()
    if s.empty:
        return pd.DataFrame()
    s["taux_x_pop"] = s["taux_pour_mille"] * s["pop_police"]
    g = s.groupby("Code_departement").agg(
        taux_x_pop=("taux_x_pop", "sum"), pop=("pop_police", "sum"),
        agents=("agents_police", "sum"), crimes=("nombre", "sum"),
        communes=("CODGEO_2026", "nunique")).reset_index()
    g = g[g["communes"] >= min_communes].copy()      
    if g.empty:                                       
        return pd.DataFrame()
    
    g["taux_pour_mille"] = g["taux_x_pop"] / g["pop"]          # population-weighted rate
    g["agents_per_1000"] = g["agents"] / g["pop"] * 1000
    g["crimes_per_agent"] = np.where(g["agents"] > 0, g["crimes"] / g["agents"], np.nan)
    g["crime_norm"] = minmax(g["taux_pour_mille"])
    g["police_norm"] = minmax(g["agents_per_1000"])
    g["Priority_Score"] = (w_crime * g["crime_norm"] + (1 - w_crime) * (1 - g["police_norm"])) * 100
    g["Département"] = g["Code_departement"].map(DEPARTEMENTS).fillna(g["Code_departement"])
    return g.sort_values("Priority_Score", ascending=False).reset_index(drop=True)


def benchmark_table(bench_df, key, entity, year, prev):
    """Actual value | Benchmark | Difference | % difference for one territory."""
    def agg(y):
        return (bench_df[bench_df["annee"] == y].groupby(key)
                .agg(total=("nombre", "sum"), rate=("taux_pour_mille", "mean")))
    cur = agg(year)
    if entity not in cur.index:
        return None
    rows = [
        ("Total recorded crimes", cur.loc[entity, "total"], cur["total"].mean()),
        ("Avg crime rate (per 1,000)", cur.loc[entity, "rate"], cur["rate"].mean()),
    ]
    if prev is not None:
        pv = agg(prev)
        if entity in pv.index:
            e = pct(cur.loc[entity, "total"], pv.loc[entity, "total"])
            n = pct(cur["total"].sum(), pv["total"].sum())
            if e is not None and n is not None:
                rows.append(("YoY change in total crimes (%)", e, n))
    out = pd.DataFrame(rows, columns=["KPI", "Actual value", "Benchmark"])
    out["Difference"] = out["Actual value"] - out["Benchmark"]
    out["% difference"] = np.where(out["Benchmark"] != 0, out["Difference"] / out["Benchmark"].abs() * 100, np.nan)
    out.loc[out["KPI"].str.startswith("YoY"), "% difference"] = np.nan
    return out


def police_constant_perimeter(f_police):
    """Total officers per year on communes present in every selected year."""
    if f_police.empty:
        return pd.DataFrame(columns=["annee", "agents_police"]), 0
    n_years = f_police["annee"].nunique()
    counts = f_police.groupby("CODGEO_2026")["annee"].nunique()
    keep = counts[counts == n_years].index
    sub = f_police[f_police["CODGEO_2026"].isin(keep)]
    return sub.groupby("annee", as_index=False)["agents_police"].sum(), len(keep)


def police_yoy(f_police, year, prev):
    if prev is None:
        return None
    a = f_police[f_police["annee"] == year].set_index("CODGEO_2026")["agents_police"]
    b = f_police[f_police["annee"] == prev].set_index("CODGEO_2026")["agents_police"]
    common = a.index.intersection(b.index)
    if len(common) == 0 or b[common].sum() == 0:
        return None
    return (a[common].sum() - b[common].sum()) / b[common].sum() * 100


def iqr_outliers(s):
    s = s.dropna()
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return (s < low) | (s > high), low, high


def top_corr_pair(corr):
    if corr.shape[0] < 2:
        return None, None
    upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool)).stack()
    if upper.empty:
        return None, None
    return upper.idxmax(), upper.max()