import numpy as np
import pandas as pd


def uniswap_v2_il(price_ratio: np.ndarray | float) -> np.ndarray | float:
  """Calcula el Impermanent Loss (Divergence Loss) analítico para Uniswap v2 (x * y = k)."""
  r = np.maximum(price_ratio, 1e-6)
  return (2.0 * np.sqrt(r) / (1.0 + r)) - 1.0


def uniswap_v3_concentrated_value(
    p_current: np.ndarray | float,
    p_initial: float,
    p_lower: float,
    p_upper: float,
    initial_capital: float = 10000.0,
):
  """Calcula valor de posición LP concentrada [Pa, Pb] vs. HODL y multiplicador de eficiencia."""
  p = np.asarray(p_current, dtype=float)
  sqrt_p0 = np.sqrt(p_initial)
  sqrt_pa = np.sqrt(p_lower)
  sqrt_pb = np.sqrt(p_upper)

  # Multiplicador de eficiencia de capital respecto a rango infinito (0, inf)
  efficiency = 1.0 / max(1.0 - np.sqrt(p_lower / p_upper), 1e-4)

  # Composición inicial (x0 = token volátil, y0 = stablecoin) para capital dado
  denom = (sqrt_p0 - sqrt_pa) + p_initial * (1.0 / sqrt_p0 - 1.0 / sqrt_pb)
  L = initial_capital / max(denom, 1e-8)

  x0 = L * (1.0 / sqrt_p0 - 1.0 / sqrt_pb)
  y0 = L * (sqrt_p0 - sqrt_pa)

  # Valor HODL de mantener los activos iniciales sin proveer liquidez
  hodl_val = x0 * p + y0

  # Valor de la posición LP concentrada según el régimen de precio
  sqrt_p = np.sqrt(np.clip(p, p_lower, p_upper))
  x_t = np.where(
      p <= p_lower,
      L * (1.0 / sqrt_pa - 1.0 / sqrt_pb),
      np.where(p >= p_upper, 0.0, L * (1.0 / sqrt_p - 1.0 / sqrt_pb)),
  )
  y_t = np.where(
      p <= p_lower,
      0.0,
      np.where(p >= p_upper, L * (sqrt_pb - sqrt_pa), L * (sqrt_p - sqrt_pa)),
  )

  lp_val = x_t * p + y_t
  il_pct = (lp_val - hodl_val) / np.maximum(hodl_val, 1e-8)
  in_range = (p >= p_lower) & (p <= p_upper)

  return lp_val, hodl_val, il_pct, in_range, efficiency


def simulate_amm_lp_position(
    initial_price: float = 3200.0,
    initial_capital: float = 10000.0,
    range_width_pct: float = 25.0,
    fee_tier_bps: int = 30,
    pool_apr_base: float = 0.24,
    annual_volatility: float = 0.65,
    annual_drift: float = 0.05,
    horizon_days: int = 90,
    seed: int = 42,
):
  """Simula una posición LP en Uniswap v2 y v3 bajo Movimiento Browniano Geométrico (GBM)."""
  rng = np.random.default_rng(seed)

  p_lower = initial_price * (1.0 - range_width_pct / 100.0)
  p_upper = initial_price * (1.0 + range_width_pct / 100.0)

  # Trayectoria diaria de precios (GBM)
  n_steps = horizon_days
  dt = 1.0 / 365.0
  shocks = rng.standard_normal(size=n_steps)
  log_returns = (annual_drift - 0.5 * annual_volatility**2) * dt + annual_volatility * np.sqrt(dt) * shocks
  price_path = np.concatenate([[initial_price], initial_price * np.exp(np.cumsum(log_returns))])
  days = np.arange(0, n_steps + 1)

  # Evaluación Uniswap v3 (Liquidez Concentrada)
  lp_v3_no_fees, hodl_val, il_v3_pct, in_range, cap_eff = uniswap_v3_concentrated_value(
      price_path, initial_price, p_lower, p_upper, initial_capital
  )

  # Evaluación Uniswap v2 (Rango completo 0 -> inf)
  ratios = price_path / initial_price
  il_v2_pct = uniswap_v2_il(ratios)
  lp_v2_no_fees = hodl_val * (1.0 + il_v2_pct)

  # Acumulación diaria de comisiones (solo mientras el precio permanece dentro del rango [Pa, Pb] en v3)
  fee_multiplier = fee_tier_bps / 30.0
  daily_v2_fee_rate = (pool_apr_base * fee_multiplier) / 365.0
  # Liquidez concentrada captura comisiones amplificadas por eficiencia cuando está in-range
  effective_v3_boost = min(cap_eff, 6.5)
  daily_v3_fees = np.where(
      in_range, initial_capital * daily_v2_fee_rate * effective_v3_boost, 0.0
  )
  daily_v3_fees[0] = 0.0
  cum_v3_fees = np.cumsum(daily_v3_fees)

  daily_v2_fees = np.full_like(price_path, initial_capital * daily_v2_fee_rate)
  daily_v2_fees[0] = 0.0
  cum_v2_fees = np.cumsum(daily_v2_fees)

  net_v3_val = lp_v3_no_fees + cum_v3_fees
  net_v2_val = lp_v2_no_fees + cum_v2_fees

  sim_df = pd.DataFrame({
      "day": days,
      "price": price_path,
      "hodl_value": hodl_val,
      "v3_net_value": net_v3_val,
      "v2_net_value": net_v2_val,
      "v3_cum_fees": cum_v3_fees,
      "v3_il_usd": lp_v3_no_fees - hodl_val,
      "in_range": in_range,
  })

  # Curva analítica de Impermanent Loss vs. multiplicador de precio (0.25x a 3.0x)
  grid_ratios = np.linspace(0.25, 3.0, 140)
  grid_prices = initial_price * grid_ratios
  _, _, grid_v3_il, _, _ = uniswap_v3_concentrated_value(
      grid_prices, initial_price, p_lower, p_upper, initial_capital
  )
  il_curve_df = pd.DataFrame({
      "price_ratio": grid_ratios,
      "v2_il_pct": uniswap_v2_il(grid_ratios) * 100.0,
      "v3_il_pct": grid_v3_il * 100.0,
  })

  final_row = sim_df.iloc[-1]
  time_in_range_pct = float(np.mean(in_range[1:]) * 100.0)

  return {
      "sim_df": sim_df,
      "il_curve_df": il_curve_df,
      "p_lower": p_lower,
      "p_upper": p_upper,
      "capital_efficiency": cap_eff,
      "time_in_range_pct": time_in_range_pct,
      "final_price": float(final_row["price"]),
      "final_hodl": float(final_row["hodl_value"]),
      "final_v3_net": float(final_row["v3_net_value"]),
      "final_v2_net": float(final_row["v2_net_value"]),
      "total_v3_fees": float(final_row["v3_cum_fees"]),
      "final_v3_il_usd": float(final_row["v3_il_usd"]),
      "v3_vs_hodl_usd": float(final_row["v3_net_value"] - final_row["hodl_value"]),
  }
