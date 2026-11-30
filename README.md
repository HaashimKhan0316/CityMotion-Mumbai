# CityMotion — Urban Mobility and Traffic Pattern Analytics
Mumbai, Thane and Navi Mumbai | Internship prototype

Dashboard: https://citymotion-mumbai.streamlit.app/

## Run
Install dependencies with `python -m pip install -r requirements.txt`, then `python -m streamlit run app.py`. Run `python finalize.py` to export the integrated SQLite dataset and monthly Markdown report.

## Modules
Bus stop explorer, traffic congestion and reliability, public transport effectiveness, mobility command dashboard, integrated dataset and monthly report.

## Data and limitations
Bus stops are text-matched candidates; vehicle counts are unverified baseline values. Traffic and transit demonstration records are simulated, not measured. Uploaded records are not independently verified. Heatmaps are historical or simulated, not live. Actual sensor/GPS feeds, verified schedules, route boundaries and field validation remain outstanding. Planning recommendations are preliminary. No real-world operational conclusions are claimed.

## Deliverables
SQLite dataset with zone, route-label and hourly time dimensions, raw source tables and analyzed traffic; Streamlit dashboard; monthly planning report. Transit data are retained as raw records in the integrated database. Monthly transit KPI aggregation is not implemented in the report.
