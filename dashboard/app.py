import sys
from pathlib import Path
from datetime import date, timedelta
from io import BytesIO

import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

#  OCR (Foto -> Text)
from PIL import Image
import numpy as np

try:
    import pytesseract
    import cv2
    HAVE_OCR = True
except Exception:
    HAVE_OCR = False


# -----------------------------------------------------------------------------------
# Projektpfade
# -----------------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]  # Hauptordner (enthält backend/, dashboard/, main.py)
EXPENSES_PATH = ROOT / "expenses.csv"
INCOMES_PATH = ROOT / "incomes.csv"

# Backend importierbar machen
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

HAVE_BACKEND = True
try:
    from backend.expense_manager import ExpenseManager
    from backend.receipt_parser import ReceiptParser
except Exception:
    HAVE_BACKEND = False

try:
    from backend.utils import format_log
    HAVE_UTILS = True
except Exception:
    HAVE_UTILS = False

# -----------------------------------------------------------------------------------
# Streamlit Setup
# -----------------------------------------------------------------------------------
st.set_page_config(page_title="Smart Expense Tracker Dashboard", layout="wide")
st.title("💸 Smart Expense Tracker – Dashboard")

DEFAULT_CATEGORIES = ["Lebensmittel", "Transport", "Drogerie", "Essen", "Sonstiges"]


# -----------------------------------------------------------------------------------
# OCR Helper
# -----------------------------------------------------------------------------------
def ocr_receipt_image(img: Image.Image) -> str:
    """
    OCR: Bild -> Text
    Einfache Vorverarbeitung für bessere Erkennung:
    - RGB -> Graustufen
    - leichtes Blur
    - Otsu-Threshold
    """
    if not HAVE_OCR:
        raise RuntimeError("OCR nicht verfügbar. Bitte pytesseract/opencv installieren.")

    arr = np.array(img)

    # RGBA -> RGB, falls nötig
    if arr.ndim == 3 and arr.shape[2] == 4:
        arr = cv2.cvtColor(arr, cv2.COLOR_RGBA2RGB)

    # Graustufen
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)

    # Rauschen reduzieren
    gray = cv2.GaussianBlur(gray, (3, 3), 0)

    # Thresholding
    _, thr = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # OCR-Konfiguration: Block Text
    config = "--psm 6"


    # text = pytesseract.image_to_string(thr, lang="eng", config=config)
    text = pytesseract.image_to_string(thr, lang="deu+eng", config=config)

    return (text or "").strip()


# -----------------------------------------------------------------------------------
# Laden & Speichern (Cache)
# -----------------------------------------------------------------------------------
@st.cache_data
def load_expenses(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        return pd.DataFrame(columns=["date", "merchant", "category", "amount"])

    df = pd.read_csv(csv_path)

    # Spalten sicherstellen
    for col in ["date", "merchant", "category", "amount"]:
        if col not in df.columns:
            df[col] = pd.NA

    # Typen bereinigen
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["merchant"] = df["merchant"].fillna("").astype(str)
    df["category"] = df["category"].fillna("Sonstiges").astype(str)
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)

    # Ungültige Datumswerte entfernen
    df = df.dropna(subset=["date"])

    # Nach Datum sortieren
    df = df.sort_values("date")
    return df


@st.cache_data
def load_incomes(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        return pd.DataFrame(columns=["date", "source", "amount"])

    df = pd.read_csv(csv_path)

    for col in ["date", "source", "amount"]:
        if col not in df.columns:
            df[col] = pd.NA

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["source"] = df["source"].fillna("").astype(str)
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)

    df = df.dropna(subset=["date"])
    df = df.sort_values("date")
    return df


def to_date_obj(v):
    if isinstance(v, pd.Timestamp):
        return v.date()
    if isinstance(v, str):
        d = pd.to_datetime(v, errors="coerce")
        return d.date() if pd.notna(d) else None
    return v


