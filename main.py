"""
wiwbot — Point d'entrée principal
Bot quantitatif XAU/USD pour MetaTrader 5
"""

from __future__ import annotations

import sys
import argparse


def main():
    parser = argparse.ArgumentParser(description="wiwbot – Quantitative XAU/USD Bot for MT5")
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Lancer uniquement le worker sans interface graphique",
    )
    parser.add_argument(
        "--symbol",
        type=str,
        default="XAUUSD",
        help="Symbole MT5 (défaut: XAUUSD)",
    )
    parser.add_argument(
        "--poll",
        type=int,
        default=12,
        help="Intervalle de polling en secondes (défaut: 12)",
    )
    args = parser.parse_args()

    if args.headless:
        from worker import BotWorker
        import time

        print("=== wiwbot (mode headless) ===")
        worker = BotWorker(symbol=args.symbol, poll_seconds=args.poll)

        def on_log(level, msg):
            print(f"[{level}] {msg}")

        worker.on_log = on_log
        worker.start()

        try:
            while worker.is_running():
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nArrêt demandé…")
            worker.stop()
    else:
        try:
            from ui_app import run_app
            run_app()
        except ImportError as e:
            print("Erreur : customtkinter est requis pour l'interface graphique.")
            print("Installez-le avec :  pip install customtkinter")
            print(f"Détail : {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()
