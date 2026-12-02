# wiwbot — Quantitative XAU/USD Bot for MetaTrader 5

Bot de trading algorithmique professionnel pour l’or (XAU/USD).  
Stratégie statistique long terme + gestion probabiliste du risque + exécution résiliente.

---

## Architecture

```
wiwbot/
├── main.py              # Point d'entrée (UI ou headless)
├── mt5_engine.py        # Passerelle MT5 (connexion, données, ordres)
├── strategy_quant.py    # Log-rendements + Z-score + régime ATR
├── risk_manager.py      # Volatility targeting + Kelly fractionnaire + kill-switch
├── storage.py           # Journalisation SQLite
├── worker.py            # Boucle d'exécution (Thread dédié)
├── ui_app.py            # Interface graphique CustomTkinter
├── requirements.txt
└── README.md
```

## Principes

| Module | Rôle |
|--------|------|
| **strategy_quant** | Signaux uniquement sur bougies **clôturées** (`iloc[-2]`) – zéro repeint |
| **risk_manager** | Taille de position = min(0.75 %, 25 % Kelly) + kill-switch -2.5 % journalier |
| **mt5_engine** | Reconnexion automatique + normalisation volume_step + magic number unique |
| **worker** | Découplage total UI ↔ boucle critique |

## Installation

```bash
# 1. Créer un environnement virtuel (recommandé)
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Lancer MetaTrader 5 et activer le trading algorithmique
#    Outils → Options → Expert Advisors → ☑ Autoriser le trading algorithmique
```

## Lancement

### Interface graphique (recommandé)

```bash
python main.py
```

### Mode headless (VPS / serveur)

```bash
python main.py --headless
python main.py --headless --symbol XAUUSD --poll 15
```

## Compilation en .exe (Windows)

```bash
pyinstaller --onedir --windowed --name "wiwbot" --icon=NONE main.py
```

Le dossier `dist/wiwbot/` contient l’exécutable et peut être copié sur n’importe quelle machine Windows (avec MT5 installé).

> Préférez `--onedir` plutôt que `--onefile` pour un démarrage plus rapide et un accès direct à `bot_state.db`.

## Paramètres de stratégie (par défaut)

| Paramètre | Valeur | Description |
|-----------|--------|-------------|
| Timeframe | H1 | Bougies horaires |
| lookback_k | 12 | Horizon des log-rendements |
| norm_window_n | 120 | Fenêtre de normalisation Z-score |
| z_entry | 1.75 | Seuil d’entrée (± écarts-types) |
| ATR fast / slow | 14 / 72 | Régime de volatilité |
| vol_ratio | 0.95 – 2.40 | Plage autorisée |
| SL / TP | 2.0× / 3.5× ATR | Asymétrie rendement/risque |
| Risk max / trade | 0.75 % | Plafond de risque |
| Kelly fraction | 25 % | Fraction prudente |
| Kill-switch | -2.5 % | Perte journalière max |
| Spread max | 45 points | Blocage si spread trop large |

## Base de données

Toutes les exécutions sont journalisées dans `bot_state.db` (SQLite) :

- Table `trade_logs` : chaque ordre (prix, SL, TP, Z-score, retcode MT5…)
- Table `bot_events` : logs système

## Avertissement

Ce logiciel est fourni à des fins éducatives et de recherche.  
Le trading automatisé comporte un risque de perte en capital.  
Testez toujours longuement en **compte démo** avant tout passage en réel.

---

**wiwbot** — Disciplined volatility exploitation for XAU/USD.
