# French Crime & Delinquency Intelligence Dashboard

## Project Overview
This project is an interactive Business Intelligence (BI) dashboard built with Streamlit. It analyzes the evolution of recorded crime across French territories (communes, departments, regions) from 2016 to 2025. 

The main business question driving this analysis is:
> **How does the volume and nature of recorded crime evolve across French territories, and where should law enforcement prioritize their resources?**

## Features
- **Executive Overview:** KPIs on total crimes, national average rates, most/least affected regions.
- **Spatio-Temporal Analysis:** An interactive 3D map showing crime rates per commune, with a searchable dropdown to focus on specific cities.
- **Deep Analysis:** Evolution trends, deviation from national average benchmarks, and radar charts to compare crime profiles across departments.
- **Regional Insights:** Drill-down by region, showing crime distribution and detailed tables of all communes within that region.
- **Decision Support:** Key insights, actionable recommendations, and documented limitations.

## Data Source
The data is sourced from the **SSMSI (Service statistique ministériel de la sécurité intérieure)** via the French Open Data portal:
[Bases statistiques de la délinquance (data.gouv.fr)](https://www.data.gouv.fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales)

## Installation & Setup

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd projet_delinquance
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Download the Data (Important)
Due to GitHub file size limits, the communal dataset (```base_communale.csv.gz```, ~38 MB) is **excluded** from this repository.

You must download the following files from [data.gouv.fr](https://www.data.gouv.fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales) and place them in the ```data/``` folder:
1. ```base_communale.csv.gz``` (or ```base_communale.csv```)
2. ```base_departementale.csv```
3. ```base_regionale.csv```

Additionally, download a file mapping INSEE codes to GPS coordinates and postal codes (e.g., from OpenDataSoft) and name it ```communes_coords.csv```. Place it in the ```data/``` folder.

### 4. Run the application
```bash
streamlit run app.py
```

## Requirements
See ```requirements.txt``` for the full list of dependencies (Streamlit, Pandas, Plotly, PyDeck).

## Limitations
This dashboard analyzes **recorded crimes only** (crimes registered by police and gendarmerie). A decrease in the charts could reflect a real drop in crime or a decrease in reporting rates. Furthermore, the counting unit (```unite_de_compte```) varies by crime type, so aggregating all indicators into a single "Total Crime" figure must be interpreted with caution.
