"""
wiwbot - MetaTrader 5 Engine
Passerelle robuste vers MT5 avec reconnexion automatique et normalisation.
"""

from __future__ import annotations

import time
from typing import Optional

import MetaTrader5 as mt5
import pandas as pd


class MT5Engine:
    def __init__(self, symbol: str = "XAUUSD", magic: int = 20261202):
        self.symbol = symbol
        self.magic = magic
        self._connected = False

    def connect(self, max_retries: int = 5, retry_delay: float = 2.0) -> bool:
        """Connexion avec tentatives de reconnexion."""
        for attempt in range(1, max_retries + 1):
            if mt5.initialize():
                info = mt5.symbol_info(self.symbol)
                if info is None:
                    # Essayer des variantes courantes
                    for alt in ("GOLD", "XAUUSD.m", "XAUUSDm", "XAUUSD."):
                        info = mt5.symbol_info(alt)
                        if info is not None:
                            self.symbol = alt
                            break
                    if info is None:
                        mt5.shutdown()
                        time.sleep(retry_delay)
                        continue

                if not info.visible:
                    mt5.symbol_select(self.symbol, True)

                self._connected = True
                return True

            time.sleep(retry_delay)

        self._connected = False
        return False

    def ensure_connected(self) -> bool:
        """Vérifie et reconnecte si nécessaire."""
        if self._connected and mt5.terminal_info() is not None:
            return True
        return self.connect()

    def get_rates(
        self,
        timeframe=mt5.TIMEFRAME_H1,
        bars: int = 1000,
    ) -> pd.DataFrame:
        if not self.ensure_connected():
            return pd.DataFrame()

        rates = mt5.copy_rates_from_pos(self.symbol, timeframe, 0, bars)
        if rates is None or len(rates) == 0:
            return pd.DataFrame()

        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        return df

    def current_spread_points(self) -> int:
        if not self.ensure_connected():
            return 999999

        tick = mt5.symbol_info_tick(self.symbol)
        info = mt5.symbol_info(self.symbol)
        if tick is None or info is None or info.point == 0:
            return 999999
        return int(round((tick.ask - tick.bid) / info.point))

    def normalize_volume(self, volume: float) -> float:
        info = mt5.symbol_info(self.symbol)
        if info is None:
            return 0.0
        step = info.volume_step
        vol = max(info.volume_min, min(info.volume_max, round(volume / step) * step))
        return round(vol, 4)

    def send_market_order(
        self,
        order_type: int,
        volume: float,
        sl: float,
        tp: float,
        comment: str = "wiwbot",
    ) -> Optional[mt5.OrderSendResult]:
        if not self.ensure_connected():
            return None

        tick = mt5.symbol_info_tick(self.symbol)
        if tick is None:
            return None

        price = tick.ask if order_type == mt5.ORDER_TYPE_BUY else tick.bid
        volume = self.normalize_volume(volume)
        if volume <= 0:
            return None

        # Arrondi des prix selon les digits du symbole
        info = mt5.symbol_info(self.symbol)
        digits = info.digits if info else 2
        price = round(price, digits)
        sl = round(sl, digits)
        tp = round(tp, digits)

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": self.symbol,
            "volume": volume,
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 40,
            "magic": self.magic,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        return result

    def account_equity(self) -> float:
        if not self.ensure_connected():
            return 0.0
        info = mt5.account_info()
        return float(info.equity) if info else 0.0

    def account_balance(self) -> float:
        if not self.ensure_connected():
            return 0.0
        info = mt5.account_info()
        return float(info.balance) if info else 0.0

    def daily_pnl(self) -> float:
        """PnL réalisé de la journée (UTC)."""
        if not self.ensure_connected():
            return 0.0

        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        deals = mt5.history_deals_get(start, now)
        if deals is None:
            return 0.0
        return sum(float(d.profit + d.swap + d.commission) for d in deals)

    def positions_count(self) -> int:
        if not self.ensure_connected():
            return 0
        positions = mt5.positions_get(symbol=self.symbol)
        if positions is None:
            return 0
        return sum(1 for p in positions if p.magic == self.magic)

    def close_all_positions(self) -> int:
        """Ferme toutes les positions du magic number. Retourne le nombre fermé."""
        if not self.ensure_connected():
            return 0

        positions = mt5.positions_get(symbol=self.symbol)
        if positions is None:
            return 0

        closed = 0
        for pos in positions:
            if pos.magic != self.magic:
                continue
            order_type = mt5.ORDER_TYPE_SELL if pos.type == mt5.POSITION_TYPE_BUY else mt5.ORDER_TYPE_BUY
            tick = mt5.symbol_info_tick(self.symbol)
            if tick is None:
                continue
            price = tick.bid if pos.type == mt5.POSITION_TYPE_BUY else tick.ask
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": self.symbol,
                "volume": pos.volume,
                "type": order_type,
                "position": pos.ticket,
                "price": price,
                "deviation": 40,
                "magic": self.magic,
                "comment": "wiwbot_close",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            result = mt5.order_send(request)
            if result and result.retcode == mt5.TRADE_RETCODE_DONE:
                closed += 1
        return closed

    def shutdown(self):
        mt5.shutdown()
        self._connected = False