def save_expense(existing_df: pd.DataFrame, new_row: dict, csv_path: Path):
    """
    Speichert einen neuen Beleg robust.
    - Nutzt ExpenseManager, wenn Backend vorhanden ist
    - Schreibt garantiert nach csv_path (absolut)
    """
    if HAVE_BACKEND:
        manager = ExpenseManager(csv_path)

        # Bestehende Daten übernehmen
        for rec in existing_df.to_dict("records"):
            rec["date"] = to_date_obj(rec.get("date"))
            rec["amount"] = float(rec.get("amount", 0.0))
            manager.add_expense(rec)

        payload = {
            "amount": float(new_row["amount"]),
            "date": to_date_obj(new_row["date"]),
            "merchant": str(new_row["merchant"]).strip(),
            "category": (str(new_row["category"]).strip() or "Sonstiges"),
        }
        manager.add_expense(payload)

        manager.save_to_csv()

    else:
        # Fallback ohne Backend: direkt mit pandas
        df_old = load_expenses(csv_path)
        new_df = pd.DataFrame([{
            "date": pd.to_datetime(new_row["date"]),
            "merchant": str(new_row["merchant"]).strip(),
            "category": (str(new_row["category"]).strip() or "Sonstiges"),
            "amount": float(new_row["amount"])
        }])
        df_all = pd.concat([df_old, new_df], ignore_index=True)
        df_all = df_all.sort_values("date")
        df_all.to_csv(csv_path, index=False, date_format="%Y-%m-%d")


def save_income(new_row: dict, csv_path: Path):
    df_old = load_incomes(csv_path)
    new_df = pd.DataFrame([{
        "date": pd.to_datetime(new_row["date"]),
        "source": str(new_row["source"]).strip(),
        "amount": float(new_row["amount"]),
    }])
    df_all = pd.concat([df_old, new_df], ignore_index=True)
    df_all = df_all.sort_values("date")
    df_all.to_csv(csv_path, index=False, date_format="%Y-%m-%d")


def rerun_page():
    try:
        st.rerun()
    except Exception:
        st.experimental_rerun()


# -----------------------------------------------------------------------------------
# Sidebar: Ausgaben hinzufügen
# -----------------------------------------------------------------------------------
st.sidebar.header("Neuen Beleg hinzufügen")

if "parsed_data" not in st.session_state:
    st.session_state["parsed_data"] = {}
if "ocr_text" not in st.session_state:
    st.session_state["ocr_text"] = ""

with st.sidebar.expander("📸 Beleg fotografieren / hochladen (OCR)"):
    if not HAVE_OCR:
        st.warning(
            "OCR ist nicht aktiv.\n\n"
            "Installiere:\n"
            "- brew install tesseract\n"
            "- pip3 install pytesseract opencv-python pillow numpy\n"
        )
    else:
        cam = st.camera_input("Beleg fotografieren (optional)")
        up = st.file_uploader("Oder Bild hochladen (jpg/png)", type=["jpg", "jpeg", "png"])

        img_bytes = None
        if cam is not None:
            img_bytes = cam.getvalue()
        elif up is not None:
            img_bytes = up.getvalue()

        if img_bytes:
            img = Image.open(BytesIO(img_bytes)).convert("RGB")
            st.image(img, caption="Belegbild (Vorschau)", use_container_width=True)

            if st.button("OCR ausführen & Felder füllen"):
                try:
                    ocr_text = ocr_receipt_image(img)
                    st.session_state["ocr_text"] = ocr_text  # nur hier speichern

                    if HAVE_BACKEND:
                        parser = ReceiptParser()
                        try:
                            parsed = parser.parse(ocr_text)
                            st.session_state["parsed_data"] = parsed or {}
                            st.success("OCR + Parser erfolgreich: Felder wurden vorausgefüllt.")
                        except ValueError as e:
                            st.warning(f"Parser-Info: {e} – bitte Datum manuell setzen.")
                            partial = {"merchant": "", "category": "Sonstiges", "amount": 0.01, "date": date.today()}
                            import re
                            amounts = re.findall(parser.amount_pattern, ocr_text, flags=re.IGNORECASE)
                            if amounts:
                                partial["amount"] = float(amounts[-1].replace(",", "."))
                            partial["merchant"] = parser.extract_merchant(ocr_text)
                            partial["category"] = parser.extract_category(ocr_text)
                            st.session_state["parsed_data"] = partial
                    else:
                        st.warning("Backend/Parser nicht verfügbar. Bitte Felder manuell ausfüllen.")

                    rerun_page()

                except Exception as e:
                    st.error(f"OCR/Parsing Fehler: {e}")




