# FX Rates Tracker (Python · API REST · SQLite · CSV)

Script d'automatisation en Python qui collecte les taux de change publiés par la Banque Centrale Européenne (via l'API REST publique [Frankfurter](https://frankfurter.dev/)), les historise dans une base **SQLite** sans doublons, vérifie des seuils d'alerte et génère un export **CSV** exploitable sous Excel.

## Fonctionnalités

- **Consommation d'API REST (JSON)** avec gestion des erreurs réseau et timeout.
- **Stockage SQL (SQLite)** avec contrainte `UNIQUE` et requête `UPSERT` (`ON CONFLICT DO UPDATE`) pour garantir l'idempotence en cas d'exécutions répétées.
- **Système d'alertes** sur seuils configurables.
- **Export CSV automatique** (séparateur `;`, compatible Excel FR).
- **Mode hors-ligne (`--demo`)** et **tests unitaires** (`unittest`).

## Prérequis

Python 3.10+ (aucune bibliothèque externe requise).

## Utilisation

```bash
# Collecte réelle depuis l'API Frankfurter (base EUR)
python tracker.py

# Choisir d'autres devises cibles
python tracker.py --base EUR --symbols USD GBP CHF

# Tester hors-ligne avec les données d'exemple
python tracker.py --demo

# Lancer les tests unitaires
python -m unittest test_tracker.py -v
```

## Exemple de sortie

```text
[API] Taux récupérés pour le 2026-12-02 (base EUR).
[SQLite] 5 taux enregistrés dans rates.db.
  1 EUR = 1.4910 CAD
  1 EUR = 0.9380 CHF
  1 EUR = 0.8345 GBP
  1 EUR = 162.4500 JPY
  1 EUR = 1.0842 USD
[!] ALERTE USD : 1.0842 >= seuil 1.0800
[CSV] 5 ligne(s) exportée(s) vers exports/historique_taux.csv.
```

## Structure du projet

```text
fx-rates-tracker/
├── tracker.py         # Script principal (API, SQLite, alertes, export CSV)
├── test_tracker.py    # Tests unitaires (idempotence SQL, export CSV, alertes)
├── requirements.txt   # Dépendances (bibliothèque standard uniquement)
├── .gitignore
└── README.md
```
