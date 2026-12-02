"""
Tests unitaires de base pour wiwbot
"""

import numpy as np
import pandas as pd
import pytest

from risk_manager import RiskConfig, calculate_position_size, fractional_kelly_f
from strategy_quant import generate_xauusd_signal, SignalResult


def test_fractional_kelly():
    cfg = RiskConfig()
    k = fractional_kelly_f(0.55, 1.8, cfg)
    assert 0 < k <= cfg.max_kelly_cap


def test_fractional_kelly_negative_edge():
    cfg = RiskConfig()
    k = fractional_kelly_f(0.40, 1.2, cfg)
    assert k == 0.0


def test_position_size_ok():
    cfg = RiskConfig()
    lots, reason = calculate_position_size(
        equity=10000,
        sl_price_distance=5.0,
        spread_points=20,
        daily_pnl=0.0,
        cfg=cfg,
    )
    assert lots > 0
    assert reason == "OK"


def test_position_size_kill_switch():
    cfg = RiskConfig()
    lots, reason = calculate_position_size(
        equity=10000,
        sl_price_distance=5.0,
        spread_points=20,
        daily_pnl=-300,  # -3% > max 2.5%
        cfg=cfg,
    )
    assert lots == 0.0
    assert "Kill-switch" in reason


def test_position_size_high_spread():
    cfg = RiskConfig()
    lots, reason = calculate_position_size(
        equity=10000,
        sl_price_distance=5.0,
        spread_points=80,
        daily_pnl=0.0,
        cfg=cfg,
    )
    assert lots == 0.0
    assert "Spread" in reason


def test_signal_generation():
    n = 300
    rng = np.random.default_rng(42)
    df = pd.DataFrame({
        "time": pd.date_range("2024-01-01", periods=n, freq="h"),
        "open": rng.uniform(1900, 2100, n),
        "high": rng.uniform(1900, 2100, n),
        "low": rng.uniform(1900, 2100, n),
        "close": rng.uniform(1900, 2100, n),
        "tick_volume": rng.integers(100, 1000, n),
    })
    sig = generate_xauusd_signal(df)
    assert isinstance(sig, SignalResult)
    assert sig.signal in (-1, 0, 1)
