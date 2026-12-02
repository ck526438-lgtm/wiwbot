# wiwbot

**Quantitative XAU/USD Trading Bot for MetaTrader 5**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![MetaTrader5](https://img.shields.io/badge/MetaTrader-5-orange.svg)](https://www.metatrader5.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen.svg)]()

Bot de trading algorithmique professionnel pour l’or (XAU/USD).  
Stratégie statistique long terme + gestion probabiliste du risque + exécution résiliente.

---

## Fonctionnalités

- Signaux uniquement sur **bougies clôturées** (zéro repeint)
- Log-rendements + Z-score multi-fenêtres
- Filtre de régime de volatilité (ATR rapide / ATR lent)
- Dimensionnement par **Kelly fractionnaire** + plafond de risque
- Kill-switch journalier automatique
- Reconnexion automatique à MetaTrader 5
- Interface graphique moderne (CustomTkinter)
- Mode headless pour VPS
- Journalisation complète SQLite
- Prêt pour compilation en `.exe`

---

## Architecture

```text
wiwbot/
├── main.py              # Point d'entrée (UI ou headless)
├── mt5_engine.py        # Passerelle MT5 (connexion, données, ordres)
├── strategy_quant.py    # Log-rendements + Z-score + régime ATR
├── risk_manager.py      # Volatility targeting + Kelly + kill-switch
├── storage.py           # Journalisation SQLite
├── worker.py            # Boucle d'exécution (Thread dédié)
├── ui_app.py            # Interface graphique
├── config.py            # Paramètres centralisés
├── requirements.txt
├── build_exe.bat
└── LICENSE
```

---

## Installation

```bash
# 1. Cloner le dépôt
git clone https://github.com/ck526438-lgtm/wiwbot.git
cd wiwbot

# 2. Créer un environnement virtuel (recommandé)
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt
```

### Configuration MetaTrader 5

1. Ouvre MetaTrader 5
2. Va dans **Outils → Options → Expert Advisors**
3. Coche **Autoriser le trading algorithmique**
4. Vérifie que le symbole correspond bien (`XAUUSD`, `GOLD`, `XAUUSD.m`...)

---

## Utilisation

### Interface graphique

```bash
python main.py
```

### Mode headless (VPS / serveur)

```bash
python main.py --headless
python main.py --headless --symbol XAUUSD --poll 15
```

---

## Compilation en .exe (Windows)

Double-cliquez sur `build_exe.bat` ou exécutez :

```bash
pyinstaller --onedir --windowed --name "wiwbot" main.py
```

L’exécutable se trouve ensuite dans `dist/wiwbot/wiwbot.exe`.

---

## Paramètres par défaut

| Paramètre              | Valeur     | Description                              |
|------------------------|------------|------------------------------------------|
| Timeframe              | H1         | Bougies horaires                         |
| lookback_k             | 12         | Horizon des log-rendements               |
| norm_window_n          | 120        | Fenêtre de normalisation Z-score         |
| z_entry                | 1.75       | Seuil d’entrée (± écarts-types)          |
| ATR fast / slow        | 14 / 72    | Régime de volatilité                     |
| vol_ratio              | 0.95–2.40  | Plage autorisée                          |
| SL / TP                | 2.0× / 3.5× ATR | Asymétrie rendement/risque          |
| Risk max / trade       | 0.75 %     | Plafond de risque                        |
| Kelly fraction         | 25 %       | Fraction prudente du Kelly               |
| Kill-switch            | -2.5 %     | Perte journalière maximale               |
| Spread max             | 45 points  | Blocage si spread trop large             |

Les paramètres sont modifiables dans `config.py`.

---

## Avertissement

Ce logiciel est fourni **à des fins éducatives et de recherche**.  
Le trading automatisé comporte un risque de perte en capital.  
**Testez toujours longuement en compte démo** avant tout passage en réel.

---

## Licence

Distribué sous licence **MIT**. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

---

**wiwbot** — Disciplined volatility exploitation for XAU/USD.

---

## CI/CD (GitHub Actions)

Le projet inclut deux workflows automatiques :

### 1. CI (à chaque push / pull request)
- Vérification de la syntaxe Python
- Linting avec flake8
- Exécution des tests unitaires

### 2. Release (quand tu crées un tag)
Pour publier une nouvelle version :

```bash
git tag v1.0.0
git push origin v1.0.0
```

GitHub Actions va automatiquement :
1. Builder l’exécutable Windows avec PyInstaller
2. Créer une **Release** GitHub
3. Joindre le fichier `wiwbot-windows.zip`

Tu pourras ensuite télécharger l’exe directement depuis l’onglet **Releases** du dépôt.
