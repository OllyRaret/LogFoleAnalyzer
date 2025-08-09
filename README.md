# Log File Analyzer

Скрипт для обработки JSON-логов и формирования отчёта в консоли.

## Возможности
- Поддержка одного или нескольких файлов логов (`--file file1.log file2.log`).
- Формирование отчёта `average`:
  - Список эндпоинтов.
  - Количество запросов по каждому эндпоинту.
  - Среднее время ответа.
- Фильтрация логов по дате (`--date YYYY-MM-DD`).
- Чтение логов в формате JSON (одна запись — одна строка).
- Понятные сообщения об ошибках.

## Установка
```bash
pip install -r requirements.txt
```

## Запуск

Примеры запуска:

```bash
# Отчёт по одному файлу
python main.py --file logs.log --report average

# Отчёт по нескольким файлам
python main.py --file logs1.log logs2.log --report average

# С фильтром по дате
python main.py --file logs.log --report average --date 2025-06-22
```

Пример входного файла:

```json
{"@timestamp": "2025-06-22T13:57:32+00:00", "status": 200, "url": "/api/context", "request_method": "GET", "response_time": 0.024}
```

Пример вывода:

```
+--------------+----------+-------------------+
|  Endpoint    | Requests | Avg Response Time |
+--------------+----------+-------------------+
| /api/context |    12    |       0.031       |
| /api/status  |    5     |       0.015       |
+--------------+----------+-------------------+
```
