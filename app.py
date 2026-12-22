import streamlit as st

st.set_page_config(
    page_title="Harvest IQ Analytics",
    page_icon="🍎",
    layout="wide"
)

st.title("🍎 Harvest IQ Analytics")
st.subheader("Kotgarh Apple Sales Realisation Analytics")

st.info(
    "First-slice dashboard: Data reconciliation "
    "and public market price review."
)

st.markdown("### Dashboard Status")
st.write("Dashboard skeleton created successfully.")

st.divider()

st.header("Project Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Records Expected", "1,555")

with col2:
    st.metric("Data Files", "12")

with col3:
    st.metric("Market Price Month", "August 2026")

st.divider()

st.header("1. Data Reconciliation")

st.info(
    "This section will show file-wise reconciliation "
    "of incoming, loaded, corrected and set-aside records."
)

st.write("Reconciliation data is awaiting the team's approved output.")

st.divider()

st.header("2. Data Validation Summary")

st.info(
    "This section will display validated records, "
    "set-aside records and validation issues by reason."
)

st.write("Validation data is awaiting privacy review and team approval.")

st.divider()

st.header("3. Public Market Prices")

st.info(
    "This section will display August 2026 apple market prices "
    "for the selected markets."
)

st.write("Market price data is awaiting the team's output.")

st.subheader("Validation Status")

st.info(
    "Actual validation counts will be displayed "
    "after receiving the approved team output."
)
st.subheader("August 2026 – Market-wise Price Comparison")

st.info(
    "Market-wise Minimum, Modal and Maximum prices "
    "will be displayed after receiving verified CEDA data."
)