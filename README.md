# System Capacity & Care Load Analytics for Unaccompanied Children (2023–2025)

An end-to-end healthcare systems engineering and operational analytics project evaluating the care pipeline for Unaccompanied Alien Children (UAC) across U.S. Customs and Border Protection (CBP) and the Department of Health and Human Services (HHS) / Office of Refugee Resettlement (ORR).

Developed for internship requirements, policy researchers, and healthcare operations stakeholders.

---

## 🌟 Key Features

1. **Integrated Data Pipeline & Auditing (`src/data_loader.py`):**
   - Automated ingestion of daily operations reports spanning January 2023 through December 2025.
   - String cleaning, numeric normalization, and date parsing.
   - Logical constraint auditing (verifying $Transfers \le CBP\ Custody + Apprehensions$ and $Discharges \le HHS\ Care$).
   - Continuous daily time-series indexing with smart stock/flow interpolation.

2. **Derived Healthcare Capacity Metrics (`src/metrics.py`):**
   - **Total System Care Load:** Active combined census ($CBP + HHS$).
   - **Net Daily Intake:** Imbalance between incoming transfers and sponsor releases.
   - **Discharge Offset Ratio ($R^{offset}$):** Leading indicator of shelter equilibrium.
   - **Care Load Volatility Index:** Rolling coefficient of variation.
   - **Backlog Tracking & Positive Streak Counters:** Detecting prolonged capacity strain windows.

3. **Predictive Time-Series Forecasting Engine (`src/forecasting.py`):**
   - Exponential Smoothing (Holt’s Linear Trend Model) with supervised autoregressive features.
   - 30, 60, and 90-day forward projections with $80\%$ and $95\%$ prediction intervals.
   - Holdout backtest validation evaluating MAE, RMSE, and MAPE.
   - Scenario modeling: Baseline, Mild Surge (+20%), Severe Surge (+50%), and Accelerated Reunification (+25%).

4. **Dynamic What-If Stress & Staffing Simulator (`src/simulation.py`):**
   - Interactive stock-and-flow pipeline simulation.
   - Dynamic bed saturation detection and licensed capacity breach calculators.
   - Real-time calculation of federally mandated child care, case management, mental health, and nursing FTE staffing requirements.

5. **Interactive Streamlit Web Dashboard (`app.py`):**
   - 6 Dedicated Analytical Panes:
     - 📊 **System Load Overview Pane:** High-level trends and annual regime analysis.
     - 🔄 **CBP vs. HHS Pipeline Dynamics:** Transfer bottlenecks and custody duration.
     - 📈 **Net Intake & Backlog Diagnostics:** Deficit accumulation curves and volatility indices.
     - 🔮 **Predictive Capacity Forecasting:** Interactive horizon sliders and scenario selector.
     - ⚡ **What-If Influx Simulator:** Real-time bed exhaustion and clinical workforce planner.
     - 🔍 **Quality Audit & Data Explorer:** Live table with searchable filters and CSV export.

6. **Comprehensive Documentation & Reports:**
   - 📄 [Full Research Paper](reports/RESEARCH_PAPER.md): Complete academic analysis with mathematical formulations, tabular results, and policy recommendations.
   - 📋 [Executive Summary](reports/EXECUTIVE_SUMMARY.md): Tailored briefing for federal and congressional leadership.

---

## 📁 Project Structure

```
uac-capacity-analytics/
├── data/
│   └── dataset.csv                 # Raw dataset (2023-2025 operational records)
├── src/
│   ├── __init__.py
│   ├── data_loader.py              # Ingestion, validation, and daily resampling
│   ├── metrics.py                  # Healthcare capacity formulations & KPI calculations
│   ├── forecasting.py              # Time series models and prediction intervals
│   └── simulation.py               # Stock-and-flow capacity stress simulator
├── reports/
│   ├── RESEARCH_PAPER.md           # Formal academic research report
│   └── EXECUTIVE_SUMMARY.md        # Executive briefing for HHS/CBP leadership
├── tests/
│   └── test_analytics.py           # Comprehensive unit test suite (7 tests)
├── app.py                          # Streamlit analytical web application
├── requirements.txt                # Python package dependencies
└── README.md                       # Documentation & setup guide
```

---

## 🚀 Quickstart & Setup

### 1. Prerequisites
Ensure Python 3.9+ is installed.

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Unit Test Suite
Verify that all data pipelines, metric formulations, and simulation logic pass:
```bash
python -m unittest discover -s tests
```

### 4. Launch the Streamlit Web Application
Run the dashboard locally:
```bash
streamlit run app.py
```
Once launched, navigate to `http://localhost:8501` in your web browser.

---

## 📊 Summary of Operational Regimes (2023–2025)

| Period | Regime Name | Mean Daily Intake | Mean Active Shelter Census | Mean Daily Discharges | Operational Status |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **2023** | High-Load Baseline | 117.6 / day | 8,646 children | 288.0 / day | High capacity managed via high discharge velocity |
| **2024** | Peak Inflow & Custody Strain | 148.1 / day | 7,043 children | 205.9 / day | CBP bottlenecks; peak custody of 531 minors |
| **2025** | Structural Relief & Drawdown | 13.0 / day | 2,543 children | 29.0 / day | Historic intake drop; system stabilization |

---

## 🛡️ License & Compliance
This analysis utilizes public operational reporting from the U.S. Department of Health and Human Services (HHS) and U.S. Customs and Border Protection (CBP). Intended for academic, research, and healthcare capacity planning purposes.
