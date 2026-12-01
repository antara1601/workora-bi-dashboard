import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Workora | Business Intelligence Dashboard", page_icon="📊", layout="wide")

DATA = Path(__file__).parent / "data"

@st.cache_data
def load_data():
    traffic = pd.read_csv(DATA / "web_traffic.csv")
    churn = pd.read_csv(DATA / "customer_churn.csv")
    market = pd.read_csv(DATA / "regional_market.csv")
    ab = pd.read_csv(DATA / "checkout_ab_test.csv")

    traffic["Date"] = pd.to_datetime(traffic["Date"], errors="coerce")
    ab["Timestamp"] = pd.to_datetime(ab["Timestamp"], errors="coerce")
    for col in ["StartedRegistration", "Registered", "Bounced"]:
        traffic[col] = traffic[col].astype(str).str.strip().str.lower().map({"yes": True, "no": False})
    for col in ["Churn", "AutoPay"]:
        churn[col] = churn[col].astype(str).str.strip()
    for col in ["CheckoutStarted", "Converted"]:
        ab[col] = ab[col].astype(str).str.strip().str.lower().map({"yes": True, "no": False})
    churn["TotalChargesINR"] = pd.to_numeric(churn["TotalChargesINR"], errors="coerce")

    # Documented cleaning: remove duplicate customer records; standardize region text;
    # convert unknown total charges to missing for safe numeric handling.
    churn = churn.drop_duplicates(subset=["CustomerID"]).copy()
    churn["Region"] = churn["Region"].fillna("Unknown").astype(str).str.strip()
    traffic["Region"] = traffic["Region"].astype(str).str.strip()
    market["State"] = market["State"].astype(str).str.strip()
    return traffic, churn, market, ab

traffic, churn, market, ab = load_data()

st.title("📊 Business Intelligence Dashboard")
st.caption("Learning dashboard built from the supplied synthetic Workora practice datasets. These are not actual company results.")

# Global date filter applies to datasets that contain event dates.
date_min = min(traffic["Date"].min(), ab["Timestamp"].min()).date()
date_max = max(traffic["Date"].max(), ab["Timestamp"].max()).date()
with st.sidebar:
    st.header("Dashboard filters")
    date_range = st.date_input("Date range", value=(date_min, date_max), min_value=date_min, max_value=date_max)
    st.caption("Date filter applies to website traffic and checkout experiment views. Churn and regional datasets have no matching event-date field.")
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = date_min, date_max

traffic_f = traffic[(traffic["Date"].dt.date >= start_date) & (traffic["Date"].dt.date <= end_date)].copy()
ab_f = ab[(ab["Timestamp"].dt.date >= start_date) & (ab["Timestamp"].dt.date <= end_date)].copy()

# Four KPI cards with explicit data sources and definitions.
converted_orders = ab_f[ab_f["Converted"] == True]
revenue = int(converted_orders["OrderValueINR"].sum())
avg_ticket = float(converted_orders["OrderValueINR"].mean()) if len(converted_orders) else 0.0
active_customers = int((churn["Churn"].str.lower() == "no").sum())
churn_pct = float((churn["Churn"].str.lower() == "yes").mean() * 100) if len(churn) else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Revenue", f"₹{revenue:,.0f}", help="Sum of OrderValueINR for converted checkout visitors in the selected date range.")
k2.metric("Active Customers", f"{active_customers:,}", help="Non-churned customer records after deduplicating CustomerID. This is an active-customer proxy, not a live user count.")
k3.metric("Churn Rate", f"{churn_pct:.1f}%", help="Churn=Yes divided by unique customer records. Churn data has no date field, so this is not date-filtered.")
k4.metric("Avg Ticket Size", f"₹{avg_ticket:,.0f}", help="Average OrderValueINR among converted checkout visitors in the selected date range.")

st.divider()
tab1, tab2, tab3, tab4 = st.tabs(["Acquisition & Engagement", "Customer Retention", "Regional Market", "Checkout Experiment"])

