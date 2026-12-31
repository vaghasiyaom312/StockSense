# StockSense

An inventory dashboard that answers three daily questions: what should be sold first, what is likely to be wasted, and what needs ordering today.

**All products and numbers are invented sample data.** Nothing here comes from an employer.

**Live dashboard:** https://om-stocksense.vercel.app

![StockSense dashboard](reports/dashboard.png)

## What it does

- **Expiry risk:** groups stock by days left and estimates how many units will not sell in time at the current sales rate.
- **Stock rotation:** replays 90 days twice with the same deliveries and demand, once selling the oldest batch first (FIFO) and once the newest first, and compares the waste.
- **Reorder list:** suggests order quantities in full cases. Stock that will probably expire is not counted, and no order exceeds what sells within the shelf life.
- **Stock check:** delivered units must equal sold + wasted + on hand for every product. The build stops if they do not.

## Result on the sample data

| Rule | Value thrown away in 90 days |
| --- | --- |
| Oldest batch first (FIFO) | €261 |
| Newest batch first | €1,967 |

These figures describe the sample data only.

## Run it

Needs Python 3.10 or newer. There is nothing to install.

```bash
python3 -m stocksense     # analyse the data and update the dashboard
python3 -m unittest       # run the tests
```

Then open `dashboard/index.html` in a browser.

To use other data, replace the three CSV files in `data/` and keep the column names. The demand file needs one row per product and day.

## How it is built

| Folder | Content |
| --- | --- |
| `data/` | Products, daily demand and deliveries as CSV |
| `sql/` | Table definitions and the analysis queries (SQLite) |
| `stocksense/` | Loading, stock rules, sample data generator |
| `dashboard/` | Static dashboard in HTML, CSS and JavaScript |
| `reports/` | Reorder list as CSV, dashboard image |
| `tests/` | Tests for the stock rules and the stock check |

## Assumptions

- Average sales use the last 28 days, without a trend or holiday effect.
- An item can still be sold on its expiry date and is thrown away the day after.
- No open orders are considered, because the data has none.
- Orders are reviewed every 7 days. Delivery time and safety stock can be changed in the dashboard.

## Author

Om Vaghasiya, International Business Management student at Hochschule Furtwangen. [Portfolio](https://omvaghasiya.vercel.app) · [LinkedIn](https://www.linkedin.com/in/om-vaghasiya-49aa06354/)

The dashboard uses the Archivo typeface (SIL Open Font License 1.1).
