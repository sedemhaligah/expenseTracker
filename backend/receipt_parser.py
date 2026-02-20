"""
ReceiptParser
-----------------------------------------
Extrahiert alle relevanten Informationen aus einem Belegtext.
- Betrag: bevorzugt die SUMME-Zeile
- Datum: dd.mm.yyyy ODER dd.mm.yy (auch mit OCR-Leerzeichen)
"""

import re
from datetime import datetime


class ReceiptParser:
    # 1) SUMME/ENDSUMME/GESAMT -> Betrag direkt dahinter (das ist der Total)
    total_pattern = r"(?:SUMME|ENDSUMME|GESAMT)\s*(?:EUR|€)?\s*([0-9]{1,4}[.,][0-9]{2})"

    # 2) Fallback: generische Beträge (falls SUMME nicht gefunden wird)
    amount_pattern = r"(\d{1,4}[.,]\d{2})"

    # Datum: dd.mm.yyyy ODER dd.mm.yy (mit optionalen Leerzeichen um die Punkte)
    date_pattern = r"(\d{2}\s*\.\s*\d{2}\s*\.\s*(?:\d{2}|\d{4}))"

    def parse(self, text: str) -> dict:
        """Extrahiert Betrag, Datum, Händler und Kategorie."""
        text = text.strip()

        amount_value = self.extract_total_amount(text)
        date_value = self.extract_date(text)

        return {
            "amount": amount_value,
            "date": date_value,
            "merchant": self.extract_merchant(text),
            "category": self.extract_category(text),
        }

    # -------------------------
    # BETRAG (TOTAL)
    # -------------------------
    def extract_total_amount(self, text: str) -> float:
        """
        Regel:
        1) Wenn SUMME/ENDSUMME/GESAMT vorhanden -> Betrag direkt danach nehmen
        2) Sonst fallback: letzter Betrag im Text
        """
        m = re.search(self.total_pattern, text, flags=re.IGNORECASE)
        if m:
            return float(m.group(1).replace(",", "."))

        amounts = re.findall(self.amount_pattern, text)
        if not amounts:
            raise ValueError("Kein Betrag gefunden.")

        return float(amounts[-1].replace(",", "."))

    # -------------------------
    # DATUM
    # -------------------------
    def extract_date(self, text: str):
        """
        Unterstützt:
        - 07.03.2017
        - 07.03.17
        - 07. 03. 17 (OCR mit Leerzeichen)
        """
        m = re.search(self.date_pattern, text)
        if not m:
            raise ValueError("Kein Datum gefunden.")

        raw = m.group(1).replace(" ", "")  # "07. 03. 17" -> "07.03.17"
        day, month, year = raw.split(".")

        # 2-stelliges Jahr sinnvoll interpretieren
        if len(year) == 2:
            current_yy = int(datetime.now().strftime("%y"))
            yy = int(year)
            full_year = 1900 + yy if yy > current_yy else 2000 + yy
            year = str(full_year)

        return datetime.strptime(f"{day}.{month}.{year}", "%d.%m.%Y").date()

    # -------------------------
    # HÄNDLER-ERKENNUNG
    # -------------------------
    def extract_merchant(self, text: str) -> str:
        """
        Einfacher aber besser als 'erstes Wort':
        - schaut in die ersten Zeilen
        - bevorzugt bekannte Händler
        """
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        head = lines[:6] if lines else [text]

        known = ["penny", "rewe", "edeka", "lidl", "aldi", "kaufland", "rossmann", "dm"]
        for ln in head:
            if any(k in ln.lower() for k in known):
                return ln

        # fallback: erste Zeile ohne viele Zahlen
        for ln in head:
            if sum(ch.isdigit() for ch in ln) <= 2 and len(ln) >= 3:
                return ln

        return head[0] if head else "Unbekannt"

    # -------------------------
    # KATEGORIE-ERKENNUNG
    # -------------------------
    def extract_category(self, text: str) -> str:
        """Einfache Kategorienlogik basierend auf Keywords."""
        text_lower = text.lower()

        if any(x in text_lower for x in ["edeka", "rewe", "lidl", "aldi", "penny", "kaufland"]):
            return "Lebensmittel"

        if any(x in text_lower for x in ["bahn", "hvv", "ticket", "uber", "bolt"]):
            return "Transport"

        if any(x in text_lower for x in ["dm", "rossmann", "apotheke"]):
            return "Drogerie"

        if any(x in text_lower for x in ["mcdonald", "burger", "kfc", "subway", "pizza", "döner"]):
            return "Essen"

        return "Sonstiges"