# Parsed Daten -> Initialwerte für Inputs
pd_data = st.session_state["parsed_data"]

init_amount = float(pd_data.get("amount", 0.0)) if pd_data.get("amount") is not None else 0.0
init_date = pd_data.get("date", date.today())
if isinstance(init_date, pd.Timestamp):
    init_date = init_date.date()
init_merchant = str(pd_data.get("merchant", ""))
init_category = str(pd_data.get("category", "Sonstiges"))

# Kategorien aus vorhandenen Daten ergänzen
df_cats_src = load_expenses(EXPENSES_PATH)
existing_cats = [
    c for c in df_cats_src["category"].dropna().astype(str).tolist()
    if c.strip()
]
known_categories = sorted(set(DEFAULT_CATEGORIES) | set(existing_cats))

if init_category and init_category not in known_categories:
    known_categories.append(init_category)

# Sicherer Default
safe_amount_default = max(0.01, float(init_amount) if pd.notna(init_amount) else 0.01)

st.sidebar.subheader("Manuelle Eingabe / Korrektur")

inp_amount = st.sidebar.number_input(
    "Betrag (€)", min_value=0.01, value=safe_amount_default, step=0.01, format="%.2f",
    key="expense_amount"
)
inp_date = st.sidebar.date_input("Datum", value=init_date, key="expense_date")
inp_merchant = st.sidebar.text_input("Händler", value=init_merchant, key="expense_merchant")

cat_choice = st.sidebar.selectbox(
    "Kategorie (vorhanden)",
    options=known_categories,
    index=known_categories.index(init_category) if init_category in known_categories else 0,
    key="expense_category_choice"
)
cat_new = st.sidebar.text_input("Neue Kategorie (optional)", value="", key="expense_category_new")
final_category = cat_new.strip() if cat_new.strip() else cat_choice

if st.sidebar.button("Beleg speichern", key="save_expense"):
    if not inp_merchant.strip():
        st.sidebar.error("Bitte einen Händler angeben.")
    elif float(inp_amount) < 0.01:
        st.sidebar.error("Bitte einen Betrag ≥ 0.01 € angeben.")
    else:
        try:
            df_existing = load_expenses(EXPENSES_PATH)
            new_row = {
                "amount": float(inp_amount),
                "date": inp_date,
                "merchant": inp_merchant.strip(),
                "category": final_category,
            }
            save_expense(df_existing, new_row, EXPENSES_PATH)

            # Nach dem Speichern: Felder leeren
            st.session_state["parsed_data"] = {}
            st.session_state["ocr_text"] = ""

            # Cache leeren, damit neue Belege sichtbar sind
            load_expenses.clear()

            st.sidebar.success("Beleg gespeichert.")
            if HAVE_UTILS:
                st.sidebar.caption(
                    format_log(
                        "Beleg gespeichert",
                        "streamlit",
                        merchant=inp_merchant.strip(),
                        amount=float(inp_amount),
                        category=final_category,
                        date=inp_date,
                    )
                )

            st.balloons()
            rerun_page()
        except Exception as e:
            st.sidebar.error(f"Fehler beim Speichern: {e}")


# -----------------------------------------------------------------------------------
# Sidebar: Einkommen hinzufügen
# -----------------------------------------------------------------------------------
st.sidebar.header("Neues Einkommen hinzufügen")

