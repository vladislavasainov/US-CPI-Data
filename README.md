# US CPI Data

Автоматизированная выгрузка ежемесячных весов
основных компонентов индекса потребительских цен США (CPI-U).

## Источник данных

U.S. Bureau of Labor Statistics (BLS).

- Источник: https://www.bls.gov/cpi/
- API: https://api.bls.gov/publicAPI/v2/timeseries/data/
- Показатель: Relative Importance (I)
- Частота: ежемесячная
- Единица измерения: %
- Начало истории: март 2012 года
- Конечная дата: последнее доступное наблюдение

## Компоненты CPI

- Food and Beverages
- Housing
- Apparel
- Transportation
- Medical Care
- Recreation
- Education and Communication
- Other Goods and Services

## Структура репозитория

- update_cpi.py — скрипт загрузки и обработки данных.
- cpi_weights.csv — итоговый датасет.
- .github/workflows/update.yml — автоматическое обновление.
- README.md — инструкция по использованию.

## Структура датасета

| Переменная | Описание |
|---|---|
| Date | Дата наблюдения |
| Component | Компонент CPI |
| Weight | Вес компонента, % |

## Обновление данных

GitHub Actions настроен на ежедневный запуск
в 6:00 UTC (9:00 МСК).

При изменении исходных данных CSV-файл обновляется.

Для ручного запуска:

Actions → Update US CPI Data → Run workflow.

## Загрузка данных через Python

```python
import pandas as pd

url = (
    "https://raw.githubusercontent.com/"
    "vladislavasainov/US-CPI-Data/main/"
    "cpi_weights.csv"
)

df = pd.read_csv(url, parse_dates=["Date"])

display(df)
```

## Выгрузка в Excel

```python
df.to_excel("US_CPI_weights.xlsx", index=False)
```

## Проверка актуальности данных

```python
print("Последнее наблюдение:", df["Date"].max())
```

## Контроль качества

- Проверка наличия восьми компонентов CPI.
- Проверка отсутствия дубликатов.
- Проверка суммы весов.
- Контроль сохранения исторических наблюдений.

Пропущенные значения не заменяются нулями.

## Методология

https://www.bls.gov/cpi/factsheets/using-cpi-metadata-aspect-files.htm
