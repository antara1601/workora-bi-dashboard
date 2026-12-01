# Workora Business Intelligence Dashboard

## What's included
- `app.py`: Streamlit dashboard with KPI cards, date filters, dimension filters, charts, regional map, and data notes.
- `data/`: the four CSV datasets and the original dataset README supplied in the ZIP.
- `requirements.txt`: Python dependencies.

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Run: `pip install -r requirements.txt`
4. Run: `streamlit run app.py`
5. Open the local URL shown in the terminal (usually http://localhost:8501).

## Publish a public dashboard with Streamlit Community Cloud
1. Sign in to GitHub and create a new public repository.
2. Upload `app.py`, `requirements.txt`, and the entire `data` folder.
3. Open Streamlit Community Cloud and connect your GitHub account.
4. Choose the repository, branch, and `app.py` as the main file.
5. Deploy. After deployment, copy the public app URL and submit it to the Workora portal.

## KPI definitions
- Total Revenue: sum of `OrderValueINR` for converted checkout visitors in the selected date range.
- Active Customers: count of non-churned unique customer records. This is a proxy, not a live active-user count.
- Churn Rate: churned unique customers / all unique customer records.
- Average Ticket Size: mean `OrderValueINR` among converted checkout visitors.

## Data notes
The supplied README says all records are synthetic and intended for learning only. The four tables do not have a reliable shared key, so the dashboard analyzes them separately rather than joining unrelated records. The date filter applies to website traffic and checkout records; customer churn and regional market tables do not have matching event dates. The regional dataset has demand indicators, not actual sales revenue or user counts.
