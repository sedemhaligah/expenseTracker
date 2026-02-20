from pathlib import Path
from typing import Optional, Union
import csv


class ExpenseManager:
    def __init__(self, csv_path: Optional[Union[str, Path]] = None):
        self.expenses = []

        if csv_path is None:
            project_root = Path(__file__).resolve().parents[1]
            self.csv_path = project_root / "expenses.csv"
        else:
            self.csv_path = Path(csv_path)

    def add_expense(self, data: dict):
        """Fügt einen Beleg-Datensatz zur internen Liste hinzu."""
        self.expenses.append(data)

    def save_to_csv(self, path: Optional[Union[str, Path]] = None):
        """Speichert alle Ausgaben in einer CSV-Datei."""
        if not self.expenses:
            return

        target = Path(path) if path else self.csv_path

        # Ordner sicherstellen
        target.parent.mkdir(parents=True, exist_ok=True)

        with open(target, "w", newline="", encoding="utf-8") as file:
            fieldnames = ["date", "merchant", "category", "amount"]
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.expenses)

    def print_table(self):
        print("\n===== Ausgaben Übersicht =====")
        for e in self.expenses:
            print(f"{e['date']} | {e['merchant']} | {e['category']} | {e['amount']:.2f} €")

    def total_per_category(self) -> dict:
        totals = {}
        for e in self.expenses:
            totals[e["category"]] = totals.get(e["category"], 0) + e["amount"]
        return totals
