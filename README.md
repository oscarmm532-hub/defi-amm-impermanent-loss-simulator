# DeFi Automated Market Maker (AMM) & Impermanent Loss Simulator

A quantitative decentralized finance (**DeFi**) analytics engine built with **Python**, **NumPy**, **Matplotlib**, and **Streamlit** that models **Uniswap v2 ($x \cdot y = k$)** and **Uniswap v3 Concentrated Liquidity** positions under Geometric Brownian Motion (**GBM**) to quantify **Impermanent Loss** versus accumulated **LP Swap Fees**.

🚀 **Live Demo:** [Try the DeFi AMM Simulator Here](https://oscar-defi-amm.streamlit.app/)

## DeFi Liquidity & Stochastic Architecture
```mermaid
flowchart LR
    A[Pool & Market Parameters<br/>Initial Price • Range [Pa, Pb] • Fee Tier] --> B[GBM Price Path Generator<br/>Stochastic Volatility & Drift]
    B --> C[AMM Reserve & Value Engine<br/>Uniswap v2 vs. v3 Concentrated Liquidity]
    C --> D[Fee Yield & Divergence Loss<br/>In-Range Fee Boost vs. Impermanent Loss]
    D --> E[Streamlit DeFi Dashboard<br/>Net LP vs. HODL & Convexity Curves]
```

## Project Structure
* `src/amm_simulator.py` — Implements analytical Uniswap v2 divergence loss, piecewise Uniswap v3 concentrated liquidity reserve equations across price boundaries $[P_a, P_b]$, capital efficiency multipliers, and Geometric Brownian Motion path simulation.
* `app.py` — Interactive Streamlit simulator comparing net LP performance against a 50/50 HODL benchmark while plotting analytical convexity curves across price ratios.
* `requirements.txt` — Project dependencies.

## Key Technical Highlights
* **Concentrated Liquidity Capital Efficiency:** Quantifies how narrowing liquidity bounds $[P_a, P_b]$ amplifies swap fee yield when in-range while increasing downward convexity risk when prices breach range boundaries.
* **Stochastic Fee-vs-IL Break-Even Analysis:** Tracks cumulative daily swap fees against real-time divergence loss to evaluate net LP profitability across varying volatility regimes and fee tiers (`5 bps`, `30 bps`, `100 bps`).
* **Uniswap v2 vs. v3 Benchmarking:** Evaluates full-range constant-product pools side-by-side with concentrated ranges against a passive 50/50 HODL portfolio.
<img width="937" height="406" alt="image" src="https://github.com/user-attachments/assets/72058eb1-f02b-47e6-a257-3a0a43587600" />