with tab1:
    st.subheader("Acquisition and website engagement")
    if traffic_f.empty:
        st.info("No website traffic records in the selected date range.")
    else:
        source_options = sorted(traffic_f["Source"].dropna().unique().tolist())
        selected_sources = st.multiselect("Traffic source", source_options, default=source_options, key="traffic_sources")
        tf = traffic_f[traffic_f["Source"].isin(selected_sources)]
        a, b, c = st.columns(3)
        a.metric("Sessions", f"{len(tf):,}")
        b.metric("Bounce rate", f"{(tf['Bounced'].mean() * 100 if len(tf) else 0):.1f}%")
        c.metric("Avg session duration", f"{(tf['SessionDurationSec'].mean()/60 if len(tf) else 0):.2f} min")
        left, right = st.columns(2)
        by_source = tf.groupby("Source", as_index=False).agg(
            Sessions=("SessionID", "count"),
            Registrations=("Registered", "sum"),
            AvgDurationSec=("SessionDurationSec", "mean"),
            AvgPageViews=("PageViews", "mean"),
            BounceRate=("Bounced", "mean")
        )
        by_source["ConversionRate"] = by_source["Registrations"] / by_source["Sessions"] * 100
        left.plotly_chart(px.bar(by_source, x="Source", y="Sessions", title="Sessions by traffic source"), use_container_width=True)
        right.plotly_chart(px.bar(by_source, x="Source", y="ConversionRate", title="Registration conversion by source", labels={"ConversionRate":"Conversion (%)"}), use_container_width=True)
        trend = tf.groupby(tf["Date"].dt.to_period("W").astype(str), as_index=False).agg(Sessions=("SessionID","count"))
        st.plotly_chart(px.line(trend, x="Date", y="Sessions", markers=True, title="Weekly session trend"), use_container_width=True)
        st.dataframe(by_source.round(2), use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Customer retention and churn")
    regions = sorted(churn["Region"].dropna().unique().tolist())
    selected_regions = st.multiselect("Customer region", regions, default=regions, key="churn_regions")
    contracts = sorted(churn["ContractType"].dropna().unique().tolist())
    selected_contracts = st.multiselect("Contract type", contracts, default=contracts, key="contracts")
    cf = churn[churn["Region"].isin(selected_regions) & churn["ContractType"].isin(selected_contracts)].copy()
    if len(cf):
        churn_rate = (cf["Churn"].str.lower() == "yes").mean() * 100
        x1, x2, x3 = st.columns(3)
        x1.metric("Customers in selection", f"{len(cf):,}")
        x2.metric("Churn rate in selection", f"{churn_rate:.1f}%")
        x3.metric("Avg monthly charge", f"₹{cf['MonthlyChargesINR'].mean():,.0f}")
        left, right = st.columns(2)
        ct = cf.groupby("ContractType", as_index=False).agg(Customers=("CustomerID","count"))
        ct["Churned"] = cf.assign(Churned=cf["Churn"].str.lower().eq("yes")).groupby("ContractType")["Churned"].sum().values
        ct["ChurnRate"] = ct["Churned"] / ct["Customers"] * 100
        left.plotly_chart(px.bar(ct, x="ContractType", y="ChurnRate", title="Churn rate by contract", labels={"ChurnRate":"Churn (%)"}), use_container_width=True)
        pay = cf.assign(Churned=cf["Churn"].str.lower().eq("yes")).groupby("PaymentMethod", as_index=False).agg(Customers=("CustomerID","count"), Churned=("Churned","sum"))
        pay["ChurnRate"] = pay["Churned"] / pay["Customers"] * 100
        right.plotly_chart(px.bar(pay, x="PaymentMethod", y="ChurnRate", title="Churn rate by payment method", labels={"ChurnRate":"Churn (%)"}), use_container_width=True)
        st.plotly_chart(px.histogram(cf, x="TenureMonths", color="Churn", nbins=20, barmode="overlay", title="Customer tenure distribution by churn status"), use_container_width=True)
    else:
        st.info("No customers match the selected filters.")

with tab3:
    st.subheader("Regional demand and expansion opportunities")
    states = sorted(market["State"].dropna().unique().tolist())
    selected_states = st.multiselect("Market state", states, default=states, key="market_states")
    segments = sorted(market["PopulationSegment"].dropna().unique().tolist())
    selected_segments = st.multiselect("Population segment", segments, default=segments, key="market_segments")
    mf = market[market["State"].isin(selected_states) & market["PopulationSegment"].isin(selected_segments)].copy()
    if len(mf):
        geo = mf.groupby(["State","City"], as_index=False).agg(
            Demand=("MonthlySearchDemand","sum"),
            AvgCompetitors=("ExistingCompetitors","mean"),
            AvgConversion=("LeadConversionRate","mean"),
            AvgCAC=("EstimatedAcquisitionCostINR","mean"),
            Latitude=("Latitude","mean"), Longitude=("Longitude","mean")
        )
        geo["LeadConversionPct"] = geo["AvgConversion"] * 100
        left, right = st.columns(2)
        left.plotly_chart(px.scatter_mapbox(geo, lat="Latitude", lon="Longitude", size="Demand", color="AvgCompetitors",
            hover_name="City", hover_data={"State":True,"Demand":True,"AvgConversion":":.1%","AvgCAC":":.0f"},
            mapbox_style="carto-positron", zoom=3.2, title="Regional demand map"), use_container_width=True)
        right.plotly_chart(px.bar(geo.groupby("State",as_index=False)["Demand"].sum().sort_values("Demand",ascending=False),
            x="State", y="Demand", title="Search demand by state"), use_container_width=True)
        st.dataframe(geo.sort_values("Demand",ascending=False).round(2), use_container_width=True, hide_index=True)
        st.caption("MonthlySearchDemand is a demand proxy. The regional file does not contain actual revenue or customer counts.")
    else:
        st.info("No regional records match the selected filters.")

with tab4:
    st.subheader("Checkout A/B experiment")
    if ab_f.empty:
        st.info("No checkout records in the selected date range.")
    else:
        variants = sorted(ab_f["Variant"].dropna().unique().tolist())
        chosen_variants = st.multiselect("Experiment variant", variants, default=variants, key="variants")
        devices = sorted(ab_f["Device"].dropna().unique().tolist())
        chosen_devices = st.multiselect("Device", devices, default=devices, key="ab_devices")
        af = ab_f[ab_f["Variant"].isin(chosen_variants) & ab_f["Device"].isin(chosen_devices)]
        summary = af.groupby("Variant", as_index=False).agg(
            Visitors=("VisitorID","count"),
            CheckoutStarts=("CheckoutStarted","sum"),
            Conversions=("Converted","sum"),
            Revenue=("OrderValueINR","sum")
        )
        summary["ConversionRate"] = summary["Conversions"] / summary["Visitors"] * 100
        l, r = st.columns(2)
        l.plotly_chart(px.bar(summary, x="Variant", y="ConversionRate", title="Conversion rate by variant", labels={"ConversionRate":"Conversion (%)"}), use_container_width=True)
        r.plotly_chart(px.bar(summary, x="Variant", y="Revenue", title="Revenue by variant"), use_container_width=True)
        st.dataframe(summary.round(2), use_container_width=True, hide_index=True)

with st.expander("Data definitions, cleaning and limitations"):
    st.markdown("""
    - **Total Revenue:** sum of `OrderValueINR` for converted checkout visitors in the selected date range.
    - **Active Customers:** count of non-churned unique customer records. The bundle does not contain a live active-user event table.
    - **Churn Rate:** `Churn=Yes` divided by unique customer records. Churn data has no event date, so it is not date-filtered.
    - **Average Ticket Size:** average `OrderValueINR` for converted checkout visitors.
    - Customer records are deduplicated by `CustomerID`; missing customer region is labeled `Unknown`; non-numeric `TotalChargesINR` values are converted to missing.
    - Dataset tables are analyzed independently because they do not share a reliable common customer/session key. No unsupported joins are performed.
    - All supplied records are synthetic and intended for learning. Do not present them as actual Workora business performance.
    """)

st.caption("Built with Streamlit + Plotly | Synthetic learning data")
