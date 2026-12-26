# RetailPulse: online retail sales and retention analytics
Python (pandas) ETL, SQLite, SQL (CTEs, window functions), Flask API, Chart.js dashboard.

![Dashboard](docs/dashboard.png)

## Findings (December 2010 to December 2011)
| What I saw | Why it matters | What I would do |
|---|---|---|
| 901 "Champion" customers bring 66% of identified-customer revenue (£8.47M) | Revenue depends on a small, loyal group | Protect them with early access and account support |
| 513 at-risk customers account for £813K of past revenue | Valuable buyers are going quiet | Run a win-back offer with a control group |
| The UK is 85% of net revenue | One market carries the business | Test growth in the Netherlands, Ireland and Germany |
| Cancellations are 14.8% of invoices but 4.6% of gross sales value | Frequent, mostly smaller reversals add handling work | Record cancellation reasons |
| Median order: £385 international, £300 UK (95% bootstrap CI of difference £66 to £108) | International orders tend to be larger | Check shipping costs and margins before investing |

## Data
[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) by Daqing Chen, licensed CC BY 4.0.
I cleaned and aggregated it into `data/retail.db.gz`, so the app runs without the Excel file.
To rebuild: download the file into this folder, then run `python etl.py`.

## Run
    pip install -r requirements.txt
    python app.py          # open http://127.0.0.1:5000 (on macOS: flask --app app run --port 5001)
    python -m pytest
    jupyter notebook analysis.ipynb

## Definitions and limits
- Net revenue: completed sales minus cancellations, excluding postage and fees.
- Cancellations are counted in the month they happen, which may differ from the original sale.
- Rows without a customer ID count in revenue but not in customer analysis.
- "First order" means first order within this data, so early cohorts include older customers.
- December 2011 covers 9 days only.
- The data has no cost, so there is no profit analysis. Many buyers are wholesalers.
