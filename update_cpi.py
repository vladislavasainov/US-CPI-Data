
import requests
import pandas as pd

from io import BytesIO
from pathlib import Path

# Источник данных BLS
URL = "https://download.bls.gov/pub/time.series/cu/cu.aspect"

# Директория репозитория
BASE_DIR = Path(__file__).resolve().parent

# Восемь основных компонентов CPI
components = {
    "CUUR0000SAF": "Food and Beverages",
    "CUUR0000SAH": "Housing",
    "CUUR0000SAA": "Apparel",
    "CUUR0000SAT": "Transportation",
    "CUUR0000SAM": "Medical Care",
    "CUUR0000SAR": "Recreation",
    "CUUR0000SAE": "Education and Communication",
    "CUUR0000SAG": "Other Goods and Services"
}

# Загрузка данных
print("Downloading BLS data...")

response = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=180
)

response.raise_for_status()

# Чтение данных
raw = pd.read_csv(
    BytesIO(response.content),
    sep="\t",
    dtype=str,
    low_memory=False
)

raw.columns = raw.columns.str.strip()

for col in raw.columns:
    raw[col] = raw[col].str.strip()

# Отбор ежемесячных весов
df = raw[
    raw["series_id"].isin(components)
    & raw["aspect_type"].eq("I")
    & raw["period"].str.fullmatch(
        r"M(0[1-9]|1[0-2])", na=False
    )
].copy()

df["Component"] = df["series_id"].map(components)

df["Weight"] = pd.to_numeric(
    df["value"], errors="coerce"
)

df["Date"] = pd.to_datetime(
    df["year"] + "-" + df["period"].str[1:],
    format="%Y-%m"
)

# Формирование итогового датасета
df = df[
    ["Date", "Component", "Weight"]
].sort_values(
    ["Date", "Component"]
).reset_index(drop=True)

# Проверка данных
if df.empty:
    raise ValueError("Dataset is empty")

if df["Component"].nunique() != 8:
    raise ValueError("Missing CPI components")

if df.duplicated(["Date", "Component"]).any():
    raise ValueError("Duplicate observations")

# Проверка суммы весов
totals = df.groupby("Date")["Weight"].sum(min_count=8)
complete = totals.dropna()

if complete.empty:
    raise ValueError("No complete months")

if not complete.sub(100).abs().le(0.05).all():
    raise ValueError("Invalid sum of CPI weights")

# Сохранение CSV
df.to_csv(
    BASE_DIR / "cpi_weights.csv",
    index=False,
    date_format="%Y-%m-%d"
)

print("Update completed")
print("Rows:", len(df))
print("Start:", df["Date"].min())
print("End:", df["Date"].max())
