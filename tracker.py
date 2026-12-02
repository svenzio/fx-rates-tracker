"""
fx-rates-tracker
Script Python d'automatisation qui récupère les taux de change de la BCE
via l'API REST Frankfurter, les stocke en SQLite et exporte un rapport CSV.
"""

import argparse
import csv
import json
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "https://api.frankfurter.dev/v1/latest"
DEFAULT_CURRENCIES = ["USD", "GBP", "CHF", "JPY", "CAD"]
DB_PATH = Path("rates.db")
EXPORT_DIR = Path("exports")


def fetch_rates(base: str = "EUR", symbols: list[str] | None = None) -> dict:
    """Interroge l'API REST Frankfurter et retourne la réponse JSON décodée."""
    targets = symbols or DEFAULT_CURRENCIES
    query = f"?base={base.upper()}&symbols={','.join(c.upper() for c in targets)}"
    url = API_URL + query

    req = urllib.request.Request(url, headers={"User-Agent": "fx-rates-tracker/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status != 200:
                raise RuntimeError(f"Erreur HTTP {response.status}")
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Impossible de contacter l'API ({exc.reason})") from exc


def get_demo_data() -> dict:
    """Jeu de données d'exemple pour tester le script hors-ligne."""
    return {
        "amount": 1.0,
        "base": "EUR",
        "date": "2026-12-02",
        "rates": {
            "USD": 1.0842,
            "GBP": 0.8345,
            "CHF": 0.9380,
            "JPY": 162.45,
            "CAD": 1.4910,
        },
    }


def init_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Initialise la base SQLite et crée la table des taux si elle n'existe pas."""
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS exchange_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rate_date TEXT NOT NULL,
            base_currency TEXT NOT NULL,
            target_currency TEXT NOT NULL,
            rate REAL NOT NULL,
            UNIQUE(rate_date, base_currency, target_currency)
        )
        """
    )
    conn.commit()
    return conn


def save_rates(conn: sqlite3.Connection, payload: dict) -> int:
    """Insère ou met à jour les taux sans créer de doublons (UPSERT SQL)."""
    rate_date = payload["date"]
    base = payload["base"]
    rates = payload["rates"]

    rows = [(rate_date, base, currency, float(value)) for currency, value in rates.items()]
    conn.executemany(
        """
        INSERT INTO exchange_rates (rate_date, base_currency, target_currency, rate)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(rate_date, base_currency, target_currency)
        DO UPDATE SET rate = excluded.rate
        """,
        rows,
    )
    conn.commit()
    return len(rows)


def export_csv(conn: sqlite3.Connection, output_path: Path) -> int:
    """Exporte l'historique SQLite vers un fichier CSV propre."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cursor = conn.execute(
        """
        SELECT rate_date, base_currency, target_currency, rate
        FROM exchange_rates
        ORDER BY rate_date DESC, target_currency ASC
        """
    )
    rows = cursor.fetchall()

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["date", "base", "devise", "taux"])
        writer.writerows(rows)

    return len(rows)


def check_alerts(rates: dict[str, float], thresholds: dict[str, float]) -> list[str]:
    """Vérifie si certains taux dépassent un seuil défini."""
    alerts = []
    for currency, limit in thresholds.items():
        if currency in rates and rates[currency] >= limit:
            alerts.append(f"ALERTE {currency} : {rates[currency]:.4f} >= seuil {limit:.4f}")
    return alerts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collecte automatique des taux de change (API REST -> SQLite -> CSV)."
    )
    parser.add_argument("--base", default="EUR", help="Devise de référence (défaut : EUR)")
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=DEFAULT_CURRENCIES,
        help="Devises cibles (ex: USD GBP CHF)",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Utilise des données locales d'exemple (sans appel réseau)",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DB_PATH,
        help="Chemin de la base SQLite (défaut : rates.db)",
    )
    parser.add_argument(
        "--export",
        type=Path,
        default=EXPORT_DIR / "historique_taux.csv",
        help="Chemin du fichier CSV exporté",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.demo:
        payload = get_demo_data()
        print("[Mode démo] Données locales chargées.")
    else:
        payload = fetch_rates(base=args.base, symbols=args.symbols)
        print(f"[API] Taux récupérés pour le {payload['date']} (base {payload['base']}).")

    conn = init_db(args.db)
    try:
        saved = save_rates(conn, payload)
        exported = export_csv(conn, args.export)
    finally:
        conn.close()

    print(f"[SQLite] {saved} taux enregistrés dans {args.db}.")
    for currency, rate in sorted(payload["rates"].items()):
        print(f"  1 {payload['base']} = {rate:.4f} {currency}")

    alerts = check_alerts(payload["rates"], {"USD": 1.08, "GBP": 0.85})
    for alert in alerts:
        print(f"[!] {alert}")

    print(f"[CSV] {exported} ligne(s) exportée(s) vers {args.export}.")


if __name__ == "__main__":
    main()
