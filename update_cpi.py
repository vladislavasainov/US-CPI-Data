
import os
import requests
import pandas as pd

from datetime import datetime
from pathlib import Path

# =====================================
# 1. Настройки API
# =====================================

API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

API_KEY = os.environ.get("BLS_API_KEY")

if not API_KEY:
    raise ValueError("BLS_API_KEY is missing")

BASE_DIR = Path(__file__).resolve().parent

START_YEAR = 2012
END_YEAR = datetime.now().year

# =====================================
# 2. Компоненты CPI
# =====================================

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

# =====================================
# 3. Запрос к BLS API
# =====================================

records = []
aspect_names = set()

for start in range(START_YEAR, END_YEAR + 1, 20):

    payload = {
        "seriesid": list(components.keys()),
        "startyear": str(start),
        "endyear": str(min(start + 19, END_YEAR)),
        "registrationkey": API_KEY,
        "aspects": True
    }

    print("Requesting BLS API...")

    response = requests.post(
        API_URL,
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    print("API status:", data.get("status"))

    if data.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError("BLS API request failed")

    # =====================================
    # 4. Извлечение ежемесячных весов
    # =====================================

    results = data["Results"]

    if isinstance(results, dict):
        results = [results]

    for result in results:

        for series in result["series"]:

            series_id = series["seriesID"]

            for observation in series["data"]:

                period = observation["period"]

                if period not in [
                    f"M{i:02d}" for i in range(1, 13)
                ]:
                    continue

                for aspect in observation.get("aspects", []):

                    name = aspect.get("name", "").strip()

                    aspect_names.add(name)

                    if name.lower() not in (
                        "relative importance", "i"
                    ):
                        continue

                    records.append({
                        "Date": (
                            observation["year"]
                            + "-"
                            + period[1:]
                            + "-01"
                        ),
                        "Component": components[series_id],
                        "Weight": aspect["value"]
                    })

print("Available aspects:", sorted(aspect_names))

# =====================================
# 5. Формирование датасета
# =====================================

df = pd.DataFrame(records)

if df.empty:
    raise ValueError("No CPI weights received")

df["Weight"] = pd.to_numeric(
    df["Weight"],
    errors="coerce"
)

df["Date"] = pd.to_datetime(df["Date"])

df = df.sort_values(
    ["Date", "Component"]
).reset_index(drop=True)

# =====================================
# 6. Проверка данных
# =====================================

if df["Component"].nunique() != 8:
    raise ValueError("Missing CPI components")

if df.duplicated(["Date", "Component"]).any():
    raise ValueError("Duplicate observations")

totals = df.groupby("Date")["Weight"].sum(
    min_count=8
)

complete = totals.dropna()

if complete.empty:
    raise ValueError("No complete months")

if not complete.sub(100).abs().le(0.05).all():
    raise ValueError("Invalid sum of CPI weights")

print("Incomplete months:", totals.isna().sum())

# Защита ранее сохраненных данных
output = BASE_DIR / "cpi_weights.csv"

if output.exists():

    old = pd.read_csv(output, parse_dates=["Date"])

    old_keys = set(zip(old["Date"], old["Component"]))
    new_keys = set(zip(df["Date"], df["Component"]))

    if not old_keys.issubset(new_keys):
        raise ValueError("Historical observations lost")

# =====================================
# 7. Сохранение данных
# =====================================

df.to_csv(
    output,
    index=False,
    date_format="%Y-%m-%d"
)

print("Update completed")
print("Rows:", len(df))
print("Start:", df["Date"].min())
print("End:", df["Date"].max())

print(df.tail(8))
