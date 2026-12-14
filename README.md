
# US CPI Data

Автоматизированная выгрузка и обработка ежемесячных
данных по индексу потребительских цен США (CPI-U).

Репозиторий предназначен для макроэкономического
анализа инфляции США и содержит:

- исторические веса компонентов CPI;
- декомпозицию годовой инфляции (YoY);
- декомпозицию месячной инфляции (MoM);
- автоматическое обновление данных.

## 1. Источник данных

U.S. Bureau of Labor Statistics (BLS).

- Источник: https://www.bls.gov/cpi/
- API: https://api.bls.gov/publicAPI/v2/timeseries/data/
- Индекс: CPI-U, U.S. City Average
- Частота наблюдений: ежемесячная
- Начало истории весов и YoY: март 2012 года
- Конец истории: последнее доступное наблюдение

## 2. Структура репозитория

| Файл | Описание |
|---|---|
| update_cpi.py | Скрипт загрузки и обработки данных |
| cpi_weights.csv | Ежемесячные веса компонентов CPI |
| cpi_decomposition.csv | Декомпозиция годовой инфляции (YoY) |
| cpi_decomposition_mom.csv | Декомпозиция месячной инфляции (MoM) |
| .github/workflows/update.yml | Автоматическое обновление |
| README.md | Документация проекта |

## 3. Описание датасетов

### 3.1. CPI Weights

Файл: `cpi_weights.csv`

Ежемесячные веса восьми основных категорий
потребительских расходов.

| Переменная | Описание |
|---|---|
| Date | Дата наблюдения |
| Component | Категория CPI |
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

Веса отражают структуру потребительской корзины.
Сумма весов восьми категорий составляет около 100%.

### 3.2. CPI Decomposition YoY

Файл: `cpi_decomposition.csv`

Декомпозиция годовой инфляции США по пяти
группам товаров и услуг.

- Период изменения цен: 12 месяцев
- Сезонная корректировка: NSA
- Источник вкладов: BLS 12-month effect on all items (WC)
- Общий индекс CPI: CUUR0000SA0

Формула общей годовой инфляции:

CPI YoY = (CPI[t] / CPI[t-12] - 1) × 100

### 3.3. CPI Decomposition MoM

Файл: `cpi_decomposition_mom.csv`

Декомпозиция месячной инфляции США по пяти
группам товаров и услуг.

- Период изменения цен: 1 месяц
- Сезонная корректировка: SA
- Источник вкладов: BLS 1-month effect on all items (W1)
- Общий индекс CPI: CUSR0000SA0

Формула общей месячной инфляции:

CPI MoM = (CPI[t] / CPI[t-1] - 1) × 100

### 3.4. Структура файлов декомпозиции

| Переменная | Описание | Ед. изм. |
|---|---|---|
| Date | Дата наблюдения | Дата |
| Core goods | Вклад товаров без продовольствия и энергии | п.п. |
| Core services (excluding shelter) | Вклад услуг без жилья и энергетических услуг | п.п. |
| Shelter | Вклад жилищных расходов | п.п. |
| Food | Вклад продовольствия | п.п. |
| Energy | Вклад энергии | п.п. |
| CPI | Общая инфляция YoY или MoM | % |
| Sum_contributions | Сумма вкладов компонентов | п.п. |

Вклад услуг без жилья рассчитывается как разность
вкладов Core services и Shelter.

## 4. Сравнение датасетов

| Характеристика | Weights | YoY | MoM |
|---|---|---|---|
| Источник | BLS | BLS | BLS |
| Частота | Месячная | Месячная | Месячная |
| Период изменения цен | — | 12 месяцев | 1 месяц |
| Сезонная корректировка | NSA | NSA | SA |
| Количество компонентов | 8 | 5 | 5 |
| Единицы измерения | % | п.п. | п.п. |
| BLS Aspect | I | WC | W1 |

NSA — Not Seasonally Adjusted.

SA — Seasonally Adjusted.

