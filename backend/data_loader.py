"""
DataLoader
-----------------------------------------
Diese Klasse ist verantwortlich für das
Einlesen von Belegtexten.

Sie liest:
- Dateien über 'open()'
- Tastatureingaben des Nutzers

Fehler werden abgefangen und gemeldet.
"""

class DataLoader:

    def read_from_file(self, path: str) -> str:
        """Liest den Inhalt einer Datei als Text."""
        try:
            with open(path, "r", encoding="utf-8") as file:
                return file.read()
        except FileNotFoundError:
            print(f"Die Datei wurde nicht gefunden: {path}")
            return ""

    def read_from_input(self) -> str:
        """Liest Belegtext direkt aus der Tastatureingabe."""
        print("Bitte den Belegtext eingeben und ENTER drücken:")
        return input("> ")
