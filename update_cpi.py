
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



# =====================================
# 8. Декомпозиция годовой инфляции
# =====================================

decomp_series = {
    "CUUR0000SACL1E": "Core goods",
    "CUUR0000SASLE": "Core services",
    "CUUR0000SAH1": "Shelter",
    "CUUR0000SAF1": "Food",
    "CUUR0000SA0E": "Energy",
    "CUUR0000SA0": "CPI"
}

contribution_records = []
cpi_records = []

# Загружаем историю с 2011 года,
# чтобы рассчитать CPI YoY за 2012 год
for start in range(2011, END_YEAR + 1, 20):

    payload = {
        "seriesid": list(decomp_series.keys()),
        "startyear": str(start),
        "endyear": str(min(start + 19, END_YEAR)),
        "registrationkey": API_KEY,
        "aspects": True
    }

    response = requests.post(
        API_URL,
        json=payload,
        timeout=120
    )

    response.raise_for_status()
    data = response.json()

    if data.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError("BLS API request failed")

    results = data["Results"]

    if isinstance(results, dict):
        results = [results]

    for result in results:

        for series in result["series"]:

            series_id = series["seriesID"]
            component = decomp_series[series_id]

            for obs in series["data"]:

                period = obs["period"]

                if period not in [
                    f"M{i:02d}" for i in range(1, 13)
                ]:
                    continue

                date = (
                    obs["year"] + "-"
                    + period[1:] + "-01"
                )

                # Общий индекс CPI
                if component == "CPI":

                    cpi_records.append({
                        "Date": date,
                        "CPI_index": obs["value"]
                    })

                    continue

                # Официальные вклады в инфляцию
                for aspect in obs.get("aspects", []):

                    name = aspect.get(
                        "name", ""
                    ).strip().lower()

                    if name in (
                        "12 month effect on all items",
                        "12-month effect on all items",
                        "wc"
                    ):

                        contribution_records.append({
                            "Date": date,
                            "Component": component,
                            "Contribution": aspect["value"]
                        })

# Обработка вкладов
decomp = pd.DataFrame(contribution_records)

if decomp.empty:
    raise ValueError("No CPI contributions received")

decomp["Date"] = pd.to_datetime(decomp["Date"])

decomp["Contribution"] = pd.to_numeric(
    decomp["Contribution"], errors="coerce"
)

decomp = decomp.pivot(
    index="Date",
    columns="Component",
    values="Contribution"
).sort_index().asfreq("MS")

# Услуги без жилищных расходов
decomp["Core services (excluding shelter)"] = (
    decomp["Core services"] - decomp["Shelter"]
)

order = [
    "Core goods",
    "Core services (excluding shelter)",
    "Shelter",
    "Food",
    "Energy"
]

decomp = decomp[order]

# Расчет фактической годовой инфляции
cpi = pd.DataFrame(cpi_records)

cpi["Date"] = pd.to_datetime(cpi["Date"])

cpi["CPI_index"] = pd.to_numeric(
    cpi["CPI_index"], errors="coerce"
)

cpi = cpi.set_index("Date").sort_index().asfreq("MS")

cpi["CPI"] = (
    cpi["CPI_index"].pct_change(
        periods=12, fill_method=None
    ) * 100
)

# Объединение данных
decomp = decomp.join(cpi[["CPI"]])

decomp["Sum_contributions"] = decomp[order].sum(
    axis=1, min_count=5
)

decomp = decomp.loc["2012-03-01":]

# Проверка полноты
if decomp[order].dropna().empty:
    raise ValueError("No complete contribution data")

# Сохранение
decomp.to_csv(
    BASE_DIR / "cpi_decomposition.csv",
    date_format="%Y-%m-%d"
)

print("CPI decomposition saved")
print(decomp.tail())


# =====================================
# 9. Декомпозиция месячной инфляции (MoM)
# =====================================

mom_series = {
    "CUSR0000SACL1E": "Core goods",
    "CUSR0000SASLE": "Core services",
    "CUSR0000SAH1": "Shelter",
    "CUSR0000SAF1": "Food",
    "CUSR0000SA0E": "Energy",
    "CUSR0000SA0": "CPI"
}

