# French Crime & Delinquency Intelligence Dashboard

## Project Overview
This project is an interactive Business Intelligence (BI) dashboard built with Streamlit. It analyzes the evolution of recorded crime across French territories (communes, departments, regions) from 2016 to 2023 and correlates it with municipal police staffing.

**Main Business Question:** How does the volume and nature of recorded crime evolve across French territories, and where should law enforcement prioritize their resources?

**Target user:** a regional/prefectural public-safety authority or a city security director.
**Decisions supported:** where to reallocate police resources, which crime types to target jointly, and which territories require further investigation.

**Business questions**
- **Q1.** How has recorded crime evolved over time, and what happened after the Covid-19 period?
- **Q2.** Which regions and departments deviate most from the benchmark?
- **Q3.** Which departments combine high crime and low police staffing?
- **Q4.** Which crime types evolve together?

## Project Structure
```
├── app.py
├── requirements.txt
├── README.md
├── Videofile.mp4
├── data/            (the 5 raw files, see below)
└── src/
    ├── __init__.py
    ├── constants.py
    ├── data.py
    └── analytics.py
```

## Features
- **Executive Overview:** KPIs on total crimes, average rates, most/least affected regions, police staffing and crimes per officer.
- **Data Context & Quality:** sources, cleaning steps, missing values, duplicates, outliers (IQR), counting units.
- **Overview & Map:** interactive 3D map (crime rate or police officers per commune) with a searchable dropdown, and a Actual vs Benchmark table (Region / Department).
- **Crime Analysis:** trends, year-over-year change, distribution (boxplots), correlation matrix, stacked areas, sunburst, rankings, commune/region comparisons, radar.
- **Police Analysis:** police vs crime evolution, Departmental Priority Scorecard (adjustable weights), scatter plot with regression line, high/low staffing anomalies.
- **Decision Support / Recommendations:** three key insights, two recommendations and a documented limitation, computed from the current filters.
- **Export:** CSV downloads of filtered data and of the scorecard.

## Data Sources & Download Instructions

Due to GitHub file size limits, the raw datasets are **excluded** from this repository. You must download them and place them in the ```data/``` folder.

### 1. Crime Data (SSMSI)
*   **Source:** [Bases statistiques communale, départementale et régionale de la délinquance](https://www.data.gouv.fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales?resource_id=44ef4323-1097-48d5-8719-3c544b55d294)
*   **Files to download:**
    *   ```COM - Base statistique communale...``` (CSV.GZ): keep the name or rename to ```base_communale.csv```
    *   ```DEP - Base statistique départementale...``` (CSV): keep the name or rename to ```base_departementale.csv```
    *   ```REG - Base statistique régionale...``` (CSV): keep the name or rename to ```base_regionale.csv```

### 2. Police Data (Ministry of Interior)
*   **Source:** [Effectifs de police municipale par commune](https://www.data.gouv.fr/datasets/effectifs-de-police-municipale-par-commune-france-entiere-2013-2024)
*   **File to download:** select the dataset **"Communes métropolitaines > 15 000 hab (déc 2013-déc 2024)"** in CSV format.
*   **Action:** keep the name or rename the file to ```police_effectifs.csv```.

### 3. Geographic Coordinates (INSEE to GPS)
*   **Source:** [Correspondance Code INSEE - Code Postal](https://public.opendatasoft.com/explore/assets/correspondance-code-insee-code-postal/view/)
*   **Action:** export the dataset as CSV. Keep the name or rename it to ```communes_coords.csv```.

## Installation & Setup

### 1. Clone the repository
```bash
git clone https://github.com/imtoatb/projet_delinquance
cd projet_delinquance
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Download the data
Follow the "Data Sources" section above and place all 5 files inside the ```data/``` folder. The code automatically detects the files if they start with "COM -", "DEP -", "REG -", "Communes métropolitaines" or "Correspondance" (or use the fixed names given above).

### 4. Run the application
```bash
streamlit run app.py
```

## Requirements
Streamlit, Pandas, Plotly, PyDeck, Statsmodels (needed for the regression trendline), Numpy. See ```requirements.txt```.

## Methodology Notes
- Codes (INSEE, department, region) are converted to zero-padded strings; duplicates are removed; Paris, Lyon and Marseille arrondissements are grouped under the city name.
- Missing values (statistical secrecy on small counts) are kept as missing, never replaced by zero.
- Police data covers metropolitan communes above 15,000 inhabitants only; communes outside the survey keep NaN.
- **Priority Score** = (w × normalized crime rate + (1 − w) × (1 − normalized officers per 1,000)) × 100, using min-max scaling. The weight w is chosen by the analyst (adjustable in the sidebar) and is not objectively correct.
- Heavy computations are cached with Streamlit (```st.cache_resource``` / ```st.cache_data```).

## Limitations
This dashboard analyzes **recorded crimes only** (registered by police and gendarmerie). A decrease in the charts could reflect a real drop in crime or a decrease in reporting rates. The counting unit (```unite_de_compte```) varies by crime type, so aggregating all indicators into a single "Total Crime" figure must be interpreted with caution. The police dataset only covers municipalities with over 15,000 inhabitants. **Correlation does not imply causation.**