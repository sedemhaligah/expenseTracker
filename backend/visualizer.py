"""
Visualizer
-----------------------------------------
Diese Klasse erstellt ein professionelles
Dashboard bestehend aus mehreren Diagrammen.

Diagramme:
- Balkendiagramm pro Kategorie
- Liniendiagramm pro Monat
- Kreisdiagramm
- Händler-Ranking (horizontaler Balken)
"""

import matplotlib.pyplot as plt

class Visualizer:

    def show_dashboard(self, expenses: list, totals: dict):
        """Erstellt das Dashboard in einem Matplotlib-Fenster."""

        fig, axes = plt.subplots(2, 2, figsize=(12, 8))
        fig.suptitle("Smart Expense Tracker Dashboard")

        # -------------------------
        # 1. Kategorie-Balken
        # -------------------------
        categories = list(totals.keys())
        amounts = list(totals.values())

        axes[0, 0].bar(categories, amounts)
        axes[0, 0].set_title("Ausgaben pro Kategorie")
        axes[0, 0].tick_params(axis='x', rotation=45)

        # -------------------------
        # 2. Monatsausgaben
        # -------------------------
        monthly = {}
        for e in expenses:
            month = e["date"].replace(day=1)
            monthly[month] = monthly.get(month, 0) + e["amount"]

        months_sorted = sorted(monthly.keys())
        month_values = [monthly[m] for m in months_sorted]

        axes[0, 1].plot(months_sorted, month_values, marker="o")
        axes[0, 1].set_title("Ausgaben pro Monat")

        # -------------------------
        # 3. Kreisdiagramm
        # -------------------------
        axes[1, 0].pie(amounts, labels=categories, autopct='%1.1f%%')
        axes[1, 0].set_title("Kategorie-Anteile")

        # -------------------------
        # 4. Händler-Ranking
        # -------------------------
        merchant_total = {}
        for e in expenses:
            merchant_total[e["merchant"]] = merchant_total.get(e["merchant"], 0) + e["amount"]

        merchants = list(merchant_total.keys())
        merchant_values = list(merchant_total.values())

        axes[1, 1].barh(merchants, merchant_values)
        axes[1, 1].set_title("Top Händler")

        plt.tight_layout()
        plt.show()
