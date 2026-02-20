"""
main.py – vereinfachte Eingabe (Option A)
-----------------------------------------
Belege werden direkt eingegeben.
Leere Eingabe (ENTER) beendet den Prozess.
"""

from backend.receipt_parser import ReceiptParser
from backend.expense_manager import ExpenseManager
from backend.visualizer import Visualizer

def main():

    parser = ReceiptParser()
    manager = ExpenseManager()
    visualizer = Visualizer()

    print("=== Smart Expense Tracker ===")
    print("Gib deinen Beleg ein (oder drücke ENTER zum Beenden):\n")

    while True:
        raw = input("> ").strip()

        # Wenn ENTER → stoppen
        if raw == "":
            break

        try:
            parsed = parser.parse(raw)
            #debug ausgabe
            print("Parsed:", parsed)
            manager.add_expense(parsed)
            print("Beleg gespeichert.\n")

        except Exception as error:
            print(f"❌ PARSE FEHLER: {error}")
            print(f"❌ Text nicht erkannt: {raw}\n")

    # ------------------------------
    # ETL LOAD – CSV SPEICHERN
    # ------------------------------
    print("\n=== Speichere CSV ===")
    manager.save_to_csv()   #HIER wird die CSV erzeugt
    print("CSV gespeichert als: expenses.csv")

    # ------------------------------
    # Tabellarische Ausgabe
    # ------------------------------
    manager.print_table()

    # ------------------------------
    # Dashboard
    # ------------------------------
    totals = manager.total_per_category()
    visualizer.show_dashboard(manager.expenses, totals)


if __name__ == "__main__":
    main()
