from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from .constants import REGIONS, DEPARTEMENTS

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _find(fixed_names, prefixes):
    """Look for a fixed file name first, then any file starting with a known prefix."""
    for name in fixed_names:
        if (DATA_DIR / name).exists():
            return DATA_DIR / name
    for prefix in prefixes:
        hits = sorted(DATA_DIR.glob(f"{prefix}*"))
        if hits:
            return hits[0]
    return None


def _code(series, width):
    return series.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(width)


@st.cache_resource(show_spinner="Loading and cleaning data...")
def load_data():
    paths = {
        "com": _find(["base_communale.csv", "base_communale.csv.gz"], ["COM -", "COM-"]),
        "dep": _find(["base_departementale.csv"], ["DEP -", "DEP-"]),
        "reg": _find(["base_regionale.csv"], ["REG -", "REG-"]),
        "police": _find(["police_effectifs.csv"], ["Communes métropolitaines"]),
        "coords": _find(["communes_coords.csv"], ["Correspondance"]),
    }
    missing = [k for k, v in paths.items() if v is None]
    if missing:
        raise FileNotFoundError(
            f"Missing data files in 'data/': {missing}. See the README for download instructions."
        )

    quality = {}





    
    df_reg = pd.read_csv(paths["reg"], sep=";", decimal=",")
    df_dep = pd.read_csv(paths["dep"], sep=";", decimal=",")
    df_reg["Code_region"] = _code(df_reg["Code_region"], 2)
    df_dep["Code_region"] = _code(df_dep["Code_region"], 2)
    df_dep["Code_departement"] = _code(df_dep["Code_departement"], 2)
    df_reg["Region_Name"] = df_reg["Code_region"].map(REGIONS)
    df_dep["Region_Name"] = df_dep["Code_region"].map(REGIONS)
    df_dep["Département"] = df_dep["Code_departement"].map(DEPARTEMENTS)




    
    df_com = pd.read_csv(paths["com"], sep=";", decimal=",")
    quality["com_rows_raw"] = len(df_com)
    keep = [c for c in ["CODGEO_2026", "annee", "indicateur", "nombre", "taux_pour_mille", "unite_de_compte"]
            if c in df_com.columns]
    df_com = df_com[keep].copy()
    df_com["CODGEO_2026"] = _code(df_com["CODGEO_2026"], 5)
    quality["com_missing_nombre"] = int(df_com["nombre"].isna().sum())
    quality["com_missing_taux"] = int(df_com["taux_pour_mille"].isna().sum())

    n0 = len(df_com)
    df_com = df_com.drop_duplicates(subset=["CODGEO_2026", "annee", "indicateur"])
    quality["com_duplicates_removed"] = n0 - len(df_com)

    if "unite_de_compte" in df_com.columns:
        quality["units"] = (df_com[["indicateur", "unite_de_compte"]]
                            .drop_duplicates().sort_values("indicateur").reset_index(drop=True))
    else:
        quality["units"] = None




    
    df_coords = pd.read_csv(paths["coords"], sep=";", decimal=",")
    df_coords["Code INSEE"] = _code(df_coords["Code INSEE"], 5)
    ll = df_coords["geo_point_2d"].astype(str).str.extract(
        r"(-?\d+(?:\.\d+)?)[^\d\-]+(-?\d+(?:\.\d+)?)")
    df_coords["latitude"] = pd.to_numeric(ll[0], errors="coerce")
    df_coords["longitude"] = pd.to_numeric(ll[1], errors="coerce")
    df_coords = df_coords.rename(columns={"Code Postal": "Code_Postal"})
    df_coords = (df_coords.drop_duplicates(subset="Code INSEE")
                 [["Code INSEE", "Code_Postal", "Commune", "latitude", "longitude"]])

    df_com = df_com.merge(df_coords, left_on="CODGEO_2026", right_on="Code INSEE", how="left")
    df_com = df_com.drop(columns="Code INSEE")
    quality["n_communes"] = int(df_com["CODGEO_2026"].nunique())
    quality["communes_without_coords"] = int(df_com.loc[df_com["latitude"].isna(), "CODGEO_2026"].nunique())

    
    code = df_com["CODGEO_2026"]
    commune = df_com["Commune"]
    for prefix, name in [("751", "PARIS"), ("6938", "LYON"), ("132", "MARSEILLE")]:
        commune = commune.mask(code.str.startswith(prefix), name)
    df_com["Commune"] = commune

    
    df_com["Code_departement"] = np.where(code.str.startswith("97"), code.str[:3], code.str[:2])
    dept_to_region = (df_dep[["Code_departement", "Region_Name"]]
                      .drop_duplicates().set_index("Code_departement")["Region_Name"].to_dict())
    df_com["Region_Name"] = df_com["Code_departement"].map(dept_to_region)
    quality["communes_without_region"] = int(df_com.loc[df_com["Region_Name"].isna(), "CODGEO_2026"].nunique())






    
    df_police = pd.read_csv(paths["police"], sep=",", decimal=".")
    quality["police_rows_raw"] = len(df_police)
    df_police = df_police.rename(columns={
        "CODGEO": "CODGEO_2026", "ANNEE": "annee", "DEP": "DEP",
        "Nombre d'agents de police municipale": "agents_police",
        "Nombre d'ASVP": "asvp",
        "Population municipale au 1er janvier de l'année d'enquête": "pop_police",
    })
    df_police["CODGEO_2026"] = _code(df_police["CODGEO_2026"], 5)
    df_police["DEP"] = _code(df_police["DEP"], 2)
    df_police["annee"] = df_police["annee"].astype(int)
    df_police = df_police[["CODGEO_2026", "annee", "DEP", "agents_police", "asvp", "pop_police"]]
    df_police = df_police.drop_duplicates(subset=["CODGEO_2026", "annee"])

    quality["police_missing_pop_dropped"] = int(df_police["pop_police"].isna().sum())
    df_police = df_police.dropna(subset=["pop_police"])
    quality["police_agents_nan_set_to_zero"] = int(df_police["agents_police"].isna().sum())
    df_police[["agents_police", "asvp"]] = df_police[["agents_police", "asvp"]].fillna(0)

   
    df_com = df_com.merge(df_police[["CODGEO_2026", "annee", "agents_police", "asvp", "pop_police"]], on=["CODGEO_2026", "annee"], how="left")

    return {"com": df_com, "dep": df_dep, "reg": df_reg, "police": df_police, "quality": quality}