## 5. Загрузка данных через Python

Для загрузки готовых CSV-файлов API-ключ
BLS не требуется.

```python
import pandas as pd

base_url = (
    "https://raw.githubusercontent.com/"
    "vladislavasainov/US-CPI-Data/main/"
)

weights = pd.read_csv(
    base_url + "cpi_weights.csv",
    parse_dates=["Date"]
)

decomposition_yoy = pd.read_csv(
    base_url + "cpi_decomposition.csv",
    parse_dates=["Date"]
)

decomposition_mom = pd.read_csv(
    base_url + "cpi_decomposition_mom.csv",
    parse_dates=["Date"]
)
```

## 6. Подготовка данных для анализа

```python
# Веса компонентов
weights = weights.pivot(
    index="Date",
    columns="Component",
    values="Weight"
).sort_index().asfreq("MS")

# Годовая декомпозиция
decomposition_yoy = (
    decomposition_yoy
    .set_index("Date")
    .sort_index()
    .asfreq("MS")
)

# Месячная декомпозиция
decomposition_mom = (
    decomposition_mom
    .set_index("Date")
    .sort_index()
    .asfreq("MS")
)
```

## 7. Экспорт данных в Excel

```python
with pd.ExcelWriter(
    "US_CPI_Data.xlsx",
    engine="openpyxl"
) as writer:

    weights.to_excel(
        writer,
        sheet_name="Weights"
    )

    decomposition_yoy.to_excel(
        writer,
        sheet_name="Decomposition YoY"
    )

    decomposition_mom.to_excel(
        writer,
        sheet_name="Decomposition MoM"
    )
```

## 8. Проверка актуальности данных

```python
print(
    "Latest weights:",
    weights.dropna().index.max()
)

print(
    "Latest YoY:",
    decomposition_yoy.dropna().index.max()
)

print(
    "Latest MoM:",
    decomposition_mom.dropna().index.max()
)
```

## 9. Автоматическое обновление

Данные обновляются через GitHub Actions.

- Периодичность: ежедневно
- Плановое время запуска: 06:00 UTC / 09:00 МСК
- Среда выполнения: GitHub-hosted runner
- Язык: Python 3.12
- Библиотеки: pandas, requests
- API-ключ: GitHub Secret BLS_API_KEY

При изменении данных автоматически создается
новый commit с обновленными CSV-файлами.

Работа системы не зависит от состояния локального
компьютера, Jupyter Notebook или подключения к VPN.

Для ручного обновления:

Actions → Update US CPI Data → Run workflow.

## 10. Контроль качества данных

- Проверка успешности запросов BLS API.
- Проверка наличия компонентов CPI.
- Проверка отсутствия дубликатов весов.
- Проверка суммы весов.
- Контроль сохранения исторических весов.
- Проверка наличия данных по вкладам.
- Расчет суммы вкладов компонентов.

Пропущенные наблюдения не заменяются нулями.

Сумма вкладов может отличаться от фактической
инфляции вследствие особенностей методологии,
сезонной корректировки и округления.

## 11. Применение данных

- Анализ структуры потребительской корзины США.
- Декомпозиция месячной и годовой инфляции.
- Выявление основных драйверов инфляции.
- Анализ динамики базовой инфляции.
- Мониторинг денежно-кредитной политики ФРС.
- Эконометрическое моделирование.
- Прогнозирование макроэкономических показателей.
- Построение аналитических графиков и дашбордов.

## 12. Методология и документация

- BLS Consumer Price Index:
  https://www.bls.gov/cpi/

- CPI Metadata Aspect Files:
  https://www.bls.gov/cpi/factsheets/using-cpi-metadata-aspect-files.htm

- BLS Relative Importance:
  https://www.bls.gov/cpi/tables/relative-importance/

- BLS Public Data API:
  https://www.bls.gov/developers/

- BLS Raw Data:
  https://download.bls.gov/pub/time.series/cu/
