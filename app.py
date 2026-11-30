import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from src import analytics as an
from src.constants import BLUE, RED, PALETTE, PALETTE_LONG, DEPARTEMENTS, TOP_N
from src.data import load_data

st.set_page_config(page_title="French Crime BI Dashboard", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .stApp { background-color: #f4f6f9; }
    h1, h2, h3 { color: #000091; }
    .stTabs [data-baseweb="tab-list"] { gap: 10px; width: 100%; display: flex; justify-content: space-between; }
    .stTabs [data-baseweb="tab"] {
        flex-grow: 1; text-align: center; padding: 10px; font-weight: bold;
        color: #000091; background-color: white; border-radius: 5px;
    }
    div[data-testid="stExpander"] { background-color: white; border-radius: 10px; border-left: 5px solid #000091; }
    .stTabs [aria-selected="true"] {
        background-color: #000091; color: white !important; border-radius: 5px;
        border-bottom: 3px solid #E1000F;
    }
    div[data-testid="stMetric"] {
        background-color: white;
        padding: 15px;
        border-radius: 10px;
        border-left: 5px solid #E1000F;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.1);

        min-height: 160px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    div[data-testid="stMetric"] > div { width: 100%; }
    div[data-testid="stMetricValue"] { font-size: 1.5rem !important; }
    .report-box {
        background-color: white; padding: 25px; border-radius: 10px;
        border-left: 5px solid #000091; box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        margin-bottom: 25px; border-top: 1px solid #e0e0e0;
    }
    .report-box h4 { color: #000091; margin-top: 0; font-weight: 600; }
    .report-box p, .report-box li { text-align: justify; font-size: 1.05em; line-height: 1.6; color: #333333; }
    .highlight { color: #E1000F; font-weight: bold; }
    .rec-box {
        background-color: white; padding: 20px; border-radius: 10px;
        border-left: 5px solid #E1000F; box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        margin-bottom: 15px; border-top: 1px solid #e0e0e0;
    }
    .rec-box p { color: #333333; margin: 0; }
    .limit-box {
        background-color: #f8f9fa; padding: 20px; border-radius: 10px;
        border-left: 5px solid #808080; box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        border-top: 1px solid #e0e0e0;
    }
    .limit-box p { color: #555555; margin: 0; font-style: italic; }
    </style>
""", unsafe_allow_html=True)


def to_csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8")


# =====================================================================
# DATA
# =====================================================================
try:
    D = load_data()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

df_com, df_dep, df_reg, df_police, quality = D["com"], D["dep"], D["reg"], D["police"], D["quality"]

# =====================================================================
# SIDEBAR FILTERS
# =====================================================================
with st.sidebar:
    st.header("Filters")
    y_min, y_max = int(df_reg["annee"].min()), int(df_reg["annee"].max())
    years = st.slider("Period", y_min, y_max, (y_min, y_max))

    all_regions = sorted(df_reg["Region_Name"].dropna().unique())
    selected_regions = st.multiselect("Regions", all_regions, default=all_regions)

    dep_codes = sorted(df_dep.loc[df_dep["Region_Name"].isin(selected_regions), "Code_departement"].unique())
    selected_depts = st.multiselect("Departments", dep_codes, default=dep_codes,
                                    format_func=lambda c: f"{c} - {DEPARTEMENTS.get(c, c)}")

    all_inds = sorted(df_reg["indicateur"].unique())
    selected_indicators = st.multiselect("Crime indicators", all_inds, default=all_inds)

    st.markdown("---")
    st.subheader("Scorecard setting")
    w_crime = st.slider("Weight of crime rate in Priority Score (%)", 50, 90, 70, step=5) / 100
    st.caption("The department filter applies to department, commune and police views. "
               "Region-level charts follow the region filter.")
               

if not (selected_regions and selected_depts and selected_indicators):
    st.warning("Select at least one region, one department and one indicator.")
    st.stop()

latest_year = int(years[1])
prev_year = latest_year - 1 if (latest_year - 1) >= years[0] else None

f_reg = df_reg[df_reg["annee"].between(*years) & df_reg["indicateur"].isin(selected_indicators)
               & df_reg["Region_Name"].isin(selected_regions)]
f_dep = df_dep[df_dep["annee"].between(*years) & df_dep["indicateur"].isin(selected_indicators)
               & df_dep["Region_Name"].isin(selected_regions) & df_dep["Code_departement"].isin(selected_depts)]
f_police = df_police[df_police["annee"].between(*years) & df_police["DEP"].isin(selected_depts)]

snap = an.commune_snapshot(latest_year, tuple(selected_regions), tuple(selected_indicators), tuple(selected_depts))
snap_empty = snap.empty

# Police staffing data may stop before the crime data: use its own latest year for police analyses
police_year = int(f_police["annee"].max()) if not f_police.empty else latest_year
police_prev = police_year - 1 if (police_year - 1) >= years[0] else None
snap_police = snap if police_year == latest_year else an.commune_snapshot(
    police_year, tuple(selected_regions), tuple(selected_indicators), tuple(selected_depts))

# =====================================================================
# HOOK + DECISION-MAKER + BUSINESS QUESTIONS
# =====================================================================
st.title("French Crime & Delinquency Intelligence")

h1, h2, h3 = st.columns(3)
with h1:
    with st.expander("Why it matters"):
        st.markdown(
            "Recorded crime is a major public-policy concern, but police resources are not "
            "automatically allocated where the pressure is highest. This dashboard combines national "
            "crime statistics with municipal police staffing to show where, when and how crime evolves, "
            "and where resources may be misaligned.")
with h2:
    with st.expander("Who is it for, and which decisions?"):
        st.markdown(
            "**Target user:** a regional/prefectural public-safety authority or a city security director.\n\n"
            "**Decisions supported:** where to reallocate police resources, which crime types to target "
            "jointly, and which territories require further investigation.")
with h3:
    with st.expander("Business questions"):
        st.markdown(
            "- **Q1.** How has recorded crime evolved over time, and what happened after the Covid-19 period?\n"
            "- **Q2.** Which regions and departments deviate most from the benchmark?\n"
            "- **Q3.** Which departments combine high crime and low police staffing (areas requiring attention)?\n"
            "- **Q4.** Which crime types evolve together?")

# =====================================================================
# EXECUTIVE OVERVIEW (KPIs)
# =====================================================================
st.subheader("Executive Overview")

latest_reg = f_reg[f_reg["annee"] == latest_year]
prev_reg = f_reg[f_reg["annee"] == prev_year] if prev_year else f_reg.iloc[0:0]

total_crimes = latest_reg["nombre"].sum()
avg_rate = latest_reg["taux_pour_mille"].mean()
yoy_total = an.pct(total_crimes, prev_reg["nombre"].sum()) if prev_year else None
yoy_rate = an.pct(avg_rate, prev_reg["taux_pour_mille"].mean()) if prev_year else None
rate_by_reg = latest_reg.groupby("Region_Name")["taux_pour_mille"].mean()
top_reg = rate_by_reg.idxmax() if not rate_by_reg.empty else "N/A"
low_reg = rate_by_reg.idxmin() if not rate_by_reg.empty else "N/A"

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"Total Crimes ({latest_year})", f"{total_crimes:,.0f}",
          an.fmt_pct(yoy_total, prev_year), delta_color="inverse")
c2.metric("Avg Crime Rate (per 1,000)", f"{avg_rate:.2f}" if pd.notna(avg_rate) else "N/A",
          an.fmt_pct(yoy_rate, prev_year), delta_color="inverse")
c3.metric("Highest-Rate Region", top_reg)
c4.metric("Lowest-Rate Region", low_reg)

st.caption(f"Police KPIs cover metropolitan communes above 15,000 inhabitants only. "
           f"Latest police data in the selected period: {police_year}.")

latest_police = f_police[f_police["annee"] == police_year]
total_agents = latest_police["agents_police"].sum()
avg_agents = latest_police["agents_police"].mean()
yoy_agents = an.police_yoy(f_police, police_year, police_prev)

dep_police = latest_police.groupby("DEP").agg(agents_police=("agents_police", "sum"), pop_police=("pop_police", "sum"))
dep_police = dep_police[dep_police["pop_police"] > 0]
dep_police["agents_per_1000"] = dep_police["agents_police"] / dep_police["pop_police"] * 1000
if not dep_police.empty:
    top_c, low_c = dep_police["agents_per_1000"].idxmax(), dep_police["agents_per_1000"].idxmin()
    top_dep_name = f"{top_c} - {DEPARTEMENTS.get(top_c, '')}"
    low_dep_name = f"{low_c} - {DEPARTEMENTS.get(low_c, '')}"
    top_dep_delta = f"{dep_police.loc[top_c, 'agents_per_1000']:.2f}"
    low_dep_delta = f"{dep_police.loc[low_c, 'agents_per_1000']:.2f}"
else:
    top_dep_name = low_dep_name = "N/A"
    top_dep_delta = low_dep_delta = None

crimes_per_officer = None
if not snap_police.empty:
    s_scope = snap_police[snap_police["in_police_scope"]]
    if s_scope["agents_police"].sum() > 0:
        crimes_per_officer = s_scope["nombre"].sum() / s_scope["agents_police"].sum()

p1, p2, p3, p4, p5 = st.columns(5)
p1.metric(f"Police Officers ({police_year})", f"{total_agents:,.0f}",
          an.fmt_pct(yoy_agents, f"{police_prev} (same communes)"))
p2.metric("Avg Officers per Commune", f"{avg_agents:.1f}" if pd.notna(avg_agents) else "N/A")
p3.metric("Highest Staffed Dep (per 1000)", top_dep_name, top_dep_delta, delta_color="off")
p4.metric("Lowest Staffed Dep (per 1000)", low_dep_name, low_dep_delta, delta_color="off")
p5.metric(f"Crimes per Officer ({police_year})", f"{crimes_per_officer:,.0f}" if crimes_per_officer else "N/A")


# =====================================================================
# TABS
# =====================================================================

st.markdown("<br>", unsafe_allow_html=True)
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Data Context & Quality", "2. Overview & Map", "3. Crime Analysis",
    "4. Police Analysis", "5. Decision Support / Recommendations"])

# ---------------------------------------------------------------------
# TAB 1 - DATA CONTEXT & QUALITY
# ---------------------------------------------------------------------
with tab1:
    st.header("Project Context & Data Sources")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Communal Crime Data", f"{len(df_com):,} rows")
    col2.metric("Departmental Crime Data", f"{len(df_dep):,} rows")
    col3.metric("Police Data", f"{len(df_police):,} rows")
    col4.metric("Crime Indicators", len(all_inds))

    st.markdown(f"""
    **Sources (data.gouv.fr / Open Data):** SSMSI crime statistics (communal, departmental, regional),
    municipal police staffing by commune (communes > 15,000 inhabitants), and INSEE-to-GPS correspondence table.

    **Coverage:** crime data {y_min}-{y_max}; police staffing data {int(df_police['annee'].min())}-{int(df_police['annee'].max())}.
    """)

    st.subheader("Data Previews")
    st.write("Communal Crime Data Preview:")
    st.dataframe(df_com[["CODGEO_2026", "Commune", "annee", "indicateur", "nombre"]].head(3),
                 use_container_width=True, hide_index=True)
    st.write("Police Effectif Data Preview:")
    st.dataframe(df_police.head(3), use_container_width=True, hide_index=True)
    st.write("Departmental Crime Data Preview:")
    st.dataframe(df_dep.head(3), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Data Quality Assessment")
    raw = max(quality["com_rows_raw"], 1)
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Duplicate commune rows removed", f"{quality['com_duplicates_removed']:,}")
    q2.metric("Missing 'nombre' / 'taux' (% of rows)",
              f"{quality['com_missing_nombre'] / raw * 100:.1f}% / {quality['com_missing_taux'] / raw * 100:.1f}%")
    q3.metric("Communes without GPS coords", f"{quality['communes_without_coords']:,} / {quality['n_communes']:,}")
    q4.metric("Communes without region", f"{quality['communes_without_region']:,}")
    st.caption("Missing values are likely due to the statistical secrecy applied by the source to small counts "
               "(check the SSMSI documentation). They are left as missing, never replaced by zero.")

    st.markdown(f"""
    **Cleaning & transformation steps**
    - Codes (INSEE, department, region) converted to zero-padded strings; overseas departments keep their 3-digit code.
    - Duplicates on (commune, year, indicator) removed; coordinates de-duplicated per INSEE code before the join.
    - Paris, Lyon and Marseille arrondissements grouped under the city name.
    - Police data: {quality['police_missing_pop_dropped']:,} rows without population dropped;
      {quality['police_agents_nan_set_to_zero']:,} missing officer counts set to 0 (assumption: no municipal police declared).
    - Communes **outside** the police survey (< 15,000 inhabitants) keep missing values (NaN), not zero.
    - Police survey perimeter and crime data are joined on (INSEE code, year).
    """)

    com_total = df_com.loc[df_com["annee"] == latest_year, "nombre"].sum()
    dep_total = df_dep.loc[df_dep["annee"] == latest_year, "nombre"].sum()
    if dep_total > 0:
        st.metric(f"Communal counts as % of departmental total ({latest_year}, approx.)",
                f"{com_total / dep_total * 100:.1f}%")


    if quality["units"] is not None:
        with st.expander("Counting unit by crime indicator (why indicators should not be blindly summed)"):
            st.dataframe(quality["units"], use_container_width=True, hide_index=True)

    st.markdown("**Outlier detection (IQR rule) on commune crime rates, latest year**")
    if not snap_empty:
        mask_out, low_b, high_b = an.iqr_outliers(snap["taux_pour_mille"])
        low_b = max(low_b, 0)
        st.write(f"{int(mask_out.sum()):,} communes ({mask_out.mean() * 100:.1f}%) fall outside "
                 f"[{low_b:.2f}, {high_b:.2f}]. They are kept (real values) but flagged for interpretation.")
        st.dataframe(snap.loc[mask_out.index[mask_out]].nlargest(10, "taux_pour_mille")
                     [["CODGEO_2026", "Commune", "Code_departement", "taux_pour_mille"]],
                     use_container_width=True, hide_index=True)
        st.caption("The most extreme rates mostly concern very small communes, where a per-1,000 rate is unstable.")

    # ---------------- Visible export row ----------------
    st.markdown("##### Export")
    e1, e2, e3 = st.columns(3)
    e1.download_button("Regional data (CSV)", to_csv_bytes(f_reg),
                    "crime_regional_filtered.csv", "text/csv", key="dl_reg")
    e2.download_button("Departmental data (CSV)", to_csv_bytes(f_dep),
                    "crime_departmental_filtered.csv", "text/csv", key="dl_dep")
    if not snap_empty:
        e3.download_button(f"Commune data {latest_year} (CSV)", to_csv_bytes(snap),
                        f"communes_{latest_year}.csv", "text/csv", key="dl_com")


# ---------------------------------------------------------------------
# TAB 2 - OVERVIEW & MAP
# ---------------------------------------------------------------------
with tab2:
    st.header("Spatio-Temporal Overview")
    st.subheader("Interactive Map")

    map_metric = st.radio("Map Metric", ["Crime Rate (3D)", "Police Officers (3D)"], horizontal=True)
    max_n = st.slider("Max communes displayed (top values)", 500, 10000, 5000, step=500)

    base_snap = snap_police if map_metric == "Police Officers (3D)" else snap
    if map_metric == "Police Officers (3D)":
        st.caption(f"Police map uses the latest police data available: {police_year}.")

    if base_snap.empty:
        st.info("No commune data for the current filters.")
    else:
        map_full = base_snap.dropna(subset=["latitude", "longitude", "Commune"]).copy()
        if map_metric == "Police Officers (3D)":
            map_full = map_full[map_full["in_police_scope"]]
        map_full["agents_police"] = map_full["agents_police"].fillna(0)
        map_full["Code_Postal"] = map_full["Code_Postal"].fillna("").astype(str)
        map_full = map_full.sort_values("Code_Postal")

        label_to_code = {"": None}
        for _, r in map_full.iterrows():
            label_to_code[f"{r['Code_Postal']} - {r['Commune']} ({r['CODGEO_2026']})"] = r["CODGEO_2026"]
        options = list(label_to_code.keys())

        if st.session_state.get("commune_focus") not in options:
            st.session_state["commune_focus"] = ""

        def _reset_map():
            st.session_state["commune_focus"] = ""

        col_filter, col_reset = st.columns([3, 1])
        with col_filter:
            selected_label = st.selectbox("Focus on a Commune", options, key="commune_focus")
        with col_reset:
            st.write("")
            st.write("")
            st.button("Reset Map", on_click=_reset_map)

        view_lat, view_lon, view_zoom = 46.5, 2.5, 5
        if map_metric == "Crime Rate (3D)":
            elevation_col, color_col = "taux_pour_mille", "taux_pour_mille * 20"
            tooltip_text = "{Commune} ({Code_Postal})\nCrime Rate: {taux_pour_mille}"
        else:
            elevation_col, color_col = "agents_police", "agents_police * 10"
            tooltip_text = "{Commune} ({Code_Postal})\nOfficers: {agents_police}"

        selected_code = label_to_code.get(selected_label)
        if selected_code:
            map_data = map_full[map_full["CODGEO_2026"] == selected_code]
            if not map_data.empty:
                view_lat, view_lon, view_zoom = map_data["latitude"].values[0], map_data["longitude"].values[0], 10
        else:
            map_data = map_full.nlargest(max_n, elevation_col)

        layer_df = map_data[["longitude", "latitude", "taux_pour_mille", "agents_police", "Commune", "Code_Postal"]].copy()
        layer_df["taux_pour_mille"] = layer_df["taux_pour_mille"].round(2).fillna(0)

        layer = pdk.Layer(
            "ColumnLayer", data=layer_df, get_position=["longitude", "latitude"],
            get_elevation=elevation_col, elevation_scale=5000, radius=5000,
            get_fill_color=[color_col, "0", "145", 180], pickable=True, auto_highlight=True,
        )
        view_state = pdk.ViewState(latitude=view_lat, longitude=view_lon, zoom=view_zoom, pitch=45)
        st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip={"text": tooltip_text}))

        if not snap_empty:
            st.download_button("Download commune data for the latest year (CSV)", to_csv_bytes(snap),
                               f"communes_{latest_year}.csv", "text/csv", key="dl_com_map")

    st.markdown("---")
    st.subheader("Territory Benchmark: Actual vs Benchmark")
    st.write("Drill-down: France (benchmark) → Region / Department (this table) → Commune (map above).")
    lvl = st.radio("Level", ["Region", "Department"], horizontal=True, key="bench_level")
    if lvl == "Region":
        opts = sorted(f_reg["Region_Name"].dropna().unique())
        entity = st.selectbox("Region", opts, key="bench_region") if opts else None
        bench_df, key = df_reg[df_reg["indicateur"].isin(selected_indicators)], "Region_Name"
    else:
        opts = sorted(f_dep["Code_departement"].dropna().unique())
        entity = st.selectbox("Department", opts, key="bench_dept",
                              format_func=lambda c: f"{c} - {DEPARTEMENTS.get(c, c)}") if opts else None
        bench_df, key = df_dep[df_dep["indicateur"].isin(selected_indicators)], "Code_departement"

    if entity:
        bench = an.benchmark_table(bench_df, key, entity, latest_year, prev_year)
        if bench is not None:
            bench_disp = bench.round(2)
            bench_disp["% difference"] = bench_disp["% difference"].apply(
                lambda v: "—" if pd.isna(v) else f"{v:+.1f}%")
            st.dataframe(bench_disp, use_container_width=True, hide_index=True)
            st.caption(f"Year {latest_year}. Benchmark = average territory of the same level in France "
                       f"(all regions/departments, selected indicators); for YoY, national total change. "
                       f"Total crimes depend on the size of the territory: the crime rate is the fairer comparison.")

# ---------------------------------------------------------------------
# TAB 3 - CRIME ANALYSIS
# ---------------------------------------------------------------------
with tab3:
    st.header("Crime Deep Analysis")
    covid_in_range = years[0] <= 2020 <= years[1]

    st.subheader("Q1. Evolution of Average Crime Rate")
    trend = f_reg.groupby(["annee", "Region_Name"])["taux_pour_mille"].mean().reset_index()
    fig1 = px.line(trend, x="annee", y="taux_pour_mille", color="Region_Name", markers=True,
                   title="Average crime rate per region",
                   labels={"annee": "Year", "taux_pour_mille": "Avg crime rate (per 1,000)", "Region_Name": "Region"},
                   color_discrete_sequence=PALETTE_LONG)
    if covid_in_range:
        fig1.add_vline(x=2020, line_dash="dot", line_color="#808080", annotation_text="Covid-19 lockdowns")
    st.plotly_chart(fig1, use_container_width=True)

    st.markdown("---")
    st.subheader("Long-Term Trend & Year-over-Year Evolution")
    yearly_total = f_reg.groupby("annee")["nombre"].sum().reset_index()
    yearly_total["YoY_Change_Pct"] = yearly_total["nombre"].pct_change() * 100

    fig_trend = px.line(yearly_total, x="annee", y="nombre", markers=True,
                        title="Total Recorded Crimes Over Time with Trendline",
                        labels={"annee": "Year", "nombre": "Total Crimes"})
    if len(yearly_total) >= 2:
        z = np.polyfit(yearly_total["annee"], yearly_total["nombre"], 1)
        p = np.poly1d(z)
        fig_trend.add_trace(go.Scatter(x=yearly_total["annee"], y=p(yearly_total["annee"]), mode="lines",
                                       name="Linear Trend", line=dict(color=RED, width=3, dash="dash")))
    fig_trend.update_traces(selector=dict(mode="lines+markers"), marker=dict(color=BLUE, size=8))
    if covid_in_range:
        fig_trend.add_vline(x=2020, line_dash="dot", line_color="#808080", annotation_text="Covid-19 lockdowns")
    st.plotly_chart(fig_trend, use_container_width=True)

    yoy_plot = yearly_total.dropna(subset=["YoY_Change_Pct"])
    if not yoy_plot.empty:
        fig_yoy = px.bar(yoy_plot, x="annee", y="YoY_Change_Pct", title="Year-over-Year Change in Total Crimes (%)",
                         labels={"annee": "Year", "YoY_Change_Pct": "YoY change (%)"},
                         color="YoY_Change_Pct", color_continuous_scale=[[0, BLUE], [0.5, "#f4f6f9"], [1, RED]],
                         color_continuous_midpoint=0)
        st.plotly_chart(fig_yoy, use_container_width=True)

    if len(yearly_total) >= 2 and yearly_total.iloc[0]["nombre"] > 0:
        start_val, end_val = yearly_total.iloc[0]["nombre"], yearly_total.iloc[-1]["nombre"]
        global_change = (end_val - start_val) / start_val * 100
        if global_change > 0:
            st.error(f"Global Trend: Crime has increased by **{global_change:.1f}%** between {years[0]} and {years[1]}.")
        else:
            st.success(f"Global Trend: Crime has decreased by **{abs(global_change):.1f}%** between {years[0]} and {years[1]}.")

    st.markdown("---")
    st.subheader("Crime Distribution by Region")
    fig_box = px.box(f_reg, x="Region_Name", y="taux_pour_mille", color="Region_Name",
                     title="Distribution of Crime Rates per Region (Selected Period)",
                     labels={"Region_Name": "Region", "taux_pour_mille": "Crime rate (per 1,000)"},
                     color_discrete_sequence=PALETTE_LONG)
    fig_box.update_layout(showlegend=False)
    st.plotly_chart(fig_box, use_container_width=True)
    st.caption("Each point is a region-year-indicator rate; indicators have different counting units.")

    st.markdown("---")
    st.subheader("Q4. Crime Type Correlation Matrix")
    st.write("This matrix shows how crime-type rates move together across region-year observations. "
             "A value close to 1 (dark red) means they are high or low together.")
    pivot_crime = f_reg.pivot_table(index=["Region_Name", "annee"], columns="indicateur",
                                    values="taux_pour_mille", aggfunc="mean").dropna(axis=1, how="all")
    corr_matrix = pivot_crime.corr() if (pivot_crime.shape[1] >= 2 and len(pivot_crime) >= 3) else pd.DataFrame()
    if not corr_matrix.empty:
        fig_corr = px.imshow(corr_matrix, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r",
                             zmin=-1, zmax=1,
                             title=f"Correlation Between Crime Types ({years[0]}-{years[1]})")
        fig_corr.update_layout(height=600)
        st.plotly_chart(fig_corr, use_container_width=True)
    else:
        st.info("Select at least two indicators and enough regions/years to compute correlations.")

    st.markdown("---")
    st.subheader("Evolution of Crime Composition (Stacked Area)")
    area_data = f_reg.groupby(["annee", "indicateur"])["nombre"].sum().reset_index()
    fig_area = px.area(area_data, x="annee", y="nombre", color="indicateur",
                       title="Evolution of Crime Types over Time",
                       labels={"annee": "Year", "nombre": "Recorded crimes", "indicateur": "Indicator"},
                       color_discrete_sequence=PALETTE_LONG)
    st.plotly_chart(fig_area, use_container_width=True)

    st.markdown("---")
    st.subheader("Crime Hierarchy (Sunburst Chart)")
    sun = f_dep.dropna(subset=["Département"])
    if not sun.empty:
        fig_sunburst = px.sunburst(sun, path=["Region_Name", "Département", "indicateur"], values="nombre",
                                   title="Crime Breakdown: Region > Department > Type (selected period)")
        fig_sunburst.update_layout(height=800, margin=dict(t=50, l=25, r=25, b=25))
        st.plotly_chart(fig_sunburst, use_container_width=True)

    st.markdown("---")
    st.subheader("Q2. Deviation from National Average")
    dev = latest_reg.groupby("Region_Name")["taux_pour_mille"].mean().reset_index()
    if not dev.empty:
        nat_avg = dev["taux_pour_mille"].mean()
        dev["Diff"] = dev["taux_pour_mille"] - nat_avg
        dev = dev.sort_values("Diff")
        fig2 = px.bar(dev, x="Diff", y="Region_Name", orientation="h", color="Diff",
                      title=f"Regional crime rate minus the average of selected regions ({latest_year})",
                      labels={"Diff": "Difference (per 1,000)", "Region_Name": "Region"},
                      color_continuous_scale=[[0, BLUE], [0.5, "#f4f6f9"], [1, RED]])
        fig2.update_layout(yaxis={"type": "category"})
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    st.subheader("Ranking: Top and Bottom Departments by Crime Rate")
    dep_rank = (f_dep[f_dep["annee"] == latest_year].dropna(subset=["Département"])
                .groupby(["Code_departement", "Département"])["taux_pour_mille"].mean().reset_index())
    if not dep_rank.empty:
        med = dep_rank["taux_pour_mille"].median()
        rc1, rc2 = st.columns(2)
        top_d = dep_rank.nlargest(TOP_N, "taux_pour_mille").sort_values("taux_pour_mille")
        bot_d = dep_rank.nsmallest(TOP_N, "taux_pour_mille").sort_values("taux_pour_mille", ascending=False)
        fig_top = px.bar(top_d, x="taux_pour_mille", y="Département", orientation="h",
                         title=f"Top {TOP_N} departments ({latest_year})", color_discrete_sequence=[RED],
                         labels={"taux_pour_mille": "Crime rate (per 1,000)"})
        fig_top.add_vline(x=med, line_dash="dash", line_color="#808080", annotation_text=f"Median {med:.2f}")
        fig_bot = px.bar(bot_d, x="taux_pour_mille", y="Département", orientation="h",
                         title=f"Bottom {TOP_N} departments ({latest_year})", color_discrete_sequence=[BLUE],
                         labels={"taux_pour_mille": "Crime rate (per 1,000)"})
        fig_bot.add_vline(x=med, line_dash="dash", line_color="#808080", annotation_text=f"Median {med:.2f}")
        rc1.plotly_chart(fig_top, use_container_width=True)
        rc2.plotly_chart(fig_bot, use_container_width=True)

    st.markdown("---")
    st.subheader("Comparison of Crimes Between Selected Communes")
    comp_year = latest_year
    comp_data_raw = an.major_city_data(comp_year, tuple(selected_indicators))
    all_com_names = sorted(comp_data_raw["Commune"].dropna().unique())
    default_coms = [c for c in ["PARIS", "LYON", "MARSEILLE"] if c in all_com_names] or all_com_names[:3]
    selected_coms = st.multiselect("Select Communes to Compare", all_com_names, default=default_coms, key="compare_coms")
    if selected_coms:
        comp_data = comp_data_raw[comp_data_raw["Commune"].isin(selected_coms)]
        if not comp_data.empty:
            fig_comp = px.bar(comp_data, x="Commune", y="nombre", color="indicateur", barmode="group",
                              title=f"Crime Comparison in {comp_year}",
                              labels={"nombre": "Recorded crimes", "indicateur": "Indicator"},
                              color_discrete_sequence=PALETTE_LONG)
            st.plotly_chart(fig_comp, use_container_width=True)

    st.markdown("---")
    st.subheader("Comparison of Crimes Between Selected Regions")
    comp_reg_data_raw = f_reg[f_reg["annee"] == comp_year]
    all_reg_names = sorted(comp_reg_data_raw["Region_Name"].dropna().unique())
    default_regs = [r for r in ["Île-de-France", "Provence-Alpes-Côte d'Azur", "Auvergne-Rhône-Alpes"]
                    if r in all_reg_names] or all_reg_names[:3]
    selected_regs_comp = st.multiselect("Select Regions to Compare", all_reg_names, default=default_regs,
                                        key="compare_regs_bar")
    if selected_regs_comp:
        comp_reg_data = comp_reg_data_raw[comp_reg_data_raw["Region_Name"].isin(selected_regs_comp)]
        if not comp_reg_data.empty:
            fig_comp_reg = px.bar(comp_reg_data, x="Region_Name", y="nombre", color="indicateur", barmode="group",
                                  title=f"Crime Comparison Between Regions in {comp_year}",
                                  labels={"Region_Name": "Region", "nombre": "Recorded crimes", "indicateur": "Indicator"},
                                  color_discrete_sequence=PALETTE_LONG)
            st.plotly_chart(fig_comp_reg, use_container_width=True)

    st.markdown("---")
    st.subheader("Crime Profile Comparison by Region (Radar)")
    all_radar_regs = sorted(f_reg["Region_Name"].dropna().unique())
    selected_radar_regs = st.multiselect("Select Regions for Radar Chart", all_radar_regs,
                                         default=all_radar_regs[:5], key="radar_regs")
    if selected_radar_regs:
        radar_data = f_reg[(f_reg["annee"] == comp_year) & (f_reg["Region_Name"].isin(selected_radar_regs))]
        radar_agg = radar_data.groupby(["Region_Name", "indicateur"])["taux_pour_mille"].mean().reset_index()
        if not radar_agg.empty:
            max_rates = radar_agg.groupby("indicateur")["taux_pour_mille"].max()
            radar_agg["norm"] = radar_agg.apply(
                lambda r: r["taux_pour_mille"] / max_rates[r["indicateur"]] if max_rates[r["indicateur"]] > 0 else 0, axis=1)
            fig_radar = px.line_polar(radar_agg, r="norm", theta="indicateur", color="Region_Name", line_close=True,
                                      title=f"Crime profile (each indicator scaled to the highest region = 1), {comp_year}",
                                      color_discrete_sequence=PALETTE_LONG)
            fig_radar.update_traces(fill="toself")
            st.plotly_chart(fig_radar, use_container_width=True)

# ---------------------------------------------------------------------
# TAB 4 - POLICE ANALYSIS
# ---------------------------------------------------------------------
with tab4:
    st.header("Police & Crime Correlation Analysis")
    if police_year != latest_year:
        st.info(f"Police staffing data is available up to {police_year}: police analyses use {police_year}, "
                f"crime KPIs use {latest_year}.")

    st.subheader("National Evolution: Police vs Crime")
    evo_police, n_const = an.police_constant_perimeter(f_police)
    evo_crime = f_reg.groupby("annee")["taux_pour_mille"].mean().reset_index()
    evo_merged = pd.merge(evo_police, evo_crime, on="annee")

    if not evo_merged.empty:
        fig_dual = go.Figure()
        fig_dual.add_trace(go.Scatter(x=evo_merged["annee"], y=evo_merged["agents_police"],
                                      name="Total Police Officers", line=dict(color=BLUE, width=3)))
        fig_dual.add_trace(go.Scatter(x=evo_merged["annee"], y=evo_merged["taux_pour_mille"],
                                      name="Avg Crime Rate per 1000", yaxis="y2", line=dict(color=RED, width=3)))
        fig_dual.update_layout(
            title="National Evolution: Police Staffing vs Average Crime Rate",
            xaxis=dict(title="Year"),
            yaxis=dict(title=dict(text="Total Police Officers", font=dict(color=BLUE)), tickfont=dict(color=BLUE)),
            yaxis2=dict(title=dict(text="Avg Crime Rate per 1000", font=dict(color=RED)),
                        tickfont=dict(color=RED), anchor="x", overlaying="y", side="right"),
            legend=dict(orientation="h", x=0, y=-0.3, bgcolor="rgba(255,255,255,0.8)"))
        st.plotly_chart(fig_dual, use_container_width=True)
        st.caption(f"Police series computed on a constant perimeter: {n_const:,} communes present in every selected year "
                   f"(avoids artefacts from changes in survey coverage). Police data ends in {police_year}.")

    st.markdown("---")
    st.subheader("Q3. Departmental Priority Scorecard")
    score = an.dept_scorecard(snap_police, w_crime)

    if score.empty:
        st.info("Not enough police-survey data for the current filters.")
    else:
        show = score.head(TOP_N)[["Code_departement", "Département", "taux_pour_mille", "agents_per_1000",
                                  "crimes_per_agent", "Priority_Score"]].rename(columns={
            "Code_departement": "Code", "taux_pour_mille": "Crime rate (per 1,000)",
            "agents_per_1000": "Officers per 1,000", "crimes_per_agent": "Crimes per officer",
            "Priority_Score": "Priority Score"})
        st.dataframe(show, use_container_width=True, hide_index=True, column_config={
            "Crime rate (per 1,000)": st.column_config.NumberColumn(format="%.2f"),
            "Officers per 1,000": st.column_config.NumberColumn(format="%.2f"),
            "Crimes per officer": st.column_config.NumberColumn(format="%.0f"),
            "Priority Score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
        })
        st.caption(f"Top {TOP_N} departments, {police_year}. Priority Score = {w_crime * 100:.0f}% normalized crime rate + "
                   f"{(1 - w_crime) * 100:.0f}% normalized lack of police staffing (0-100). "
                   f"A high score signals an urgent need for investigation.")
        st.download_button("Download full scorecard (CSV)", to_csv_bytes(score),
                           "priority_scorecard.csv", "text/csv", key="dl_score")

        with st.expander("Scorecard methodology, assumptions and limits"):
            st.markdown(f"""
            - **Normalization:** min-max scaling (0 = lowest department, 1 = highest) of the crime rate and of officers per 1,000 inhabitants.
            - **Formula:** Score = ({w_crime:.2f} × crime_norm + {1 - w_crime:.2f} × (1 − police_norm)) × 100.
            - **Weights:** chosen by the analyst, **not** objectively correct. Change them in the sidebar to test the ranking's sensitivity.
            - **Perimeter:** only communes of the police survey (> 15,000 inhabitants); the crime rate is population-weighted on that same perimeter.
            - **Limits:** rates of different indicators have different counting units; min-max scaling is sensitive to extreme departments;
              the score ranks priorities for investigation, it does not prove a staffing shortage.
            """)

        st.markdown("---")
        st.subheader("Crimes per Officer: Departments under the Highest Pressure")
        cpo = score.dropna(subset=["crimes_per_agent"]).nlargest(TOP_N, "crimes_per_agent").sort_values("crimes_per_agent")
        if not cpo.empty:
            fig_cpo = px.bar(cpo, x="crimes_per_agent", y="Département", orientation="h",
                             title=f"Top {TOP_N} departments by recorded crimes per municipal police officer ({police_year})",
                             labels={"crimes_per_agent": "Crimes per officer"}, color_discrete_sequence=[RED])
            st.plotly_chart(fig_cpo, use_container_width=True)

    st.markdown("---")
    st.subheader("Crime Rate vs Police Staffing")
    scatter_data = pd.DataFrame()
    if not snap_police.empty:
        scatter_data = snap_police[snap_police["in_police_scope"] & (snap_police["pop_police"] > 0)] \
            .dropna(subset=["taux_pour_mille"]).copy()
        scatter_data["agents_per_1000"] = scatter_data["agents_police"] / scatter_data["pop_police"] * 1000

    if not scatter_data.empty:
        fig_scatter_corr = px.scatter(
            scatter_data, x="agents_per_1000", y="taux_pour_mille", hover_name="Commune",
            hover_data={"agents_police": True, "pop_police": True},
            trendline="ols", trendline_color_override=RED,
            title=f"Police Staffing vs Crime Rate per Commune ({police_year})",
            labels={"agents_per_1000": "Police per 1000", "taux_pour_mille": "Crime Rate per 1000"})
        fig_scatter_corr.update_traces(selector=dict(mode="markers"), marker=dict(color=BLUE, size=8))
        st.plotly_chart(fig_scatter_corr, use_container_width=True)

        st.markdown("---")
        st.subheader("Top 10 Most Populated Communes: Crime Rate")
        top_pop = scatter_data.nlargest(10, "pop_police").sort_values("taux_pour_mille", ascending=True)
        fig_top_pop = px.bar(top_pop, x="taux_pour_mille", y="Commune", orientation="h",
                             color="taux_pour_mille", color_continuous_scale=[[0, "#f4f6f9"], [1, BLUE]],
                             title=f"Crime Rate in the 10 Largest Communes ({police_year})",
                             labels={"taux_pour_mille": "Crime Rate per 1000"})
        st.plotly_chart(fig_top_pop, use_container_width=True)

        st.markdown("---")
        st.subheader("High Staffing / Low Crime vs Low Staffing / High Crime")
        med_staff = scatter_data["agents_per_1000"].median()
        low_crime_high_police = scatter_data[scatter_data["agents_per_1000"] > med_staff].nsmallest(10, "taux_pour_mille")
        fig_low_crime = px.bar(
            low_crime_high_police, x="taux_pour_mille", y="Commune", orientation="h",
            color="agents_per_1000", color_continuous_scale=[[0, "#f4f6f9"], [1, BLUE]],
            title=f"Top 10 Communes: High Police Staffing, Low Crime Rate ({police_year})",
            labels={"taux_pour_mille": "Crime Rate per 1000", "agents_per_1000": "Officers per 1000"})
        st.plotly_chart(fig_low_crime, use_container_width=True)

        high_crime_low_police = scatter_data[scatter_data["agents_per_1000"] < med_staff].nlargest(10, "taux_pour_mille")
        fig_high_crime = px.bar(
            high_crime_low_police, x="taux_pour_mille", y="Commune", orientation="h",
            color="agents_per_1000", color_continuous_scale=[[0, RED], [1, "#f4f6f9"]],
            title=f"Top 10 Communes: Low Police Staffing, High Crime Rate ({police_year})",
            labels={"taux_pour_mille": "Crime Rate per 1000", "agents_per_1000": "Officers per 1000"})
        st.plotly_chart(fig_high_crime, use_container_width=True)
    else:
        st.info("No commune in the police-survey perimeter for the current filters.")

# ---------------------------------------------------------------------
# TAB 5 - DECISION SUPPORT / RECOMMENDATIONS
# ---------------------------------------------------------------------
with tab5:
    st.header("Decision Support / Recommendations")

    yt = f_reg.groupby("annee")["nombre"].sum()
    pair, pair_r = an.top_corr_pair(corr_matrix)
    r_police = (scatter_data[["agents_per_1000", "taux_pour_mille"]].corr().iloc[0, 1]
                if len(scatter_data) > 2 else np.nan)
    score_ok = not score.empty

    st.markdown(f"""
    <div class="report-box">
        <h4>Executive Summary</h4>
        <p>This dashboard analyzes the spatial and temporal dynamics of recorded crime in France and relates them to
        municipal police staffing. In {latest_year}, <span class="highlight">{total_crimes:,.0f}</span> crimes were recorded
        across the selected territories. The findings below are computed from the current filters and are
        supported by charts shown in the previous tabs.</p>
    </div>""", unsafe_allow_html=True)

    st.markdown("### Three Key Insights")

    # Insight 1: trend
    if len(yt) >= 2 and yt.iloc[0] > 0:
        chg = an.pct(yt.iloc[-1], yt.iloc[0])
        txt1 = (f"Total recorded crime moved from {yt.iloc[0]:,.0f} ({yt.index[0]}) to {yt.iloc[-1]:,.0f} ({yt.index[-1]}), "
                f"i.e. <span class='highlight'>{chg:+.1f}%</span>.")
        if 2019 in yt.index and 2020 in yt.index:
            txt1 += f" The 2020 lockdown year changed by {an.pct(yt[2020], yt[2019]):+.1f}% versus 2019"
            if latest_year > 2020 and latest_year in yt.index:
                lvl_vs_2019 = an.pct(yt[latest_year], yt[2019])
                txt1 += f", and {latest_year} stands at {lvl_vs_2019:+.1f}% versus 2019."
                impl1 = ("A level above 2019 suggests the 2020 dip reflected restricted mobility rather than a structural improvement."
                         if lvl_vs_2019 > 0 else
                         "A level below 2019 suggests the pre-pandemic level has not been reached again.")
            else:
                txt1 += "."
                impl1 = "Extend the period beyond 2020 to assess whether the lockdown dip was structural."
        else:
            impl1 = "Include 2019-2020 in the period to assess the Covid-19 effect."
    else:
        txt1, impl1 = "Select at least two years to compute the long-term trend.", ""
    st.markdown(f"""<div class="report-box"><h4>Insight 1 - Trend and post-Covid level (Q1)</h4>
        <p>{txt1} <b>Implication:</b> {impl1} <i>Evidence: Long-Term Trend and YoY charts.</i></p></div>""",
                unsafe_allow_html=True)

    # Insight 2: crime ecosystems
    if pair is not None:
        txt2 = (f"The most strongly associated crime types are <b>{pair[0]}</b> and <b>{pair[1]}</b> "
                f"(correlation of rates across region-years: <span class='highlight'>{pair_r:.2f}</span>).")
        impl2 = ("Territories where one is high tend to show the other high as well: this suggests shared local drivers "
                 "worth investigating, not proof of a common network.")
    else:
        txt2, impl2 = "Select at least two indicators to compute crime-type associations.", ""
    st.markdown(f"""<div class="report-box"><h4>Insight 2 - Crime types that move together (Q4)</h4>
        <p>{txt2} <b>Implication:</b> {impl2} <i>Evidence: Correlation Matrix.</i></p></div>""",
                unsafe_allow_html=True)

    # Insight 3: police vs crime
    if score_ok and pd.notna(r_police):
        if r_police > 0.1:
            rel = (f"communes with more officers per 1,000 inhabitants tend to record higher crime rates "
                   f"(r = <span class='highlight'>{r_police:.2f}</span>)")
            why = "This is not causal: dense urban centers combine higher recorded crime and larger police allocations."
        elif r_police < -0.1:
            rel = (f"communes with more officers per 1,000 inhabitants tend to record lower crime rates "
                   f"(r = <span class='highlight'>{r_police:.2f}</span>)")
            why = "This association alone does not show that police presence reduces crime."
        else:
            rel = f"there is no clear linear relationship between staffing and crime rate (r = {r_police:.2f})"
            why = "Staffing does not appear to follow crime pressure in a simple way."
        worst = score.iloc[0]
        med_cpo = score["crimes_per_agent"].median()
        txt3 = (f"In {police_year}, {rel}. {why} The highest-priority department is "
                f"<b>{worst['Département']}</b> (score {worst['Priority_Score']:.0f}/100, "
                f"{worst['crimes_per_agent']:,.0f} crimes per officer vs a median of {med_cpo:,.0f}).")
        impl3 = "Resource allocation should consider the actual pressure on officers (crimes per officer), not only population."
    else:
        txt3, impl3 = "Not enough police-survey data for the current filters.", ""
    st.markdown(f"""<div class="report-box"><h4>Insight 3 - Police staffing versus crime pressure (Q3)</h4>
        <p>{txt3} <b>Implication:</b> {impl3} <i>Evidence: Scatter plot, Priority Scorecard, Crimes per Officer chart.</i></p></div>""",
                unsafe_allow_html=True)

    st.markdown("### Two Recommendations")
    if score_ok:
        names = ", ".join(score.head(3)["Département"].tolist())
        rec1 = (f"<strong>1. Dynamic Resource Allocation:</strong> Review staffing in the Top {TOP_N} departments of the "
                f"Priority Scorecard (starting with {names}), where crime rates are high and police density is low. "
                f"Treat the ranking as a prompt for investigation and validate it with local data before reallocating resources.")
    else:
        rec1 = (f"<strong>1. Dynamic Resource Allocation:</strong> Use the Priority Scorecard (Top {TOP_N}) to identify "
                f"departments with high crime and low police density.")
    if pair is not None:
        rec2 = (f"<strong>2. Further Investigation of Linked Crime Types:</strong> Investigate whether "
                f"{pair[0]} and {pair[1]} (correlation {pair_r:.2f}) share local drivers, and test joint targeted operations "
                f"on a pilot basis in the territories where both are high.")
    else:
        rec2 = ("<strong>2. Further Investigation of Linked Crime Types:</strong> Use the Correlation Matrix "
                "to identify crime types that move together and test joint operations on a pilot basis.")
    st.markdown(f'<div class="rec-box"><p>{rec1}</p></div><div class="rec-box"><p>{rec2}</p></div>',
                unsafe_allow_html=True)

    st.markdown("### Documented Limitation")
    st.markdown("""
    <div class="limit-box">
        <p><b>What you should NOT conclude:</b> This dashboard relies strictly on <i>recorded</i> crimes. A decrease in the charts
        could indicate a true drop in crime, a decrease in reporting rates, a change in police recording practices or a shift in
        priorities. The counting unit varies by crime type, so totals mix different units, and the police data only covers
        municipalities with over 15,000 inhabitants. Finally, <b>correlation does not imply causation</b>: the scorecard
        and the associations shown are leads for investigation, not proof of a staffing shortage.</p>
    </div>""", unsafe_allow_html=True)