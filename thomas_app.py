
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime

st.set_page_config(page_title="Thomas Builder Fixed", layout="wide")

@st.cache_data
def load_portfolio(path="sample_portfolio.csv"):
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    df["symbol"] = df["symbol"].astype(str).str.upper()
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0)
    df["cost_basis"] = pd.to_numeric(df["cost_basis"], errors="coerce").fillna(0)
    df["purchase_date"] = df["purchase_date"].astype(str)
    return df

@st.cache_data
def load_assets():
    df = pd.read_csv("asset_library.csv")
    return df

df = load_portfolio()
assets = load_assets()

st.sidebar.title("Thomas Demo")
page = st.sidebar.radio("Navigate", ["Dashboard", "Portfolio", "Builder", "Actions", "Reports"])

def get_price(symbol):
    np.random.seed(abs(hash(symbol)) % 99999)
    return round(np.random.uniform(0.85, 1.25) * 50, 2)

if page == "Dashboard":
    st.title("Thomas Dashboard")
    st.metric("Portfolio Value", f"${sum(get_price(row.symbol) * row.quantity for _, row in df.iterrows()):,.2f}")
    st.metric("Total Holdings", len(df))
    st.metric("Simulated Bank", f"${sum((get_price(r.symbol)-r.cost_basis)*r.quantity*0.2 if get_price(r.symbol)>r.cost_basis else 0 for _, r in df.iterrows()):,.2f}")

elif page == "Portfolio":
    st.title("Your Portfolio")
    st.dataframe(df)
    st.subheader("TomScore Preview")
    scores = [{"symbol": r.symbol, "TomScore": round(2.5 + ((hash(r.symbol) % 5) - 2), 2)} for _, r in df.iterrows()]
    st.dataframe(scores)

elif page == "Builder":
    st.title("Portfolio Builder (Now Live!)")
    cash = st.number_input("Cash available ($)", 10000, 1000000, 200000, step=5000)
    risk = st.slider("Risk Level", 1, 5, 3)
    goal = st.number_input("Monthly income goal ($)", 0, 100000, 2000, step=100)

    if st.button("Generate Portfolio"):
        core_pct = 0.5
        enhanced_pct = 0.3 if risk >= 3 else 0.15
        stability_pct = 1 - core_pct - enhanced_pct

        core_assets = assets[assets.category == "Core"].sample(frac=1, random_state=42).head(3)
        enhanced_assets = assets[assets.category == "Enhanced"].sample(frac=1, random_state=42).head(2)
        stability_assets = assets[assets.category == "Stability"].sample(frac=1, random_state=42).head(2)

        all_assets = pd.concat([core_assets, enhanced_assets, stability_assets]).reset_index(drop=True)
        weights = []
        for idx, row in all_assets.iterrows():
            if row["category"] == "Core":
                weights.append(core_pct / len(core_assets))
            elif row["category"] == "Enhanced":
                weights.append(enhanced_pct / len(enhanced_assets))
            else:
                weights.append(stability_pct / len(stability_assets))
        weights_np = np.array(weights)

        all_assets["weight_pct"] = [round(w*100,2) for w in weights_np]
        all_assets["estimated_yield"] = all_assets["yield_pct"]
        all_assets["estimated_monthly_income"] = (all_assets["yield_pct"]/100 * weights_np * cash) / 12
        all_assets["quantity"] = (cash * weights_np) / 50

        st.subheader("Recommended Allocation")
        st.dataframe(all_assets[["symbol","category","weight_pct","estimated_yield","estimated_monthly_income"]])

        total_monthly_income = all_assets["estimated_monthly_income"].sum()
        st.metric("Estimated Monthly Income", f"${total_monthly_income:,.2f}")

        if st.button("Apply to My Portfolio"):
            portfolio_new = all_assets[["symbol","quantity"]].copy()
            portfolio_new["cost_basis"] = 50
            portfolio_new["purchase_date"] = datetime.today().strftime('%Y-%m-%d')
            portfolio_new.to_csv("sample_portfolio.csv", index=False)
            st.success("Portfolio updated! Please rerun the app to activate.")

elif page == "Actions":
    st.title("Skim/Scoop Simulator")
    symbol = st.selectbox("Select a symbol", df.symbol.unique())
    target = st.number_input("Target skim/scoop amount ($)", 500, 10000, 2000, step=100)
    price = get_price(symbol)
    row = df[df.symbol == symbol].iloc[0]
    if price > row.cost_basis:
        skim_gain = (price - row.cost_basis) * row.quantity * 0.2
        st.success(f"Skimmed ~${skim_gain:,.2f} from {symbol} at ${price:.2f}")
    else:
        st.warning(f"Price (${price:.2f}) is below cost basis. No skim.")

elif page == "Reports":
    st.title("Skim Accumulation Report")
    skimmed = [(get_price(r.symbol)-r.cost_basis)*r.quantity*0.2 if get_price(r.symbol)>r.cost_basis else 0 for _, r in df.iterrows()]
    st.line_chart(pd.Series(np.cumsum(skimmed)))
