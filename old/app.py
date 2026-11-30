import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import numpy as np
import os

st.set_page_config(page_title="French Crime BI Dashboard", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
    <style>
    .stApp { background-color: #f4f6f9; }
    h1, h2, h3 { color: #000091; }
    .stTabs [data-baseweb="tab-list"] { 
        gap: 10px; 
        width: 100%;
        display: flex;
        justify-content: space-between;
    }
    .stTabs [data-baseweb="tab"] {
        flex-grow: 1;
        text-align: center;
        padding: 10px;
        font-weight: bold; 
        color: #000091;
        background-color: white;
        border-radius: 5px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #000091; 
        color: white !important; 
        border-radius: 5px;
        border-bottom: 3px solid #E1000F;
    }
    div[data-testid="stMetric"] {
        background-color: white; padding: 15px; border-radius: 10px;
        border-left: 5px solid #E1000F; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);
        height: 100%;
    }
    div[data-testid="stMetric"] > div { width: 100%; }
    div[data-testid="stMetricValue"] { font-size: 1.5rem !important; }
    
    .report-box {
        background-color: white; padding: 25px; border-radius: 10px;
        border-left: 5px solid #000091; box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        margin-bottom: 25px; border-top: 1px solid #e0e0e0;
    }
    .report-box h4 { color: #000091; margin-top: 0; font-weight: 600; }
    .report-box p { text-align: justify; font-size: 1.05em; line-height: 1.6; color: #333333; }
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

@st.cache_data
def load_data():
    path_com = "data/base_communale.csv"
    path_dep = "data/base_departementale.csv"
    path_reg = "data/base_regionale.csv"
    path_police = "data/police_effectifs.csv"
    path_coords = "data/communes_coords.csv" 

    if not all(os.path.exists(p) for p in [path_com, path_dep, path_reg, path_police, path_coords]):
        st.error("Fichiers introuvables. Assure-toi d'avoir les 5 fichiers dans le dossier 'data/'.")
        st.stop()

    df_com = pd.read_csv(path_com, sep=";", decimal=",")
    df_reg = pd.read_csv(path_reg, sep=";", decimal=",")
    df_dep = pd.read_csv(path_dep, sep=";", decimal=",")
    
    regions = {
        '01': 'Guadeloupe', '02': 'Martinique', '03': 'Guyane', '04': 'La Réunion',
        '06': 'Mayotte', '11': 'Île-de-France', '24': 'Centre-Val de Loire',
        '27': 'Bourgogne-Franche-Comté', '28': 'Normandie', '32': 'Hauts-de-France',
        '44': 'Grand Est', '52': 'Pays de la Loire', '53': 'Bretagne',
        '75': 'Nouvelle-Aquitaine', '76': 'Occitanie', '84': 'Auvergne-Rhône-Alpes',
        '93': "Provence-Alpes-Côte d'Azur", '94': 'Corse'
    }
    
    departements = {
        '01': 'Ain', '02': 'Aisne', '03': 'Allier', '04': 'Alpes-de-Haute-Provence', '05': 'Hautes-Alpes',
        '06': 'Alpes-Maritimes', '07': 'Ardèche', '08': 'Ardennes', '09': 'Ariège', '10': 'Aube',
        '11': 'Aude', '12': 'Aveyron', '13': 'Bouches-du-Rhône', '14': 'Calvados', '15': 'Cantal',
        '16': 'Charente', '17': 'Charente-Maritime', '18': 'Cher', '19': 'Corrèze', '21': "Côte-d'Or",
        '22': "Côtes-d'Armor", '23': 'Creuse', '24': 'Dordogne', '25': 'Doubs', '26': 'Drôme',
        '27': 'Eure', '28': 'Eure-et-Loir', '29': 'Finistère', '2A': 'Corse-du-Sud', '2B': 'Haute-Corse',
        '30': 'Gard', '31': 'Haute-Garonne', '32': 'Gers', '33': 'Gironde', '34': 'Hérault',
        '35': 'Ille-et-Vilaine', '36': 'Indre', '37': 'Indre-et-Loire', '38': 'Isère', '39': 'Jura',
        '40': 'Landes', '41': 'Loir-et-Cher', '42': 'Loire', '43': 'Haute-Loire', '44': 'Loire-Atlantique',
        '45': 'Loiret', '46': 'Lot', '47': 'Lot-et-Garonne', '48': 'Lozère', '49': 'Maine-et-Loire',
        '50': 'Manche', '51': 'Marne', '52': 'Haute-Marne', '53': 'Mayenne', '54': 'Meurthe-et-Moselle',
        '55': 'Meuse', '56': 'Morbihan', '57': 'Moselle', '58': 'Nièvre', '59': 'Nord',
        '60': 'Oise', '61': 'Orne', '62': 'Pas-de-Calais', '63': 'Puy-de-Dôme', '64': 'Pyrénées-Atlantiques',
        '65': 'Hautes-Pyrénées', '66': 'Pyrénées-Orientales', '67': 'Bas-Rhin', '68': 'Haut-Rhin', '69': 'Rhône',
        '70': 'Haute-Saône', '71': 'Saône-et-Loire', '72': 'Sarthe', '73': 'Savoie', '74': 'Haute-Savoie',
        '75': 'Paris', '76': 'Seine-Maritime', '77': 'Seine-et-Marne', '78': 'Yvelines', '79': 'Deux-Sèvres',
        '80': 'Somme', '81': 'Tarn', '82': 'Tarn-et-Garonne', '83': 'Var', '84': 'Vaucluse',
        '85': 'Vendée', '86': 'Vienne', '87': 'Haute-Vienne', '88': 'Vosges', '89': 'Yonne',
        '90': 'Territoire de Belfort', '91': 'Essonne', '92': 'Hauts-de-Seine', '93': 'Seine-Saint-Denis',
        '94': 'Val-de-Marne', '95': "Val-d'Oise", '971': 'Guadeloupe', '972': 'Martinique', '973': 'Guyane',
        '974': 'La Réunion', '976': 'Mayotte'
    }
    
    df_reg['Region_Name'] = df_reg['Code_region'].astype(str).str.zfill(2).map(regions)
    df_dep['Region_Name'] = df_dep['Code_region'].astype(str).str.zfill(2).map(regions)
    
    df_reg['Code_region'] = df_reg['Code_region'].astype(str).str.zfill(2)
    df_dep['Code_departement'] = df_dep['Code_departement'].astype(str).str.zfill(2)
    df_dep['Code_region'] = df_dep['Code_region'].astype(str).str.zfill(2)
    df_dep['Département'] = df_dep['Code_departement'].map(departements)

    df_coords = pd.read_csv(path_coords, sep=";", decimal=",")
    df_coords['Code INSEE'] = df_coords['Code INSEE'].astype(str).str.zfill(5)
    df_com['CODGEO_2026'] = df_com['CODGEO_2026'].astype(str).str.zfill(5)
    df_coords[['lat_str', 'lon_str']] = df_coords['geo_point_2d'].str.split(', ', expand=True)
    df_coords['latitude'] = df_coords['lat_str'].str.replace('lat: ', '').astype(float)
    df_coords['longitude'] = df_coords['lon_str'].str.replace('lon: ', '').astype(float)

    df_com = pd.merge(df_com, df_coords[['Code INSEE', 'Code Postal', 'Commune', 'latitude', 'longitude']], left_on='CODGEO_2026', right_on='Code INSEE', how='left')

    def fix_big_cities(row):
        code = str(row['CODGEO_2026'])
        if code.startswith('751'): return 'PARIS'
        elif code.startswith('6938'): return 'LYON'
        elif code.startswith('132'): return 'MARSEILLE'
        return row['Commune']

    df_com['Commune'] = df_com.apply(fix_big_cities, axis=1)
    df_com = df_com.drop_duplicates(subset=['CODGEO_2026', 'annee', 'indicateur'])

    df_com['Code_departement'] = df_com['CODGEO_2026'].str[:2]
    dept_to_region = df_dep[['Code_departement', 'Region_Name']].drop_duplicates().set_index('Code_departement')['Region_Name'].to_dict()
    df_com['Region_Name'] = df_com['Code_departement'].map(dept_to_region)

    df_police = pd.read_csv(path_police, sep=",", decimal=".")
    df_police = df_police.rename(columns={
        'CODGEO': 'CODGEO_2026', 'ANNEE': 'annee', 'DEP': 'DEP',
        "Nombre d'agents de police municipale": 'agents_police',
        "Nombre d'ASVP": 'asvp',
        "Population municipale au 1er janvier de l'année d'enquête": 'pop_police'
    })
    df_police['CODGEO_2026'] = df_police['CODGEO_2026'].astype(str).str.zfill(5)
    df_police['DEP'] = df_police['DEP'].astype(str).str.zfill(2)
    df_police['annee'] = df_police['annee'].astype(int)
    df_police = df_police[['CODGEO_2026', 'annee', 'DEP', 'agents_police', 'asvp', 'pop_police']].fillna(0)

    df_com = pd.merge(df_com, df_police, on=['CODGEO_2026', 'annee'], how='left')
    df_com['agents_police'] = df_com['agents_police'].fillna(0)
    df_com['asvp'] = df_com['asvp'].fillna(0)

    return df_com, df_dep, df_reg, df_police

df_com, df_dep, df_reg, df_police = load_data()

st.title("French Crime & Delinquency Intelligence")

selected_years = (2016, 2023)
latest_year = 2023
selected_indicators = sorted(df_reg['indicateur'].unique())
selected_regions = sorted(df_reg['Region_Name'].dropna().unique())

mask = (df_reg['annee'] >= selected_years[0]) & (df_reg['annee'] <= selected_years[1]) & \
       (df_reg['indicateur'].isin(selected_indicators)) & (df_reg['Region_Name'].isin(selected_regions))

f_reg = df_reg[mask]
f_dep = df_dep[(df_dep['annee'] >= selected_years[0]) & (df_dep['annee'] <= selected_years[1]) & (df_dep['indicateur'].isin(selected_indicators)) & (df_dep['Region_Name'].isin(selected_regions))]
f_com = df_com[(df_com['annee'] >= selected_years[0]) & (df_com['annee'] <= selected_years[1]) & (df_com['indicateur'].isin(selected_indicators)) & (df_com['Region_Name'].isin(selected_regions))]
f_police = df_police[(df_police['annee'] >= selected_years[0]) & (df_police['annee'] <= selected_years[1])]

tab1, tab2, tab3, tab4, tab5 = st.tabs(["1. Data Context", "2. Overview", "3. Crime Analysis", "4. Police Analysis", "5. Decision Support"])

with tab1:
    st.header("Project Context & Data Sources")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Communal Crime Data", f"{len(df_com):,} rows")
    col2.metric("Departmental Crime Data", f"{len(df_dep):,} rows")
    col3.metric("Police Data", f"{len(df_police):,} rows")
    col4.metric("Crime Indicators", len(selected_indicators))
    
    st.subheader("Data Previews")
    st.write("Communal Crime Data Preview:")
    st.dataframe(df_com[['CODGEO_2026', 'Commune', 'annee', 'indicateur', 'nombre']].head(3), use_container_width=True, hide_index=True)
    st.write("Police Effectif Data Preview:")
    st.dataframe(df_police.head(3), use_container_width=True, hide_index=True)
    st.write("Departmental Crime Data Preview:")
    st.dataframe(df_dep.head(3), use_container_width=True, hide_index=True)

    
    csv = f_reg.to_csv(index=False).encode('utf-8')

    st.download_button(
        label="Download Filtered Crime Data (CSV)",
        data=csv,
        file_name='filtered_crime_data.csv',
        mime='text/csv',
    )

with tab2:
    st.header("Spatio-Temporal Overview")
    latest_reg = f_reg[f_reg['annee'] == latest_year]
    
    total_crimes = latest_reg['nombre'].sum()
    avg_rate = latest_reg['taux_pour_mille'].mean()
    top_reg = latest_reg.groupby('Region_Name')['nombre'].sum().idxmax() if not latest_reg.empty else "N/A"
    low_reg = latest_reg.groupby('Region_Name')['taux_pour_mille'].mean().idxmin() if not latest_reg.empty else "N/A"
    
    st.subheader("Crime KPIs")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Total Crimes ({latest_year})", f"{total_crimes:,.0f}")
    c2.metric("National Avg Rate", f"{avg_rate:.2f}")
    c3.metric("Most Affected Region", top_reg)
    c4.metric("Safest Region", low_reg)

    st.markdown("---")
    
    st.subheader("Police KPIs (Metropolitan > 15k hab)")
    latest_police = f_police[f_police['annee'] == latest_year]
    total_agents = latest_police['agents_police'].sum()
    avg_agents = latest_police['agents_police'].mean()
    
    dep_police = latest_police.groupby('DEP').agg({'agents_police': 'sum', 'pop_police': 'sum'})
    dep_police['agents_per_1000'] = (dep_police['agents_police'] / dep_police['pop_police']) * 1000
    dep_police = dep_police.dropna()
    
    dept_names = df_dep[['Code_departement', 'Département']].drop_duplicates().set_index('Code_departement')['Département'].to_dict()
    
    if not dep_police.empty:
        top_dep_code = dep_police['agents_per_1000'].idxmax()
        low_dep_code = dep_police['agents_per_1000'].idxmin()
        top_dep_name = f"{top_dep_code} - {dept_names.get(top_dep_code, '')}"
        low_dep_name = f"{low_dep_code} - {dept_names.get(low_dep_code, '')}"
        top_dep_val = dep_police.loc[top_dep_code, 'agents_per_1000']
        low_dep_val = dep_police.loc[low_dep_code, 'agents_per_1000']
    else:
        top_dep_name, low_dep_name, top_dep_val, low_dep_val = "N/A", "N/A", 0, 0

    p1, p2, p3, p4 = st.columns(4)
    p1.metric(f"Total Police Officers ({latest_year})", f"{total_agents:,.0f}")
    p2.metric("Avg Officers per Commune", f"{avg_agents:.1f}" if not np.isnan(avg_agents) else "0")
    p3.metric("Highest Staffed Dep (per 1000)", top_dep_name, f"{top_dep_val:.2f}")
    p4.metric("Lowest Staffed Dep (per 1000)", low_dep_name, f"{low_dep_val:.2f}")

    st.markdown("---")
    st.subheader("Interactive Map")
    
    map_metric = st.radio("Map Metric", ["Crime Rate (3D)", "Police Officers (3D)"], horizontal=True)
    
    map_data = f_com[f_com['annee'] == latest_year].groupby('CODGEO_2026').agg({
        'taux_pour_mille': 'mean', 'agents_police': 'first', 'latitude': 'first', 'longitude': 'first', 'Commune': 'first', 'Code Postal': 'first'
    }).reset_index()
    
    map_data = map_data.dropna(subset=['latitude', 'longitude', 'Commune']).sort_values('Code Postal')
    
    col_filter, col_reset = st.columns([3, 1])
    with col_filter:
        commune_options = [""] + [f"{row['Code Postal']} - {row['Commune']}" for index, row in map_data.iterrows()]
        selected_commune = st.selectbox("Focus on a Commune", commune_options)
    with col_reset:
        st.write("")
        st.write("")
        reset_map = st.button("Reset Map")

    if reset_map: selected_commune = ""

    view_lat, view_lon, view_zoom = 46.5, 2.5, 5

    if selected_commune:
        selected_cp = selected_commune.split(" - ")[0]
        map_data = map_data[map_data['Code Postal'] == selected_cp]
        if not map_data.empty:
            view_lat = map_data['latitude'].values[0]
            view_lon = map_data['longitude'].values[0]
            view_zoom = 10
    
    if map_metric == "Crime Rate (3D)":
        elevation_col, color_col = "taux_pour_mille", "taux_pour_mille * 20"
        tooltip_text = "{Commune} ({Code Postal})\nCrime Rate: {taux_pour_mille}"
    else:
        elevation_col, color_col = "agents_police", "agents_police * 10"
        tooltip_text = "{Commune} ({Code Postal})\nOfficers: {agents_police}"

    layer = pdk.Layer(
        "ColumnLayer", data=map_data, get_position=["longitude", "latitude"],
        get_elevation=elevation_col, elevation_scale=5000, radius=5000,
        get_fill_color=[color_col, "0", "145", 180], pickable=True, auto_highlight=True,
    )
    
    view_state = pdk.ViewState(latitude=view_lat, longitude=view_lon, zoom=view_zoom, pitch=45)
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip={"text": tooltip_text}))

with tab3:
    st.header("Crime Deep Analysis")
    
    st.subheader("Evolution of Average Crime Rate")
    trend = f_reg.groupby(['annee', 'Region_Name'])['taux_pour_mille'].mean().reset_index()
    fig1 = px.line(trend, x='annee', y='taux_pour_mille', color='Region_Name', markers=True, color_discrete_sequence=['#000091', '#E1000F', '#4d4dff', '#ffb3b3', '#808080'])
    st.plotly_chart(fig1, use_container_width=True)


    st.markdown("---")
    st.subheader("Long-Term Trend & Year-over-Year Evolution")
    
    
    yearly_total = f_reg.groupby('annee')['nombre'].sum().reset_index()
    yearly_total['YoY_Change_Pct'] = yearly_total['nombre'].pct_change() * 100
    
    fig_trend = px.line(
        yearly_total, x='annee', y='nombre', markers=True,
        title="Total Recorded Crimes Over Time with Trendline",
        labels={'annee': 'Year', 'nombre': 'Total Crimes'}
    )
    
    z = np.polyfit(yearly_total['annee'], yearly_total['nombre'], 1)
    p = np.poly1d(z)
    fig_trend.add_trace(
        go.Scatter(
            x=yearly_total['annee'], y=p(yearly_total['annee']),
            mode='lines', name='Linear Trend',
            line=dict(color='#E1000F', width=3, dash='dash')
        )
    )
    fig_trend.update_traces(marker=dict(color='#000091', size=8))
    st.plotly_chart(fig_trend, use_container_width=True)
    
    
    start_val = yearly_total.iloc[0]['nombre']
    end_val = yearly_total.iloc[-1]['nombre']
    global_change = ((end_val - start_val) / start_val) * 100
    
    if global_change > 0:
        st.error(f"Global Trend: Crime has increased by **{global_change:.1f}%** between {selected_years[0]} and {selected_years[1]}.")
    else:
        st.success(f"Global Trend: Crime has decreased by **{abs(global_change):.1f}%** between {selected_years[0]} and {selected_years[1]}.")

    
    
    st.markdown("---")
    st.subheader("Crime Distribution by Region")
    fig_box = px.box(f_reg, x='Region_Name', y='taux_pour_mille', color='Region_Name', 
                     title="Distribution of Crime Rates per Region (All Years)",
                     color_discrete_sequence=['#000091', '#E1000F', '#4d4dff', '#ffb3b3', '#808080'])
    fig_box.update_layout(showlegend=False)
    st.plotly_chart(fig_box, use_container_width=True)


    st.markdown("---")
    st.subheader("Crime Type Correlation Matrix")
    st.write("This matrix shows how different types of crimes evolve together. A value close to 1 (dark red) means they increase and decrease simultaneously.")
    
    
    pivot_crime = f_reg.pivot_table(index='annee', columns='indicateur', values='nombre', aggfunc='sum').fillna(0)
    corr_matrix = pivot_crime.corr()
    
    fig_corr = px.imshow(
        corr_matrix, 
        text_auto=True, 
        aspect="auto", 
        color_continuous_scale='RdBu_r',
        title="Correlation Between Crime Types (2016-2023)"
    )
    fig_corr.update_layout(height=600)
    st.plotly_chart(fig_corr, use_container_width=True)
    
    st.markdown("---")
    st.subheader("Evolution of Crime Composition (Stacked Area)")
    area_data = f_reg.groupby(['annee', 'indicateur'])['nombre'].sum().reset_index()
    fig_area = px.area(area_data, x='annee', y='nombre', color='indicateur', 
                       title="Evolution of Crime Types over Time",
                       color_discrete_sequence=['#000091', '#E1000F', '#4d4dff', '#ffb3b3', '#808080'])
    st.plotly_chart(fig_area, use_container_width=True)

    st.markdown("---")
    st.subheader("Crime Hierarchy (Sunburst Chart)")
    if not f_dep.empty:
        fig_sunburst = px.sunburst(f_dep, path=['Region_Name', 'Département', 'indicateur'], values='nombre',
                                   title="Crime Breakdown: Region > Department > Type")
        fig_sunburst.update_layout(height=800, margin=dict(t=50, l=25, r=25, b=25))
        st.plotly_chart(fig_sunburst, use_container_width=True)

    st.markdown("---")
    st.subheader("Deviation from National Average")
    nat_avg = latest_reg['taux_pour_mille'].mean()
    dev = latest_reg.groupby('Region_Name')['taux_pour_mille'].mean().reset_index()
    dev['Diff'] = dev['taux_pour_mille'] - nat_avg
    dev = dev.sort_values('Diff')
    fig2 = px.bar(dev, x='Diff', y='Region_Name', orientation='h', color='Diff', color_continuous_scale=[[0, '#000091'], [0.5, '#f4f6f9'], [1, '#E1000F']])
    fig2.update_layout(yaxis={'type': 'category'})
    st.plotly_chart(fig2, use_container_width=True)


    st.markdown("---")
    st.subheader("Comparison of Crimes Between Selected Communes")
    
    comp_year = f_com['annee'].max()
    comp_data_raw = f_com[f_com['annee'] == comp_year]
    
    major_cities = ['PARIS', 'LYON', 'MARSEILLE', 'TOULOUSE', 'NICE', 'NANTES', 'MONTPELLIER', 'STRASBOURG', 'BORDEAUX', 'LILLE', 'RENNES', 'REIMS', 'TOULON']
    comp_data_raw = comp_data_raw[comp_data_raw['Commune'].isin(major_cities)]
    
    all_com_names = sorted(comp_data_raw['Commune'].dropna().unique())
    default_coms = [c for c in ['PARIS', 'LYON', 'MARSEILLE'] if c in all_com_names]
    if not default_coms: default_coms = all_com_names[:3]
    
    selected_coms = st.multiselect("Select Communes to Compare", all_com_names, default=default_coms, key="compare_coms")
    
    if selected_coms:
        comp_data = comp_data_raw[comp_data_raw['Commune'].isin(selected_coms)]
        if not comp_data.empty:
            fig_comp = px.bar(comp_data, x='Commune', y='nombre', color='indicateur', barmode='group',
                              title=f"Crime Comparison in {comp_year}",
                              color_discrete_sequence=['#000091', '#E1000F', '#4d4dff', '#ffb3b3', '#808080'])
            st.plotly_chart(fig_comp, use_container_width=True)

    st.markdown("---")
    st.subheader("Comparison of Crimes Between Selected Regions")
    
    comp_reg_data_raw = f_reg[f_reg['annee'] == comp_year]
    all_reg_names = sorted(comp_reg_data_raw['Region_Name'].dropna().unique())
    default_regs = [r for r in ['Île-de-France', "Provence-Alpes-Côte d'Azur", 'Auvergne-Rhône-Alpes'] if r in all_reg_names]
    if not default_regs: default_regs = all_reg_names[:3]
    
    selected_regs_comp = st.multiselect("Select Regions to Compare", all_reg_names, default=default_regs, key="compare_regs_bar")
    
    if selected_regs_comp:
        comp_reg_data = comp_reg_data_raw[comp_reg_data_raw['Region_Name'].isin(selected_regs_comp)]
        if not comp_reg_data.empty:
            fig_comp_reg = px.bar(comp_reg_data, x='Region_Name', y='nombre', color='indicateur', barmode='group',
                                  title=f"Crime Comparison Between Regions in {comp_year}",
                                  color_discrete_sequence=['#000091', '#E1000F', '#4d4dff', '#ffb3b3', '#808080'])
            st.plotly_chart(fig_comp_reg, use_container_width=True)

    st.markdown("---")
    st.subheader("Crime Profile Comparison by Region (Radar)")
    
    all_radar_regs = sorted(f_reg['Region_Name'].dropna().unique())
    selected_radar_regs = st.multiselect("Select Regions for Radar Chart", all_radar_regs, default=all_radar_regs[:5], key="radar_regs")
    
    if selected_radar_regs:
        radar_data = f_reg[(f_reg['annee'] == comp_year) & (f_reg['Region_Name'].isin(selected_radar_regs))]
        radar_agg = radar_data.groupby(['Region_Name', 'indicateur'])['taux_pour_mille'].mean().reset_index()
        
        max_rates = radar_agg.groupby('indicateur')['taux_pour_mille'].max()
        radar_agg['norm'] = radar_agg.apply(lambda r: r['taux_pour_mille'] / max_rates[r['indicateur']] if max_rates[r['indicateur']] > 0 else 0, axis=1)
        
        fig_radar = px.line_polar(radar_agg, r='norm', theta='indicateur', color='Region_Name', line_close=True,
                                  color_discrete_sequence=['#000091', '#E1000F', '#4d4dff', '#ffb3b3', '#808080'])
        fig_radar.update_traces(fill='toself')
        st.plotly_chart(fig_radar, use_container_width=True)

   


with tab4:
    st.header("Police & Crime Correlation Analysis")
    
    st.subheader("National Evolution: Police vs Crime")
    evo_police = df_police.groupby('annee')['agents_police'].sum().reset_index()
    evo_crime = df_reg.groupby('annee')['taux_pour_mille'].mean().reset_index()
    evo_merged = pd.merge(evo_police, evo_crime, on='annee')
    
    fig_dual = go.Figure()
    fig_dual.add_trace(go.Scatter(x=evo_merged['annee'], y=evo_merged['agents_police'], name="Total Police Officers", line=dict(color='#000091', width=3)))
    fig_dual.add_trace(go.Scatter(x=evo_merged['annee'], y=evo_merged['taux_pour_mille'], name="Avg Crime Rate per 1000", yaxis='y2', line=dict(color='#E1000F', width=3)))
    
    fig_dual.update_layout(
        title="National Evolution: Police Staffing vs Average Crime Rate",
        xaxis=dict(title="Year"),
        yaxis=dict(title=dict(text="Total Police Officers", font=dict(color="#000091")), tickfont=dict(color="#000091")),
        yaxis2=dict(title=dict(text="Avg Crime Rate per 1000", font=dict(color="#E1000F")), tickfont=dict(color="#E1000F"), anchor="x", overlaying="y", side="right"),
        legend=dict(x=0.01, y=0.99, bgcolor="rgba(255,255,255,0.8)")
    )
    st.plotly_chart(fig_dual, use_container_width=True)

    st.markdown("---")
    st.subheader("Departmental Priority Scorecard")
    
    
    score_data = f_com[f_com['annee'] == latest_year].groupby('Code_departement').agg({
        'taux_pour_mille': 'mean', 
        'agents_police': 'sum', 
        'pop_police': 'sum',
        'Commune': 'first'
    }).reset_index()
    
    score_data = score_data[score_data['pop_police'] > 0]
    score_data['agents_per_1000'] = (score_data['agents_police'] / score_data['pop_police']) * 1000
    
    
    score_data['crime_norm'] = (score_data['taux_pour_mille'] - score_data['taux_pour_mille'].min()) / (score_data['taux_pour_mille'].max() - score_data['taux_pour_mille'].min())
    score_data['police_norm'] = (score_data['agents_per_1000'] - score_data['agents_per_1000'].min()) / (score_data['agents_per_1000'].max() - score_data['agents_per_1000'].min())
    
    
    score_data['Priority_Score'] = ((score_data['crime_norm'] * 0.7) + ((1 - score_data['police_norm']) * 0.3)) * 100
    
    
    score_data = score_data.sort_values('Priority_Score', ascending=False)
    
    st.dataframe(
        score_data[['Code_departement', 'taux_pour_mille', 'agents_per_1000', 'Priority_Score']].head(15),
        use_container_width=True,
        hide_index=True
    )
    st.caption("Priority Score = (70% Crime Rate deviation + 30% Lack of Police Staffing). A high score indicates an urgent need for intervention.")
    
    st.markdown("---")
    st.subheader("Crime Rate vs Police Staffing")
    
    scatter_data = f_com[f_com['annee'] == latest_year].groupby('CODGEO_2026').agg({
        'taux_pour_mille': 'mean', 'agents_police': 'first', 'pop_police': 'first', 'Commune': 'first'
    }).reset_index().dropna()
    
    scatter_data = scatter_data[scatter_data['pop_police'] > 0]
    scatter_data['agents_per_1000'] = (scatter_data['agents_police'] / scatter_data['pop_police']) * 1000
    
    if not scatter_data.empty:
        fig_scatter_corr = px.scatter(
            scatter_data, x='agents_per_1000', y='taux_pour_mille', 
            hover_name='Commune', 
            hover_data={'agents_police': True, 'pop_police': True},
            trendline="ols", trendline_color_override="#E1000F",
            title=f"Police Staffing vs Crime Rate per Commune ({latest_year})",
            labels={'agents_per_1000': 'Police per 1000', 'taux_pour_mille': 'Crime Rate per 1000'}
        )
        fig_scatter_corr.update_traces(marker=dict(color='#000091', size=8))
        st.plotly_chart(fig_scatter_corr, use_container_width=True)

    st.markdown("---")
    st.subheader("Top 10 Most Populated Communes: Crime Rate")
    if not scatter_data.empty:
        top_pop = scatter_data.nlargest(10, 'pop_police').sort_values('taux_pour_mille', ascending=True)
        fig_top_pop = px.bar(
            top_pop, x='taux_pour_mille', y='Commune', orientation='h',
            color='taux_pour_mille', color_continuous_scale=[[0, '#f4f6f9'], [1, '#000091']],
            title=f"Crime Rate in the 10 Largest Communes ({latest_year})"
        )
        st.plotly_chart(fig_top_pop, use_container_width=True)

    st.markdown("---")
    st.subheader("High Staffing / Low Crime vs Low Staffing / High Crime")
    
    if not scatter_data.empty:
        low_crime_high_police = scatter_data[scatter_data['agents_per_1000'] > scatter_data['agents_per_1000'].median()]
        low_crime_high_police = low_crime_high_police.nsmallest(10, 'taux_pour_mille')
        
        fig_low_crime = px.bar(
            low_crime_high_police, x='taux_pour_mille', y='Commune', orientation='h',
            color='agents_per_1000', color_continuous_scale=[[0, '#f4f6f9'], [1, '#000091']],
            title=f"Top 10 Communes: High Police Staffing, Low Crime Rate ({latest_year})",
            labels={'taux_pour_mille': 'Crime Rate per 1000', 'agents_per_1000': 'Officers per 1000'}
        )
        st.plotly_chart(fig_low_crime, use_container_width=True)
        
        high_crime_low_police = scatter_data[scatter_data['agents_per_1000'] < scatter_data['agents_per_1000'].median()]
        high_crime_low_police = high_crime_low_police.nlargest(10, 'taux_pour_mille')
        
        fig_high_crime = px.bar(
            high_crime_low_police, x='taux_pour_mille', y='Commune', orientation='h',
            color='agents_per_1000', color_continuous_scale=[[0, '#E1000F'], [1, '#f4f6f9']],
            title=f"Top 10 Communes: Low Police Staffing, High Crime Rate ({latest_year})",
            labels={'taux_pour_mille': 'Crime Rate per 1000', 'agents_per_1000': 'Officers per 1000'}
        )
        st.plotly_chart(fig_high_crime, use_container_width=True)

with tab5:
    st.header("Decision Support & Recommendations")
    
    st.markdown("""
    <div class="report-box">
        <h4>Executive Summary</h4>
        <p>
            This dashboard analyzes the spatial and temporal dynamics of recorded crime in France, correlating them with municipal police staffing. 
            The objective is to identify structural trends, geographical disparities, and priority zones for resource allocation. 
            Our analysis reveals a strong resilience of crime post-Covid, a high correlation between specific property crimes, and a paradoxical relationship between police density and recorded crime rates.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="report-box">
        <h4>1. The Post-Covid Rebound and Structural Trends</h4>
        <p>
            The <b>Long-Term Trend</b> analysis reveals a structural shift: after a temporary drop during the 2020 lockdowns, recorded crime surged in 2021 and 2022, surpassing pre-pandemic levels. 
            This indicates that the 2020 decrease was an anomaly driven by restricted mobility, not a structural improvement in security. 
            <b>Implication:</b> Law enforcement must prepare for a sustained high volume of activity post-pandemic, requiring long-term budget adjustments rather than temporary measures.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="report-box">
        <h4>2. Crime Ecosystems: The Correlation Matrix</h4>
        <p>
            The <b>Correlation Matrix</b> highlights distinct "crime ecosystems." There is a strong positive correlation (dark red) between vehicle-related crimes (theft from vehicles, vehicle theft, accessory theft) and property crimes (burglaries). 
            <b>Implication:</b> These crimes are likely driven by the same networks. Rather than dispersing resources, police departments should implement targeted, multi-crime operations in specific neighborhoods to disrupt these networks. 
            Addressing one type of property crime could naturally reduce the others.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="report-box">
        <h4>3. The Efficiency Paradox and Priority Zones</h4>
        <p>
            The correlation analysis between <b>Police Staffing and Crime Rates</b> shows a positive trend: communes with more police officers per capita generally record higher crime rates. 
            This is not a causal relationship (police do not cause crime); rather, it reflects the reality that dense urban centers, which naturally have higher crime rates due to anonymity and population density, are allocated more resources. 
            However, our <b>Departmental Priority Scorecard</b> identifies outliers: departments with exceptionally high crime rates but low police staffing. 
            <b>Implication:</b> Resource allocation must shift from a static, population-based model to a dynamic model that considers the actual "stress" on the police force (crimes per officer).
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Strategic Recommendations")
    st.markdown("""
    <div class="rec-box">
        <p><strong>1. Dynamic Resource Allocation:</strong> Abandon uniform budgeting. Use the Priority Scorecard to identify the Top 10 departments where crime is high but police density is critically low. Reallocate both municipal and national police resources to these specific "red zones."</p>
    </div>
    <div class="rec-box">
        <p><strong>2. Targeted Disruption of Crime Networks:</strong> Instead of treating "burglary" and "vehicle theft" as separate issues, create integrated task forces that target the logistical networks supporting these crimes, as the correlation matrix proves they operate in the same areas.</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### Documented Limitations")
    st.markdown("""
    <div class="limit-box">
        <p><b>What you should NOT conclude:</b> This dashboard relies strictly on <i>recorded</i> crimes. A decrease in the charts could indicate a true drop in crime, or it could simply mean a decrease in reporting rates, a change in police recording practices, or a shift in law enforcement priorities. Furthermore, the police dataset only covers municipalities with over 15,000 inhabitants, so it does not represent the entire national territory. Finally, <b>correlation does not imply causation</b>.</p>
    </div>
    """, unsafe_allow_html=True)