inc_amount = st.sidebar.number_input(
    "Einkommen (€)", min_value=0.01, value=0.01, step=0.01, format="%.2f",
    key="income_amount"
)
inc_date = st.sidebar.date_input("Datum (Einkommen)", value=date.today(), key="income_date")
inc_source = st.sidebar.text_input("Quelle (z. B. Gehalt, Bonus)", value="", key="income_source")

if st.sidebar.button("Einkommen speichern", key="save_income"):
    if not inc_source.strip():
        st.sidebar.error("Bitte eine Quelle angeben.")
    else:
        try:
            save_income({"amount": inc_amount, "date": inc_date, "source": inc_source.strip()}, INCOMES_PATH)
            load_incomes.clear()
            st.sidebar.success("Einkommen gespeichert.")
            rerun_page()
        except Exception as e:
            st.sidebar.error(f"Fehler beim Speichern des Einkommens: {e}")


# -----------------------------------------------------------------------------------
# Dashboard Daten
# -----------------------------------------------------------------------------------
df_exp = load_expenses(EXPENSES_PATH)
df_inc = load_incomes(INCOMES_PATH)

st.subheader("Zeitraumfilter")
time_filter = st.selectbox(
    "Daten anzeigen für:",
    options=["Gesamt", "Dieses Jahr", "Dieser Monat", "Diese Woche"],
    index=0
)

today = date.today()

df_exp_filtered = df_exp.copy()
df_inc_filtered = df_inc.copy()

if time_filter == "Dieses Jahr":
    start_date = today.replace(month=1, day=1)
    df_exp_filtered = df_exp[df_exp["date"].dt.date >= start_date].copy()
    df_inc_filtered = df_inc[df_inc["date"].dt.date >= start_date].copy()
elif time_filter == "Dieser Monat":
    start_date = today.replace(day=1)
    df_exp_filtered = df_exp[df_exp["date"].dt.date >= start_date].copy()
    df_inc_filtered = df_inc[df_inc["date"].dt.date >= start_date].copy()
elif time_filter == "Diese Woche":
    start_date = today - timedelta(days=today.weekday())
    df_exp_filtered = df_exp[df_exp["date"].dt.date >= start_date].copy()
    df_inc_filtered = df_inc[df_inc["date"].dt.date >= start_date].copy()

if df_exp_filtered.empty and df_inc_filtered.empty:
    st.info("Noch keine Daten vorhanden oder keine Daten im ausgewählten Zeitraum. Füge links Belege oder Einkommen hinzu.")
else:
    # KPIs
    total_expenses = float(df_exp_filtered["amount"].sum()) if not df_exp_filtered.empty else 0.0
    total_income = float(df_inc_filtered["amount"].sum()) if not df_inc_filtered.empty else 0.0
    savings = total_income - total_expenses

    c1, c2, c3 = st.columns(3)
    c1.metric("Einkommen", f"{total_income:.2f} €")
    c2.metric("Ausgaben", f"{total_expenses:.2f} €")
    c3.metric("Ersparnisse", f"{savings:.2f} €")

    # Kategorien Donut
    st.subheader("Ausgaben nach Kategorie")
    if not df_exp_filtered.empty:
        category_totals = df_exp_filtered.groupby("category")["amount"].sum().sort_values(ascending=False)
        if category_totals.sum() > 0:
            fig1, ax1 = plt.subplots()
            ax1.pie(category_totals, labels=category_totals.index, autopct="%1.1f%%")
            centre = plt.Circle((0, 0), 0.70, fc="white")
            fig1.gca().add_artist(centre)
            st.pyplot(fig1)
        else:
            st.info("Keine Kategorie-Ausgaben im Zeitraum vorhanden.")
    else:
        st.info("Noch keine Ausgaben im Zeitraum vorhanden.")

    # Wochen-Ausgaben
    st.subheader("Ausgaben pro Woche")
    if not df_exp_filtered.empty:
        df_week = df_exp_filtered.copy()
        df_week["week"] = df_week["date"].dt.isocalendar().week
        weekly = df_week.groupby("week")["amount"].sum()
        st.bar_chart(weekly)
    else:
        st.info("Noch keine wöchentlichen Ausgaben im Zeitraum vorhanden.")

    # Cashflow
    st.subheader("Cashflow")
    daily_exp = df_exp_filtered.groupby("date")["amount"].sum() if not df_exp_filtered.empty else pd.Series(dtype=float)
    daily_inc = df_inc_filtered.groupby("date")["amount"].sum() if not df_inc_filtered.empty else pd.Series(dtype=float)

    all_dates = pd.to_datetime(sorted(set(daily_exp.index) | set(daily_inc.index)))
    cashflow_df = pd.DataFrame(index=all_dates)
    cashflow_df["income"] = daily_inc.reindex(all_dates, fill_value=0.0).values
    cashflow_df["expense"] = daily_exp.reindex(all_dates, fill_value=0.0).values

    if len(cashflow_df) > 0:
        st.line_chart(cashflow_df)
    else:
        st.info("Noch keine Cashflow-Daten im Zeitraum vorhanden.")


