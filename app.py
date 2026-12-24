
import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(
    page_title="Harvest IQ Analytics",
    page_icon="🍎",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent

st.title("🍎 HarvestIQ Analytics")
st.subheader("Kotgarh Apple Sales Realisation Analytics")

st.info(
    "First-slice dashboard: Data reconciliation, validation, "
    "August 2026 public market prices and client-market comparison."
)

# 1. PROJECT OVERVIEW
st.header("Project Overview")

col1, col2, col3 = st.columns(3)
col1.metric("Monthly Files", "12")
col2.metric("Records Received", "1,555")
col3.metric("Market Data Month", "August 2026")

st.divider()

# 2. DATA RECONCILIATION
st.header("1. Data Reconciliation")

reconciliation_path = BASE_DIR / "file_reconciliation.csv"
reconciliation_df = pd.read_csv(reconciliation_path)

total_received = int(reconciliation_df["rows_in"].sum())
total_loaded = int(reconciliation_df["loaded"].sum())
total_corrected = int(reconciliation_df["corrected"].sum())
total_set_aside = int(reconciliation_df["set_aside"].sum())

col1, col2, col3, col4 = st.columns(4)
col1.metric("Records Received", f"{total_received:,}")
col2.metric("Loaded", f"{total_loaded:,}")
col3.metric("Corrected", f"{total_corrected:,}")
col4.metric("Set Aside", f"{total_set_aside:,}")

st.subheader("File-wise Reconciliation")
st.dataframe(reconciliation_df, use_container_width=True, hide_index=True)

st.divider()

# 3. DATA VALIDATION SUMMARY
st.header("2. Data Validation Summary")

set_aside_path = BASE_DIR / "set_aside_summary.csv"
set_aside_df = pd.read_csv(set_aside_path)

st.metric(
    "Total Set-Aside Records",
    f"{int(set_aside_df['record_count'].sum()):,}"
)

st.subheader("Set-Aside Records by Reason")
st.bar_chart(set_aside_df.set_index("reason_code")["record_count"])
st.dataframe(set_aside_df, use_container_width=True, hide_index=True)

st.divider()

# 4. PUBLIC MARKET PRICES
st.header("3. Public Market Prices")

processed_dir = BASE_DIR / "data" / "public_market" / "processed"

market_path = processed_dir / "august_2026_required_markets_rs_per_kg.csv"
missing_path = processed_dir / "august_2026_missing_days_report.csv"

market_df = pd.read_csv(market_path)
market_df["Arrival_Date"] = pd.to_datetime(market_df["Arrival_Date"])

st.caption(
    "Source: AGMARKNET | Period: August 2026 | "
    "Prices converted from Rs./quintal to Rs./kg."
)

st.metric("Available Market-Variety Records", len(market_df))

st.subheader("Market-wise Price Summary")

market_summary = (
    market_df.groupby("Market")
    .agg(
        Records=("Variety", "count"),
        Varieties=("Variety", "nunique"),
        Average_Modal_Price_Rs_kg=("Modal_Price_Rs_per_kg", "mean")
    )
    .round(2)
    .reset_index()
)

st.dataframe(market_summary, use_container_width=True, hide_index=True)

st.caption(
    "Descriptive averages across available variety records; "
    "not size-adjusted or like-for-like commercial comparisons."
)

st.subheader("Daily Modal Price Trend")

daily_summary = (
    market_df.groupby(["Arrival_Date", "Market"])
    ["Modal_Price_Rs_per_kg"].mean().reset_index()
)

daily_chart = daily_summary.pivot(
    index="Arrival_Date",
    columns="Market",
    values="Modal_Price_Rs_per_kg"
)

st.line_chart(daily_chart)

st.subheader("Detailed Market Price Records")

selected_market = st.selectbox(
    "Select Market",
    ["All Markets"] + sorted(market_df["Market"].unique())
)

if selected_market == "All Markets":
    display_df = market_df.copy()
else:
    display_df = market_df[market_df["Market"] == selected_market].copy()

st.dataframe(
    display_df.sort_values(["Arrival_Date", "Market", "Variety"]),
    use_container_width=True,
    hide_index=True
)

st.subheader("Missing Market Days")

if missing_path.exists():
    missing_df = pd.read_csv(missing_path)
    st.dataframe(missing_df, use_container_width=True, hide_index=True)
else:
    st.warning("Missing-day report is not available.")

st.divider()

# 5. CLIENT VS PUBLIC MARKET COMPARISON
st.header("4. Client vs Public Market Comparison")

join_path = processed_dir / "august_2026_royal_delicious_client_market_join.csv"

if join_path.exists():
    join_df = pd.read_csv(join_path)

    col1, col2, col3 = st.columns(3)
    col1.metric("Client Transactions", len(join_df))
    col2.metric(
        "Public Prices Matched",
        int(join_df["Public_Price_Available"].sum())
    )
    col3.metric(
        "Transactions in Kg",
        int(join_df["Comparable_Unit"].sum())
    )

    st.subheader("Royal Delicious Client Transactions")

    st.dataframe(
        join_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Public modal price is matched by transaction date, "
        "market and exact variety. Missing public prices remain blank."
    )

    st.subheader("Weekly Royal Delicious Public Market Benchmark")

    royal_df = market_df[
        (market_df["Variety"] == "Royal Delicious")
        & (market_df["Market"].isin(["APMC Azadpur", "SMY Parala"]))
    ].copy()

    royal_df["Week"] = (
        royal_df["Arrival_Date"]
        .dt.to_period("W")
        .astype(str)
    )

    weekly_summary = (
        royal_df.groupby(["Week", "Market"])
        ["Modal_Price_Rs_per_kg"]
        .agg(Available_Days="count", Average_Price_Rs_per_kg="mean")
        .round(2)
        .reset_index()
    )

    st.dataframe(
        weekly_summary,
        use_container_width=True,
        hide_index=True
    )

    weekly_chart = weekly_summary.pivot(
        index="Week",
        columns="Market",
        values="Average_Price_Rs_per_kg"
    )

    st.line_chart(weekly_chart)

    st.warning(
        "BRD acceptance gap: No exact Royal Delicious size-M "
        "client transaction was found in August for Azadpur or Parala. "
        "The available client records have other grades. Public market "
        "data does not provide grade/size information."
    )

    st.info(
        "Client rates recorded in Boxes or Crates are not directly "
        "comparable with public prices in Rs./kg. Box/crate weight "
        "conversion and relevant cost deductions are not available "
        "in this dataset."
    )

else:
    st.warning("Client-market join dataset is not available.")

st.divider()

st.caption(
    "Data sources: Client validation output and AGMARKNET public "
    "market data. August 2026. Missing market days are not imputed. "
    "This first slice is an analytical prototype, not a final net "
    "realisation calculation."
)
