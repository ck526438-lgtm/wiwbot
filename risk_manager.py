"""
wiwbot - Risk Manager
Volatility targeting + Kelly fractionnaire + Kill-switch journalier.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass
class RiskConfig:
    base_risk_per_trade: float = 0.0075   # 0.75 % du capital max par trade
    kelly_fraction: float = 0.25          # 25 % du critère de Kelly
    max_kelly_cap: float = 0.015          # Plafond absolu 1.5 %
    max_daily_loss_pct: float = 0.025     # Kill-switch à -2.5 % sur la journée
    max_spread_points: int = 45           # Bloque si spread XAUUSD > 45 points
    contract_size: float = 100.0          # 1 lot standard XAUUSD = 100 oz
    max_open_positions: int = 1           # Une seule position à la fois (prudent)


def fractional_kelly_f(win_prob: float, payoff_ratio: float, cfg: RiskConfig) -> float:
    if payoff_ratio <= 0:
        return cfg.base_risk_per_trade
    full_kelly = win_prob - ((1.0 - win_prob) / payoff_ratio)
    if full_kelly <= 0:
        return 0.0
    scaled = full_kelly * cfg.kelly_fraction
    return min(cfg.max_kelly_cap, max(0.001, scaled))


def calculate_position_size(
    equity: float,
    sl_price_distance: float,
    spread_points: int,
    daily_pnl: float,
    cfg: RiskConfig,
    win_prob: float = 0.52,
    payoff_ratio: float = 1.65,
    open_positions: int = 0,
) -> Tuple[float, str]:
    if equity <= 0 or sl_price_distance <= 0:
        return 0.0, "Capital ou distance SL invalide"

    if daily_pnl <= -(equity * cfg.max_daily_loss_pct):
        return 0.0, "Kill-switch actif : perte journalière max atteinte"

    if spread_points > cfg.max_spread_points:
        return 0.0, f"Spread trop élevé ({spread_points} > {cfg.max_spread_points})"

    if open_positions >= cfg.max_open_positions:
        return 0.0, f"Nombre max de positions atteint ({open_positions})"

    kelly_risk = fractional_kelly_f(win_prob, payoff_ratio, cfg)
    if kelly_risk <= 0:
        return 0.0, "Espérance Kelly négative ou nulle"

    effective_risk_pct = min(cfg.base_risk_per_trade, kelly_risk)
    risk_amount_usd = equity * effective_risk_pct
    loss_per_lot = sl_price_distance * cfg.contract_size

    if loss_per_lot <= 0:
        return 0.0, "Calcul perte par lot impossible"

    lots = risk_amount_usd / loss_per_lot
    return round(lots, 4), "OK"
