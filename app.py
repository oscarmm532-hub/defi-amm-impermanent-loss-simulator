import os
import sys
import matplotlib.pyplot as plt
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
from amm_simulator import simulate_amm_lp_position

st.set_page_config(
    page_title="DeFi AMM & Impermanent Loss Simulator", page_icon="🦄", layout="wide"
)

st.title("🦄 DeFi Automated Market Maker (AMM) & Impermanent Loss Simulator")
st.markdown(
    "Quantitative decentralized finance engine built with **Python**, **NumPy**,"
    " **Matplotlib**, and **Streamlit** to model **Uniswap v2 ($x\\cdot y=k$)**"
    " and **Uniswap v3 Concentrated Liquidity** positions under Geometric"
    " Brownian Motion."
)

with st.sidebar:
  st.header("Liquidity Pool & Market Parameters")
  init_cap = st.number_input(
      "LP Position Capital ($)", min_value=1000.0, value=10000.0, step=1000.0
  )
  init_price = st.number_input(
      "Initial Asset Price — e.g. ETH/USDC ($)", min_value=100.0, value=3200.0, step=100.0
  )
  range_pct = st.slider("Uniswap v3 Range Width (±%)", 5.0, 80.0, 25.0, 5.0)
  fee_bps = st.selectbox("Pool Fee Tier (bps)", [5, 30, 100], index=1)
  base_apr = st.slider("Baseline Pool Fee APR (%)", 5, 80, 24, 2) / 100.0
  ann_vol = st.slider("Annualized Asset Volatility (%)", 20, 140, 65, 5) / 100.0
  days_h = st.slider("Holding Horizon (Days)", 15, 365, 90, 15)
  seed_val = st.number_input("Random Seed (GBM Path)", min_value=1, max_value=999, value=42)

res = simulate_amm_lp_position(
    initial_price=init_price,
    initial_capital=init_cap,
    range_width_pct=range_pct,
    fee_tier_bps=fee_bps,
    pool_apr_base=base_apr,
    annual_volatility=ann_vol,
    horizon_days=days_h,
    seed=int(seed_val),
)

m1, m2, m3, m4 = st.columns(4)
m1.metric(
    "Uniswap v3 Net LP Value",
    f"${res['final_v3_net']:,.2f}",
    f"{res['v3_vs_hodl_usd']:+,.2f} vs. HODL",
)
m2.metric(
    "Earned Swap Fees (v3)",
    f"+${res['total_v3_fees']:,.2f}",
    f"In-Range Time: {res['time_in_range_pct']:.1f}%",
)
m3.metric(
    "Terminal Impermanent Loss",
    f"${res['final_v3_il_usd']:,.2f}",
    f"End Price: ${res['final_price']:,.0f}",
)
m4.metric(
    "Capital Efficiency Multiplier",
    f"{res['capital_efficiency']:.2f}x",
    f"Range: [${res['p_lower']:,.0f}, ${res['p_upper']:,.0f}]",
)

st.divider()

col_left, col_right = st.columns([1.25, 1])

with col_left:
  st.subheader("1. Simulated LP Portfolio Value vs. HODL Strategy")
  sim_df = res["sim_df"]
  fig1, ax1 = plt.subplots(figsize=(6.8, 4.3), dpi=150)

  ax1.plot(
      sim_df["day"],
      sim_df["v3_net_value"],
      color="#ec4899",
      linewidth=2.3,
      label="Uniswap v3 Concentrated LP (Net of Fees)",
  )
  ax1.plot(
      sim_df["day"],
      sim_df["v2_net_value"],
      color="#3b82f6",
      linewidth=1.9,
      label="Uniswap v2 Full-Range LP (Net of Fees)",
  )
  ax1.plot(
      sim_df["day"],
      sim_df["hodl_value"],
      color="#64748b",
      linestyle="--",
      linewidth=1.8,
      label="50/50 HODL Benchmark",
  )

  ax1.set_xlabel("Days Since Liquidity Provision")
  ax1.set_ylabel("Portfolio Value ($)")
  ax1.set_title("Fee Yield vs. Divergence Loss Over Time", fontsize=10.8, fontweight="bold")
  ax1.grid(True, linestyle="--", alpha=0.35)
  ax1.legend(fontsize=8.3)
  plt.tight_layout()
  st.pyplot(fig1)

with col_right:
  st.subheader("2. Analytical Impermanent Loss Curve (v2 vs. v3)")
  il_df = res["il_curve_df"]
  fig2, ax2 = plt.subplots(figsize=(6.0, 4.3), dpi=150)

  ax2.plot(
      il_df["price_ratio"],
      il_df["v2_il_pct"],
      color="#2563eb",
      linewidth=2.1,
      label="Uniswap v2 Standard IL (%)",
  )
  ax2.plot(
      il_df["price_ratio"],
      il_df["v3_il_pct"],
      color="#dc2626",
      linewidth=2.2,
      label=f"Uniswap v3 Concentrated IL (±{range_pct:.0f}%)",
  )
  ax2.axvline(1.0, color="#94a3b8", linestyle=":", linewidth=1.4)

  ax2.set_xlabel("Price Ratio (P_final / P_initial)")
  ax2.set_ylabel("Impermanent Loss (%)")
  ax2.set_title("Convexity Risk of Concentrated Liquidity", fontsize=10.8, fontweight="bold")
  ax2.grid(True, linestyle="--", alpha=0.35)
  ax2.legend(fontsize=8.3)
  plt.tight_layout()
  st.pyplot(fig2)
