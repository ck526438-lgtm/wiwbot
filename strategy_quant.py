"""
wiwbot - Strategy Quant
Log-rendements + Z-score multi-fenêtres + filtre de régime ATR.
Évaluation strictement sur bougies clôturées (iloc[-2]).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class SignalResult:
    signal: int              # 1 = BUY, -1 = SELL, 0 = HOLD
    z_score: float
    vol_ratio: float
    atr: float
    sl_distance: float
    tp_distance: float
    reason: str


def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift(1)).abs()
    low_close = (df["low"] - df["close"].shift(1)).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False).mean()


def generate_xauusd_signal(
    df: pd.DataFrame,
    lookback_k: int = 12,
    norm_window_n: int = 120,
    z_entry: float = 1.75,
    atr_fast: int = 14,
    atr_slow: int = 72,
    vol_ratio_min: float = 0.95,
    vol_ratio_max: float = 2.40,
    sl_atr_mult: float = 2.0,
    tp_atr_mult: float = 3.5,
) -> SignalResult:
    """
    Génère un signal uniquement sur la dernière bougie CLÔTURÉE (iloc[-2]).
    """
    min_bars = max(norm_window_n + lookback_k + 5, atr_slow + 5)
    if df.empty or len(df) < min_bars:
        return SignalResult(0, 0.0, 0.0, 0.0, 0.0, 0.0, "Historique insuffisant")

    close = df["close"].astype(float)
    log_ret_k = np.log(close / close.shift(lookback_k))
    mu = log_ret_k.rolling(norm_window_n).mean()
    sigma = log_ret_k.rolling(norm_window_n).std()
    eps = 1e-9

    z_series = (log_ret_k - mu) / (sigma + eps)
    atr_fast_s = compute_atr(df, atr_fast)
    atr_slow_s = compute_atr(df, atr_slow)
    vol_ratio_s = atr_fast_s / (atr_slow_s + eps)

    # Toujours la dernière bougie fermée
    idx = -2
    z_val = float(z_series.iloc[idx])
    vr_val = float(vol_ratio_s.iloc[idx])
    atr_val = float(atr_fast_s.iloc[idx])

    # Filtre de régime de volatilité
    if not (vol_ratio_min <= vr_val <= vol_ratio_max):
        return SignalResult(
            0, z_val, vr_val, atr_val, 0.0, 0.0,
            f"Régime vol hors plage (V={vr_val:.2f})"
        )

    # Signal directionnel
    signal = 0
    reason = "Pas de signal significatif"
    if z_val >= z_entry:
        signal = 1
        reason = f"Impulsion haussière (Z={z_val:.2f})"
    elif z_val <= -z_entry:
        signal = -1
        reason = f"Impulsion baissière (Z={z_val:.2f})"

    sl_dist = sl_atr_mult * atr_val
    tp_dist = tp_atr_mult * atr_val

    return SignalResult(signal, z_val, vr_val, atr_val, sl_dist, tp_dist, reason)
