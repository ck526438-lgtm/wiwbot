"""
wiwbot - Interface graphique desktop (CustomTkinter)
Tableau de bord temps réel découplé de la boucle critique.
"""

from __future__ import annotations

import customtkinter as ctk
from datetime import datetime
from typing import Optional

from worker import BotWorker


class WiwBotApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("wiwbot — Quant XAU/USD")
        self.geometry("980x720")
        self.minsize(860, 640)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.worker: Optional[BotWorker] = None
        self._build_ui()
        self._create_worker()

        # Mise à jour périodique légère de l'horloge
        self._tick_clock()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, height=64, corner_radius=0)
        header.pack(fill="x", padx=0, pady=0)
        header.pack_propagate(False)

        title = ctk.CTkLabel(
            header,
            text="wiwbot",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.pack(side="left", padx=20, pady=12)

        subtitle = ctk.CTkLabel(
            header,
            text="Quantitative XAU/USD  •  MetaTrader 5",
            font=ctk.CTkFont(size=13),
            text_color=("gray70", "gray60"),
        )
        subtitle.pack(side="left", padx=4, pady=16)

        self.clock_label = ctk.CTkLabel(
            header,
            text="",
            font=ctk.CTkFont(size=13),
            text_color=("gray70", "gray60"),
        )
        self.clock_label.pack(side="right", padx=20)

        # Corps principal
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=12)

        # Colonne gauche – Contrôles + Stats
        left = ctk.CTkFrame(body, width=320)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)

        # Boutons
        btn_frame = ctk.CTkFrame(left, fg_color="transparent")
        btn_frame.pack(fill="x", padx=12, pady=(16, 8))

        self.btn_start = ctk.CTkButton(
            btn_frame,
            text="▶  Démarrer",
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#1f8b4c",
            hover_color="#176b3a",
            command=self._on_start,
        )
        self.btn_start.pack(fill="x", pady=(0, 8))

        self.btn_stop = ctk.CTkButton(
            btn_frame,
            text="⏹  Arrêter",
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#8b1f1f",
            hover_color="#6b1717",
            state="disabled",
            command=self._on_stop,
        )
        self.btn_stop.pack(fill="x", pady=(0, 8))

        self.btn_close = ctk.CTkButton(
            btn_frame,
            text="⚠  Fermer toutes les positions",
            height=36,
            font=ctk.CTkFont(size=13),
            fg_color="#8b5a1f",
            hover_color="#6b4517",
            command=self._on_force_close,
        )
        self.btn_close.pack(fill="x")

        # Status card
        status_card = ctk.CTkFrame(left)
        status_card.pack(fill="x", padx=12, pady=12)

        ctk.CTkLabel(
            status_card,
            text="État du système",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", padx=12, pady=(10, 6))

        self.lbl_status = self._stat_row(status_card, "Statut", "Arrêté")
        self.lbl_equity = self._stat_row(status_card, "Équité", "—")
        self.lbl_daily = self._stat_row(status_card, "PnL journalier", "—")
        self.lbl_spread = self._stat_row(status_card, "Spread (pts)", "—")
        self.lbl_pos = self._stat_row(status_card, "Positions ouvertes", "0")

        # Signal card
        signal_card = ctk.CTkFrame(left)
        signal_card.pack(fill="x", padx=12, pady=(0, 12))

        ctk.CTkLabel(
            signal_card,
            text="Dernier signal",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", padx=12, pady=(10, 6))

        self.lbl_signal = self._stat_row(signal_card, "Direction", "—")
        self.lbl_z = self._stat_row(signal_card, "Z-score", "—")
        self.lbl_vr = self._stat_row(signal_card, "Ratio ATR", "—")
        self.lbl_reason = ctk.CTkLabel(
            signal_card,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=("gray70", "gray60"),
            wraplength=280,
            justify="left",
        )
        self.lbl_reason.pack(anchor="w", padx=12, pady=(4, 12))

        # Colonne droite – Logs
        right = ctk.CTkFrame(body)
        right.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(
            right,
            text="Journal d'exécution",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=14, pady=(12, 6))

        self.log_box = ctk.CTkTextbox(
            right,
            font=ctk.CTkFont(family="Consolas", size=12),
            wrap="word",
        )
        self.log_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.log_box.configure(state="disabled")

    def _stat_row(self, parent, label: str, value: str) -> ctk.CTkLabel:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=2)
        ctk.CTkLabel(row, text=label, font=ctk.CTkFont(size=12), text_color=("gray70", "gray60")).pack(side="left")
        val = ctk.CTkLabel(row, text=value, font=ctk.CTkFont(size=12, weight="bold"))
        val.pack(side="right")
        return val

    def _create_worker(self):
        self.worker = BotWorker(
            on_status=self._on_status_update,
            on_log=self._on_log,
        )

    def _on_start(self):
        if self.worker and not self.worker.is_running():
            self.worker.start()
            self.btn_start.configure(state="disabled")
            self.btn_stop.configure(state="normal")

    def _on_stop(self):
        if self.worker and self.worker.is_running():
            self.worker.stop()
            self.btn_start.configure(state="normal")
            self.btn_stop.configure(state="disabled")

    def _on_force_close(self):
        if self.worker:
            n = self.worker.force_close_all()
            self._append_log("WARNING", f"Fermeture forcée → {n} position(s) fermée(s)")

    def _on_status_update(self, stats: dict):
        def update():
            status = stats.get("status", "—")
            color = {
                "running": "#2ecc71",
                "stopped": "#e74c3c",
                "error": "#e67e22",
            }.get(status, "#bdc3c7")

            self.lbl_status.configure(text=status.upper(), text_color=color)
            self.lbl_equity.configure(text=f"{stats.get('equity', 0):,.2f} $")
            pnl = stats.get("daily_pnl", 0)
            pnl_color = "#2ecc71" if pnl >= 0 else "#e74c3c"
            self.lbl_daily.configure(text=f"{pnl:+,.2f} $", text_color=pnl_color)
            self.lbl_spread.configure(text=str(stats.get("spread", "—")))
            self.lbl_pos.configure(text=str(stats.get("open_positions", 0)))

            sig = stats.get("last_signal", "—")
            sig_color = {"BUY": "#2ecc71", "SELL": "#e74c3c"}.get(sig, "#bdc3c7")
            self.lbl_signal.configure(text=sig, text_color=sig_color)
            self.lbl_z.configure(text=f"{stats.get('last_z', 0):.2f}")
            self.lbl_vr.configure(text=f"{stats.get('last_vr', 0):.2f}")
            self.lbl_reason.configure(text=stats.get("last_reason", ""))

        self.after(0, update)

    def _on_log(self, level: str, message: str):
        self.after(0, lambda: self._append_log(level, message))

    def _append_log(self, level: str, message: str):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [{level}] {message}\n"
        self.log_box.configure(state="normal")
        self.log_box.insert("end", line)
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _tick_clock(self):
        self.clock_label.configure(text=datetime.now().strftime("%Y-%m-%d  %H:%M:%S"))
        self.after(1000, self._tick_clock)

    def on_closing(self):
        if self.worker and self.worker.is_running():
            self.worker.stop()
        self.destroy()


def run_app():
    app = WiwBotApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
