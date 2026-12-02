"""
wiwbot - Configuration centralisée
Modifiez ici les paramètres de stratégie et de risque.
"""

from dataclasses import dataclass


@dataclass
class StrategyConfig:
    # Timeframe utilisé dans le worker (H1 recommandé)
    timeframe_name: str = "H1"

    # Log-rendements & Z-score
    lookback_k: int = 12
    norm_window_n: int = 120
    z_entry: float = 1.75

    # Régime ATR
    atr_fast: int = 14
    atr_slow: int = 72
    vol_ratio_min: float = 0.95
    vol_ratio_max: float = 2.40

    # Stops dynamiques
    sl_atr_mult: float = 2.0
    tp_atr_mult: float = 3.5


@dataclass
class RiskConfigOverride:
    base_risk_per_trade: float = 0.0075
    kelly_fraction: float = 0.25
    max_kelly_cap: float = 0.015
    max_daily_loss_pct: float = 0.025
    max_spread_points: int = 45
    contract_size: float = 100.0
    max_open_positions: int = 1


# Instance globale par défaut
STRATEGY = StrategyConfig()
RISK = RiskConfigOverride()
