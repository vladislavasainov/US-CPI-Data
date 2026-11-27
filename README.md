
# US CPI Data

Автоматизированная выгрузка ежемесячных данных
по индексу потребительских цен США (CPI-U).

Репозиторий содержит исторические веса компонентов
ИПЦ и их вклады в годовую инфляцию.

## 1. Источник данных

U.S. Bureau of Labor Statistics (BLS).

- Источник: https://www.bls.gov/cpi/
- API: https://api.bls.gov/publicAPI/v2/timeseries/data/
- Индекс: CPI-U, U.S. City Average
- Сезонная корректировка: NSA
- Частота: ежемесячная
- Начало истории: март 2012 года
- Конец истории: последнее доступное наблюдение

## 2. Структура репозитория

| Файл | Описание |
|---|---|
| update_cpi.py | Скрипт загрузки и обработки данных |
| cpi_weights.csv | Ежемесячные веса компонентов CPI |
| cpi_decomposition.csv | Декомпозиция годовой инфляции |
| .github/workflows/update.yml | Автоматическое обновление |
| README.md | Инструкция по использованию |

## 3. Описание датасетов

### 3.1. cpi_weights.csv

Ежемесячные веса восьми основных компонентов CPI.

| Переменная | Описание |
|---|---|
| Date | Дата наблюдения |
| Component | Компонент CPI |
| Weight | Вес компонента, % |

Компоненты:

- Food and Beverages
- Housing
- Apparel
- Transportation
- Medical Care
- Recreation
- Education and Communication
- Other Goods and Services

Источник: BLS Relative Importance (aspect I).

### 3.2. cpi_decomposition.csv

Декомпозиция годовой инфляции США
по пяти непересекающимся группам.

| Переменная | Описание | Ед. изм. |
|---|---|---|
| Date | Дата наблюдения | Дата |
| Core goods | Товары без продовольствия и энергии | п.п. |
| Core services (excluding shelter) | Услуги без жилья и энергетических услуг | п.п. |
| Shelter | Жилищные расходы | п.п. |
| Food | Продовольствие | п.п. |
| Energy | Энергия | п.п. |
| CPI | Фактическая годовая инфляция | % |
| Sum_contributions | Сумма вкладов компонентов | п.п. |

Источник: BLS 12-month effect on all items (aspect WC).

Вклад услуг без жилья рассчитывается как разность
вкладов Core services и Shelter.

Фактический CPI YoY рассчитывается на основе
общего индекса потребительских цен за 12 месяцев.

## 4. Загрузка данных через Python

```python
import pandas as pd

BASE_URL = (
    "https://raw.githubusercontent.com/"
    "vladislavasainov/US-CPI-Data/main/"
)

weights = pd.read_csv(
    BASE_URL + "cpi_weights.csv",
    parse_dates=["Date"]
)

decomposition = pd.read_csv(
    BASE_URL + "cpi_decomposition.csv",
    parse_dates=["Date"]
)

display(weights.tail())
display(decomposition.tail())
```

Для загрузки готовых данных API-ключ BLS
не требуется.

## 5. Выгрузка данных в Excel

```python
with pd.ExcelWriter(
    "US_CPI_Data.xlsx",
    engine="openpyxl"
) as writer:

    weights.to_excel(
        writer,
        sheet_name="Weights",
        index=False
    )

    decomposition.to_excel(
        writer,
        sheet_name="Decomposition",
        index=False
    )
```

## 6. Проверка актуальности данных

```python
print(
    "Latest weights:",
    weights["Date"].max()
)

print(
    "Latest decomposition:",
    decomposition["Date"].max()
)
```

## 7. Автоматическое обновление

Данные обновляются через GitHub Actions.

- Периодичность: ежедневно
- Время запуска: 06:00 UTC / 09:00 МСК
- Среда выполнения: GitHub-hosted runner
- Язык: Python 3.12
- Библиотеки: pandas, requests

При изменении данных автоматически создается
новый commit с обновленными CSV-файлами.

Работа системы не зависит от состояния
локального компьютера или VPN.

Для ручного обновления:

Actions → Update US CPI Data → Run workflow.

Статус выполнения и ошибки доступны
во вкладке Actions.

## 8. Контроль качества данных

- Проверка наличия восьми компонентов CPI.
- Проверка отсутствия дубликатов весов.
- Проверка суммы весов компонентов.
- Контроль сохранения исторических весов.
- Проверка наличия данных по вкладам.

Пропущенные наблюдения не заменяются нулями.

Сумма вкладов может отличаться от фактической
годовой инфляции вследствие особенностей
методологии расчета и округления.

При ошибке выполнения скрипта ранее опубликованные
CSV-файлы остаются доступными.

## 9. Методология и документация

- BLS CPI:
  https://www.bls.gov/cpi/

- CPI Metadata Aspect Files:
  https://www.bls.gov/cpi/factsheets/using-cpi-metadata-aspect-files.htm

- BLS Relative Importance:
  https://www.bls.gov/cpi/tables/relative-importance/

- BLS API:
  https://www.bls.gov/developers/
