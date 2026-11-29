# French Crime & Delinquency Intelligence Dashboard

## Project Overview
This project is an interactive Business Intelligence (BI) dashboard built with Streamlit. It analyzes the evolution of recorded crime across French territories (communes, departments, regions) from 2016 to 2023 and correlates it with municipal police staffing.

**Main Business Question:** How does the volume and nature of recorded crime evolve across French territories, and where should law enforcement prioritize their resources?

## Features
- **Executive Overview:** KPIs on total crimes, national average rates, most/least affected regions, and police staffing.
- **Spatio-Temporal Analysis:** An interactive 3D map showing crime rates or police officers per commune, with a searchable dropdown.
- **Deep Analysis:** Evolution trends (line charts, stacked areas), distribution (boxplots), hierarchy (sunburst), and benchmark deviations.
- **Police vs Crime:** Scatter plots with regression lines, identifying anomalies where crime is high but police presence is low.
- **Decision Support:** Key insights with concrete examples, actionable recommendations, and documented limitations.

## Data Sources & Download Instructions

Due to GitHub file size limits, the raw datasets are **excluded** from this repository. You must download them and place them in the ```data/``` folder.

### 1. Crime Data (SSMSI)
*   **Source:** [Bases statistiques communale, départementale et régionale de la délinquance](https://www.data.gouv.fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales?resource_id=44ef4323-1097-48d5-8719-3c544b55d294)
*   **Files to download:**
    *   ```COM - Base statistique communale...``` (CSV.GZ) -> Keep the name or rename to ```base_communale.csv```
    *   ```DEP - Base statistique départementale...``` (CSV) -> Keep the name or rename to ```base_departementale.csv```
    *   ```REG - Base statistique régionale...``` (CSV) -> Keep the name or rename to ```base_regionale.csv```

### 2. Police Data (Ministry of Interior)
*   **Source:** [Effectifs de police municipale par commune](https://www.data.gouv.fr/datasets/effectifs-de-police-municipale-par-commune-france-entiere-2013-2024)
*   **File to download:** Select the dataset **"Communes métropolitaines > 15 000 hab (déc 2013-déc 2024)"** in CSV format.
*   **Action:** Keep the name or rename the file to ```police_effectifs.csv```.

### 3. Geographic Coordinates (INSEE to GPS)
*   **Source:** [Correspondance Code INSEE - Code Postal](https://public.opendatasoft.com/explore/assets/correspondance-code-insee-code-postal/view/)
*   **Action:** Export the dataset as CSV. Keep the name or rename it to ```communes_coords.csv```.

## Installation & Setup

### 1. Clone the repository
```bash
git clone <https://github.com/imtoatb/projet_delinquance>
cd projet_delinquance
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```
*(Make sure ```statsmodels``` is included in your requirements for the trendline).*

### 3. Download the Data
Follow the instructions in the "Data Sources" section above and place all 5 files inside the ```data/``` folder. The code is designed to automatically detect the files if they start with "COM -", "DEP -", "REG -", "Communes métropolitaines", or "Correspondance".

### 4. Run the application
```bash
streamlit run app.py
```

## Requirements
See ```requirements.txt``` for the full list of dependencies (Streamlit, Pandas, Plotly, PyDeck, Statsmodels, Numpy).

## Limitations
This dashboard analyzes **recorded crimes only** (crimes registered by police and gendarmerie). A decrease in the charts could reflect a real drop in crime or a decrease in reporting rates. Furthermore, the counting unit (```unite_de_compte```) varies by crime type, so aggregating all indicators into a single "Total Crime" figure must be interpreted with caution. Finally, the police dataset only covers municipalities with over 15,000 inhabitants, so it does not represent the entire national territory. **Correlation does not imply causation.**