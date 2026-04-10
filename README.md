# Urban Carbon Emission Analysis — 36 U.S. Cities (2000–2023)

**Cornell MEng Capstone Project**

End-to-end analysis of CO₂ emission trends across 36 U.S. cities using EDGAR 2024 GHG gridded data. Covers ETL from raw NetCDF files, multi-sector aggregation, statistical distribution testing, and temporal pattern analysis.

---

## Study Area

![36 U.S. Cities](figures/US_36_Cities_Map.png)

---

## Key Findings

- **New York City** leads with ~96,000 ton/yr avg emission flux; **Anna Maria Island, FL** has the lowest at ~537 ton/yr.
- Emission distributions are significantly non-normal across all 36 cities (AD, D'Agostino, KS tests all reject normality).
- Transport and Buildings are the dominant sectors in most mid-to-large cities.
- Von Mises distribution provides a better fit than normal for circular/seasonal emission patterns in NYC transport data.

### Emission by Sector — All Cities

![Long-Term Average Emission Flux by Sector](figures/City_Sector_Clustered_Bars.png)

### Cross-Sector Correlation

![City-Level Correlation Across Sector Pairs](figures/correlation_boxplot.png)

### Statistical Distribution Testing (Power & Transport Sectors)

![Anderson-Darling & D'Agostino Statistics](figures/statistics/Anderson_Darling_Dagostino_Statistics_Power+Transport.png)

### NYC Transport — Distribution Fit & Seasonal Pattern

| Distribution Fits | Von Mises Circular Fit |
|:-:|:-:|
| ![Distribution Fits](figures/new_york_transport/Distribution_Fits_Transport_New_York.png) | ![Circular Test](figures/new_york_transport/Circular_Test_Transportation_New_York.png) |

---

## Data Source

[EDGAR 2024 GHG Database](https://edgar.jrc.ec.europa.eu/) — CO₂ emission flux at 0.1° × 0.1° grid resolution, monthly, 2000–2023.

Sectors analyzed: Buildings, Transport, Power, Fuel Exploitation, Industrial, Agriculture, Waste.

> **Raw data not included** (too large for GitHub). Download the relevant sector `.nc` files from EDGAR and place them in `data/raw/`.

---

## Project Structure

```
├── src/                          # ETL scripts
│   ├── Gridmap_Local_DataOutput.py       # Main extraction script (NetCDF → CSV)
│   └── Gridmap_Local_DataOutput_Original.py
│
├── notebooks/
│   ├── 01_Data_Extraction.ipynb          # Extract emissions at city grid points
│   ├── 02_AD_Dagostino_Test.ipynb        # Anderson-Darling & D'Agostino normality tests
│   ├── 03_City_Data_Analysis.ipynb       # City-level trend and sector analysis
│   ├── 04_Correlation_Analysis.ipynb     # Cross-sector and cross-city correlations
│   ├── 05_Distribution_ML.ipynb          # Distribution fitting + ML anomaly detection
│   ├── 06_KS_VonMises_Test.ipynb         # KS test with Von Mises distribution
│   ├── 07_Histogram_Yearly.ipynb         # Yearly emission histograms
│   └── 08_Transport_Analysis.ipynb       # NYC transport deep-dive
│
├── data/
│   ├── raw/          # EDGAR .nc files by sector (gitignored)
│   ├── processed/    # Per-sector CSVs extracted from .nc files (gitignored)
│   ├── outputs/      # Aggregated multi-sector emission flux CSVs (gitignored)
│   └── summary/      # Small summary CSVs (city grids, long-term averages)
│
├── results/                      # Statistical test outputs (CSV)
│   ├── anderson_darling_dagostino_pvalue_only.csv
│   ├── ks_test_results.csv
│   ├── ks_test_results_with_vonmises.csv
│   ├── kuiper_monthly_results.csv
│   ├── flux_circular_test_results.csv
│   └── methods_comparison.csv    # Comparison of statistical methods (SW, AD, KS, KDE, GAN, AE)
│
├── figures/                      # All visualizations
│   ├── US_36_Cities_Map.png
│   ├── Ranking.png
│   ├── City_Sector_Clustered_Bars.png
│   ├── correlation_boxplot.png
│   ├── statistics/               # AD & KS test statistic plots
│   ├── correlation/              # City-wise correlation boxplot
│   └── new_york_transport/       # NYC transport: circular test, QQ plot, distribution fits
│
└── reports/                      # Final deliverables
    ├── Urban_Emissions_Analytics_Report.docx
    └── MEng Project Report.pptx
```

---

## Pipeline Overview

```
EDGAR .nc files (NetCDF, 0.1° grid)
        ↓  src/Gridmap_Local_DataOutput.py
Per-sector CSVs  (city × month × year)
        ↓  notebooks/01_Data_Extraction.ipynb
Aggregated emission flux CSVs
        ↓  notebooks/03–08
Statistical analysis, distribution fitting, ML
        ↓
figures/ + results/
```

---

## Tech Stack

- **Python**: `netCDF4`, `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `scikit-learn`
- **Data formats**: NetCDF4, CSV
- **Analysis**: Anderson-Darling, D'Agostino-Pearson, Kolmogorov-Smirnov, Kuiper, Von Mises, KDE
- **Scale**: 36 cities × 7 sectors × 24 years × 12 months = ~72,000 data points per sector

---

## Setup

```bash
pip install netCDF4 numpy pandas scipy matplotlib seaborn scikit-learn jupyter
```

Place EDGAR `.nc` files in `data/raw/<sector_name>/`, then run notebooks in order.