# -----------------------------------------------------------------------------------
# Tabellen: Belege & Einkommen (mit Bearbeiten/Löschen)
# -----------------------------------------------------------------------------------
st.subheader("Alle Belege")
if not df_exp.empty:
    df_view_exp = (
        df_exp_filtered[["date", "merchant", "category", "amount"]]
        .sort_values("date", ascending=False)
        .rename(columns={"date": "Datum", "merchant": "Händler", "category": "Kategorie", "amount": "Betrag (€)"})
    )

    edited_df_exp = st.data_editor(
        df_view_exp,
        key="data_editor_expenses",
        num_rows="dynamic",
        use_container_width=True
    )

    if st.button("Änderungen an Belegen speichern"):
        try:
            df_to_save = edited_df_exp.rename(columns={
                "Datum": "date",
                "Händler": "merchant",
                "Kategorie": "category",
                "Betrag (€)": "amount"
            })
            df_to_save["date"] = pd.to_datetime(df_to_save["date"], errors="coerce")
            df_to_save = df_to_save.dropna(subset=["date"])
            df_to_save["date"] = df_to_save["date"].dt.strftime("%Y-%m-%d")
            df_to_save["amount"] = pd.to_numeric(df_to_save["amount"], errors="coerce").fillna(0.0)

            df_to_save.to_csv(EXPENSES_PATH, index=False, date_format="%Y-%m-%d")
            load_expenses.clear()
            st.success("Änderungen an Belegen gespeichert!")
            rerun_page()
        except Exception as e:
            st.error(f"Fehler beim Speichern der Änderungen: {e}")
else:
    st.info("Noch keine Belege gespeichert.")

st.subheader("Alle Einkommen")
if not df_inc.empty:
    df_view_inc = (
        df_inc_filtered[["date", "source", "amount"]]
        .sort_values("date", ascending=False)
        .rename(columns={"date": "Datum", "source": "Quelle", "amount": "Betrag (€)"})
    )

    edited_df_inc = st.data_editor(
        df_view_inc,
        key="data_editor_incomes",
        num_rows="dynamic",
        use_container_width=True
    )

    if st.button("Änderungen an Einkommen speichern"):
        try:
            df_to_save = edited_df_inc.rename(columns={
                "Datum": "date",
                "Quelle": "source",
                "Betrag (€)": "amount"
            })
            df_to_save["date"] = pd.to_datetime(df_to_save["date"], errors="coerce")
            df_to_save = df_to_save.dropna(subset=["date"])
            df_to_save["date"] = df_to_save["date"].dt.strftime("%Y-%m-%d")
            df_to_save["amount"] = pd.to_numeric(df_to_save["amount"], errors="coerce").fillna(0.0)

            df_to_save.to_csv(INCOMES_PATH, index=False, date_format="%Y-%m-%d")
            load_incomes.clear()
            st.success("Änderungen an Einkommen gespeichert!")
            rerun_page()
        except Exception as e:
            st.error(f"Fehler beim Speichern der Änderungen: {e}")
else:
    st.info("Noch keine Einkommen gespeichert.")
