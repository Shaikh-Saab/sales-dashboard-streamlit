# Sales Dashboard for an Online Store (Streamlit + AI summary)

**▶ Live demo:** [shaikhsaab-sales-dashboard.streamlit.app](https://shaikhsaab-sales-dashboard.streamlit.app). Runs in your browser with demo data, no install needed.

An interactive dashboard that turns an orders CSV into **live KPIs, charts and an AI-written summary**: revenue, orders, average order value, return rate and COD share, each compared with the previous period, with filters for date, city, sales channel and category.

![Sales dashboard with KPI cards, weekly revenue, category, city, channel and return-rate charts](docs/dashboard.png)

## Features

- **KPI cards with trend:** each KPI is compared with the previous period of the same length (for example, last 90 days vs the 90 days before).
- **Filters:** date range, city, sales channel (Website, Instagram, Daraz, WhatsApp) and category.
- **Charts:** weekly net revenue (full weeks only), revenue by category, top cities, orders by channel, and return rate by payment method (shows that COD orders get returned most).
- **Top products** table with revenue bars.
- **AI summary (optional):** a local LLM (Ollama, Gemma 3) writes 3 insights and 2 actions. All numbers are calculated in pandas and handed to the AI as finished text, so it explains numbers but never computes them. That stopped the maths mistakes the model made when it was given raw figures.
- **Bring your own data:** upload any CSV with the required columns, then download the filtered orders.

## Run it

```bash
pip install -r requirements.txt
python make_data.py        # creates data/orders.csv (6,405 fictional orders, 12 months)
streamlit run app.py       # opens http://localhost:8501
```

For the AI summary, install [Ollama](https://ollama.com) and run `ollama pull gemma3:4b`. The dashboard works without it.

**CSV columns:** `order_date, city, channel, category, product, qty, revenue, payment, status` (status: Delivered, Returned or Cancelled).

## Adapting it for a client

Connect it directly to Shopify, WooCommerce, Daraz or Google Sheets instead of a CSV; add login and deploy it on Streamlit Community Cloud or a small VPS; schedule a daily PDF or email version of the report.

## Tech

Python · Streamlit · Plotly · pandas · Ollama (Gemma 3 4B)
