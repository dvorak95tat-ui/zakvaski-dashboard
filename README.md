# Dairyco · Аналитика продаж заквасок (2026)

Закрытый дашборд по продажам заквасок и пищевых добавок Danisco за 2026 год.
Источник данных — `реализация 2026 Хомич по ноябрь.xlsx` (по листам-месяцам).

[![Deploy to Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/deploy?repository=https://github.com/dvorak95tat-ui/zakvaski-dashboard&branch=main&mainModule=app.py)

## Доступ

Дашборд открывается по паролю. Пароль по умолчанию задан в `app.py`
(переменная окружения/секрет `APP_PASSWORD`), его можно переопределить
в настройках Streamlit Cloud: **Settings → Secrets**:

```toml
APP_PASSWORD = "ваш-пароль"
```

## Что внутри

- KPI: выручка, объём (DCU), средняя цена, активные клиенты + динамика к прошлому месяцу.
- Помесячная динамика и пиковые значения.
- Топ-10 заквасок CHOOZIT: выручка vs количество сделок (SKU / линейки).
- Структура продаж по клиентам и продуктам, концентрация выручки (топ-3 / топ-5).
- Тёмная тема, адаптивная вёрстка.

## Локальный запуск

```bash
pip install -r requirements.txt
streamlit run app.py
```

Откройте http://localhost:8501.

## Структура проекта

```
app.py                              # приложение Streamlit
requirements.txt                    # зависимости
реализация 2026 Хомич по ноябрь.xlsx  # данные
.streamlit/config.toml              # тема и настройки сервера
README.md
```

## Публикация

1. Нажмите кнопку **Deploy to Streamlit** выше (или откройте
   [share.streamlit.io](https://share.streamlit.io) → **Create app**).
2. Репозиторий `dvorak95tat-ui/zakvaski-dashboard`, ветка `main`, файл `app.py`.
3. Поддомен: `zakvaski` → приложение будет доступно по адресу
   **https://zakvaski.streamlit.app**.
4. Пароль по умолчанию — тот, что задан владельцем. При необходимости
   переопределите его в **Settings → Secrets** (`APP_PASSWORD`).