mom_records = []
cpi_mom_records = []

# Запрос данных BLS
for start in range(2011, END_YEAR + 1, 20):

    payload = {
        "seriesid": list(mom_series.keys()),
        "startyear": str(start),
        "endyear": str(min(start + 19, END_YEAR)),
        "registrationkey": API_KEY,
        "aspects": True
    }

    response = requests.post(
        API_URL,
        json=payload,
        timeout=120
    )

    response.raise_for_status()
    data = response.json()

    if data.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError("BLS API MoM request failed")

    results = data["Results"]

    if isinstance(results, dict):
        results = [results]

    for result in results:

        for series in result["series"]:

            series_id = series["seriesID"]
            component = mom_series[series_id]

            for obs in series["data"]:

                period = obs["period"]

                if period not in [
                    f"M{i:02d}" for i in range(1, 13)
                ]:
                    continue

                date = (
                    obs["year"] + "-"
                    + period[1:] + "-01"
                )

                # Общий сезонно скорректированный CPI
                if component == "CPI":

                    cpi_mom_records.append({
                        "Date": date,
                        "CPI_index": obs["value"]
                    })

                    continue

                # Официальные месячные вклады BLS
                for aspect in obs.get("aspects", []):

                    name = aspect.get(
                        "name", ""
                    ).strip().lower()

                    if name in (
                        "1 month effect on all items",
                        "1-month effect on all items",
                        "w1"
                    ):

                        mom_records.append({
                            "Date": date,
                            "Component": component,
                            "Contribution": aspect["value"]
                        })

# =====================================
# 10. Обработка месячных вкладов
# =====================================

decomp_mom = pd.DataFrame(mom_records)

if decomp_mom.empty:
    raise ValueError("No CPI MoM contributions received")

decomp_mom["Date"] = pd.to_datetime(
    decomp_mom["Date"]
)

decomp_mom["Contribution"] = pd.to_numeric(
    decomp_mom["Contribution"],
    errors="coerce"
)

decomp_mom = decomp_mom.pivot(
    index="Date",
    columns="Component",
    values="Contribution"
).sort_index().asfreq("MS")

# Услуги без учета жилья
decomp_mom["Core services (excluding shelter)"] = (
    decomp_mom["Core services"]
    - decomp_mom["Shelter"]
)

order = [
    "Core goods",
    "Core services (excluding shelter)",
    "Shelter",
    "Food",
    "Energy"
]

decomp_mom = decomp_mom[order]

# =====================================
# 11. Расчет общей месячной инфляции
# =====================================

cpi_mom = pd.DataFrame(cpi_mom_records)

cpi_mom["Date"] = pd.to_datetime(cpi_mom["Date"])

cpi_mom["CPI_index"] = pd.to_numeric(
    cpi_mom["CPI_index"],
    errors="coerce"
)

cpi_mom = (
    cpi_mom.set_index("Date")
    .sort_index()
    .asfreq("MS")
)

cpi_mom["CPI"] = (
    cpi_mom["CPI_index"].pct_change(
        periods=1,
        fill_method=None
    ) * 100
)

# Объединение данных
decomp_mom = decomp_mom.join(cpi_mom[["CPI"]])

decomp_mom["Sum_contributions"] = (
    decomp_mom[order].sum(axis=1, min_count=5)
)

decomp_mom = decomp_mom.loc["2012-03-01":]

# Проверка полноты
if decomp_mom[order + ["CPI"]].dropna().empty:
    raise ValueError("No complete MoM contribution data")

# Проверка расхождения
residual = (
    decomp_mom["CPI"]
    - decomp_mom["Sum_contributions"]
)

print("MoM residual:")
print(residual.describe())

# =====================================
# 12. Сохранение месячной декомпозиции
# =====================================

decomp_mom.to_csv(
    BASE_DIR / "cpi_decomposition_mom.csv",
    date_format="%Y-%m-%d"
)

print("CPI MoM decomposition saved")
print(decomp_mom.tail())
