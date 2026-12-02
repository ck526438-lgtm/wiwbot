"""
wiwbot - Worker
Boucle d'exécution temps réel sur bougies clôturées (Thread dédié).
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Callable, Optional

import MetaTrader5 as mt5

from mt5_engine import MT5Engine
from risk_manager import RiskConfig, calculate_position_size
from strategy_quant import generate_xauusd_signal, SignalResult
from storage import BotStorage


class BotWorker:
    def __init__(
        self,
        symbol: str = "XAUUSD",
        magic: int = 20261202,
        poll_seconds: int = 12,
        on_status: Optional[Callable[[dict], None]] = None,
        on_log: Optional[Callable[[str, str], None]] = None,
    ):
        self.engine = MT5Engine(symbol=symbol, magic=magic)
        self.risk_cfg = RiskConfig()
        self.storage = BotStorage("bot_state.db")
        self.poll_seconds = poll_seconds
        self.on_status = on_status
        self.on_log = on_log

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._last_bar_time = None
        self._last_signal: Optional[SignalResult] = None
        self._stats = {
            "status": "stopped",
            "equity": 0.0,
            "daily_pnl": 0.0,
            "spread": 0,
            "open_positions": 0,
            "last_signal": "—",
            "last_z": 0.0,
            "last_vr": 0.0,
            "last_reason": "",
            "trades_today": 0,
        }

    def _emit_log(self, level: str, message: str):
        self.storage.log_event(level, message)
        if self.on_log:
            self.on_log(level, message)

    def _emit_status(self):
        if self.on_status:
            self.on_status(self._stats.copy())

    def start(self):
        if self._running:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._running = True
        self._stats["status"] = "running"
        self._emit_log("INFO", "Worker démarré")
        self._emit_status()

    def stop(self):
        if not self._running:
            return
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=8)
        self._running = False
        self._stats["status"] = "stopped"
        self._emit_log("INFO", "Worker arrêté")
        self._emit_status()

    def is_running(self) -> bool:
        return self._running

    def force_close_all(self):
        n = self.engine.close_all_positions()
        self._emit_log("WARNING", f"Fermeture forcée de {n} position(s)")
        return n

    def _update_stats(self, signal: Optional[SignalResult] = None):
        try:
            self._stats["equity"] = self.engine.account_equity()
            self._stats["daily_pnl"] = self.engine.daily_pnl()
            self._stats["spread"] = self.engine.current_spread_points()
            self._stats["open_positions"] = self.engine.positions_count()
            if signal:
                self._last_signal = signal
                self._stats["last_signal"] = {1: "BUY", -1: "SELL", 0: "HOLD"}.get(signal.signal, "—")
                self._stats["last_z"] = signal.z_score
                self._stats["last_vr"] = signal.vol_ratio
                self._stats["last_reason"] = signal.reason
        except Exception:
            pass
        self._emit_status()

    def _run_loop(self):
        if not self.engine.connect():
            self._emit_log("ERROR", "Échec de connexion à MetaTrader 5")
            self._stats["status"] = "error"
            self._emit_status()
            self._running = False
            return

        self._emit_log("INFO", f"Connecté à MT5 – symbole {self.engine.symbol}")
        self._stats["status"] = "running"

        while not self._stop_event.is_set():
            try:
                if not self.engine.ensure_connected():
                    self._emit_log("WARNING", "Connexion MT5 perdue – tentative de reconnexion…")
                    time.sleep(3)
                    continue

                df = self.engine.get_rates(bars=600)
                if df.empty or len(df) < 200:
                    self._emit_log("WARNING", "Données insuffisantes")
                    time.sleep(self.poll_seconds)
                    continue

                # Nouvelle bougie clôturée ?
                current_bar_time = df["time"].iloc[-2]
                if self._last_bar_time is not None and current_bar_time <= self._last_bar_time:
                    self._update_stats(self._last_signal)
                    time.sleep(self.poll_seconds)
                    continue

                self._last_bar_time = current_bar_time
                signal = generate_xauusd_signal(df)
                self._update_stats(signal)

                if signal.signal == 0:
                    time.sleep(self.poll_seconds)
                    continue

                # Calcul de taille
                equity = self.engine.account_equity()
                spread = self.engine.current_spread_points()
                daily_pnl = self.engine.daily_pnl()
                open_pos = self.engine.positions_count()

                volume, reason = calculate_position_size(
                    equity=equity,
                    sl_price_distance=signal.sl_distance,
                    spread_points=spread,
                    daily_pnl=daily_pnl,
                    cfg=self.risk_cfg,
                    open_positions=open_pos,
                )

                if volume <= 0:
                    self._emit_log("INFO", f"Trade ignoré : {reason}")
                    self.storage.log_execution(
                        self.engine.symbol, "NONE", 0.0, 0.0, 0.0, 0.0,
                        signal.z_score, signal.vol_ratio, signal.atr,
                        None, "SKIP", reason,
                    )
                    time.sleep(self.poll_seconds)
                    continue

                # Construction de l'ordre
                tick = mt5.symbol_info_tick(self.engine.symbol)
                if tick is None:
                    time.sleep(self.poll_seconds)
                    continue

                if signal.signal == 1:
                    order_type = mt5.ORDER_TYPE_BUY
                    price = tick.ask
                    sl = price - signal.sl_distance
                    tp = price + signal.tp_distance
                    direction = "BUY"
                else:
                    order_type = mt5.ORDER_TYPE_SELL
                    price = tick.bid
                    sl = price + signal.sl_distance
                    tp = price - signal.tp_distance
                    direction = "SELL"

                result = self.engine.send_market_order(
                    order_type=order_type,
                    volume=volume,
                    sl=sl,
                    tp=tp,
                    comment="wiwbot",
                )

                retcode = result.retcode if result else None
                status = "FILLED" if result and result.retcode == mt5.TRADE_RETCODE_DONE else "REJECTED"
                note = signal.reason
                if result and result.retcode != mt5.TRADE_RETCODE_DONE:
                    note = f"{signal.reason} | retcode={result.retcode} {getattr(result, 'comment', '')}"

                self.storage.log_execution(
                    self.engine.symbol,
                    direction,
                    volume,
                    price,
                    sl,
                    tp,
                    signal.z_score,
                    signal.vol_ratio,
                    signal.atr,
                    retcode,
                    status,
                    note,
                )

                if status == "FILLED":
                    self._emit_log("TRADE", f"{direction} {volume} lot @ {price:.2f} | SL={sl:.2f} TP={tp:.2f}")
                    self._stats["trades_today"] += 1
                else:
                    self._emit_log("WARNING", f"Ordre rejeté : {note}")

            except Exception as e:
                self._emit_log("ERROR", f"Exception dans la boucle : {e}")
                time.sleep(5)

            time.sleep(self.poll_seconds)

        self.engine.shutdown()
        self._running = False
        self._stats["status"] = "stopped"
        self._emit_status()
