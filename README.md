# RetailPulse: E-Commerce Sales and Retention Analytics

Python (pandas) ETL, SQLite, SQL, statistical testing, Flask API, Chart.js dashboard.

![Dashboard](docs/dashboard.png)

## Overview

RetailPulse is an end-to-end e-commerce analytics project that explores sales performance, customer behaviour, product profitability, and customer retention.

The project transforms raw e-commerce data into meaningful business insights through a data cleaning pipeline, SQL analytics, statistical analysis, and an interactive dashboard.

It is designed to demonstrate how data can be processed, analysed, and presented to support business decisions.

## Key Features

- **Data Cleaning & ETL:** Processes raw datasets using Python and pandas, including handling deliberately introduced data-quality issues.
- **SQL Analytics:** Uses SQLite queries to analyse revenue, orders, products, and customer behaviour.
- **Sales Analysis:** Tracks revenue, profit, order trends, and category performance.
- **Customer Segmentation:** Uses RFM analysis to understand customer purchasing behaviour.
- **Cohort Analysis:** Examines customer retention patterns over time.
- **Statistical Testing:** Compares delivery delays and return rates using confidence intervals.
- **Interactive Dashboard:** Presents business insights through a Flask application and Chart.js visualisations.
- **Filtering & Export:** Supports dashboard filters and filtered CSV exports.
- **Automated Tests:** Includes pytest tests for important application and analytical behaviour.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and application logic |
| Pandas | Data cleaning and transformation |
| SQLite | Database management |
| SQL | Business and customer analytics |
| Flask | Backend and API |
| Chart.js | Dashboard visualisations |
| HTML / CSS / JavaScript | Frontend |
| NumPy / SciPy | Numerical and statistical analysis |
| Pytest | Application testing |
| Jupyter Notebook | Exploratory data analysis |

## Key Findings (Simulated Data)

| What I saw | Why it matters | What I would do |
|---|---|---|
| Orders taking over 4 days are returned more: 14.9% vs 5.4% (difference 9.6 points, 95% CI 7.2 to 11.9) | Returns cost revenue and handling | Track slow routes and test faster delivery on a sample |
| Electronics is about 46% of revenue at a 31.8% margin | Heavy reliance on one category | Cross-sell other categories with electronics |
| 171 at-risk customers account for about ₹20 lakh of past revenue | Valuable buyers are going quiet | Run a win-back offer with a control group |

## Project Structure

```text
retailpulse/
│
├── analysis.ipynb       # Exploratory data analysis
├── app.py               # Flask application and API
├── etl.py               # Data generation, cleaning and ETL
├── queries.py           # SQL analytics queries
├── test_app.py          # Automated tests
├── requirements.txt     # Python dependencies
├── Procfile             # Deployment configuration
│
├── templates/
│   └── index.html       # Dashboard interface
│
└── docs/
    └── dashboard.png    # Dashboard screenshot
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/imalx08/retailpulse.git
cd retailpulse
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**macOS / Linux**
```bash
source .venv/bin/activate
```

**Windows**
```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Generate and process the data

```bash
python etl.py
```

This builds the SQLite database and generates the required raw CSV files.

### 5. Run the application

```bash
python app.py
```

Open the dashboard:

```text
http://127.0.0.1:5000
```

### 6. Run automated tests

```bash
python -m pytest -v
```

### 7. Explore the analysis notebook

```bash
jupyter notebook analysis.ipynb
```

## Analytical Definitions

- **Tables:** customers, products, orders, order_items.
- **Revenue and profit:** Delivered orders only, after discount. Profit is gross.
- **Return rate:** Returned / non-cancelled orders.
- **Repeat rate:** Selected customers with 2+ delivered orders across their full history.
- **Cohort month:** First order in the full history (for the chosen city and category). Cohorts under 10 customers are hidden.
- **Category filtering:** With a category filter, order counts and average order value cover only that category's items.
- **Period comparison:** The equally long period just before the From date.

## Testing

The project includes automated tests using pytest to check important application behaviour, including:

- Dashboard totals and consistency.
- City and category filtering.
- Date filtering and invalid date handling.
- CSV export filtering.
- SQL injection-like input handling.
- Cohort analysis boundaries.
- Previous-period comparisons and cancelled-order behaviour.

Run all tests using:

```bash
python -m pytest -v
```

## Data & Limitations

The dataset is synthetic, generated by `etl.py` with a fixed seed, with deliberate errors to clean.

The delay effect on returns is built into the simulation, so it demonstrates the method only.

The findings are intended to demonstrate analytical techniques and should not be interpreted as real-world business conclusions.

## Hosting

A `Procfile` is included for hosts that run:

```text
gunicorn app:app
```

---

**Built by [Alex](https://github.com/imalx08)**

[GitHub Profile](https://github.com/imalx08)
