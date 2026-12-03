# Я-Город (Ноябрьск)

![Flutter](https://img.shields.io/badge/Flutter-3.x-02569B?logo=flutter&logoColor=white)
![Dart](https://img.shields.io/badge/Dart-3.x-0175C2?logo=dart&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)
![Render](https://img.shields.io/badge/Hosting-Render-46E3B7?logo=render&logoColor=black)

Городское мобильное приложение и бэкенд для Ноябрьска: афиша мероприятий, городские и официальные новости, сторис, баннеры и форма отправки событий в редакцию.

---

## Возможности

* **Афиша города:** группировка событий по датам, возрастные метки, билетные бейджи с ценой, расписание сеансов и периодов, детальная карточка с картой, галереей и покупкой билетов.
* **Новости:** фильтрация по категориям (`Официальные`, `Городские`), встроенный видеоплеер, проксирование медиаконтента и переход к первоисточнику.
* **Предложить мероприятие:** форма для организаторов с выбором даты/времени, типа оплаты (`Платно`, `Бесплатно`, `Пригласительный`) и загрузкой файлов.
* **Информационные разделы:** контакты редакции, политика конфиденциальности, обработка персональных данных и условия использования.
* **Админ-панель:** встроенное управление контентом и модерация заявок на базе FastAPI.

---

## Ссылки и сервисы

| Сервис | URL | Назначение |
| :--- | :--- | :--- |
| **Production API** | `https://ya-gorod-api.onrender.com` | Базовый URL для мобильного приложения |
| **Админ-панель** | `https://ya-gorod-api.onrender.com/admin` | Управление афишей, новостями и заявками |
| **API Docs (Swagger)** | `https://ya-gorod-api.onrender.com/docs` | Интерактивная документация эндпоинтов |
| **Keep-Alive (Cron)** | `GET /api/news?limit=1` | Запрос раз в 10 мин через `cron-job.org` |

> Учётные данные админ-панели хранятся в переменных окружения Render (`Environment`) и не коммитятся в репозиторий.

---

## Архитектура

```mermaid
flowchart LR
    User([Пользователь Android]) --> App[Flutter App<br/>Я-Город]
    Admin([Редактор]) --> AdminUI[Admin Panel<br/>/admin]
    Cron[cron-job.org<br/>каждые 10 мин] -->|GET /api/news?limit=1| API

    App -->|HTTPS REST / Media Proxy| API[FastAPI + Uvicorn<br/>Render]
    AdminUI --> API
    API -->|SQL| DB[(PostgreSQL<br/>Neon)]
    API -->|Проксирование медиа| CDN[Внешние медиа / Telegram CDN]
```

---

## Стек технологий

| Слой | Технологии |
| :--- | :--- |
| **Mobile** | Flutter, Dart, `go_router`, `cached_network_image`, `video_player`, `url_launcher`, `intl`, `flutter_launcher_icons` |
| **Backend** | Python, FastAPI, Uvicorn, встроенная админ-панель (`backend/admin.py`), прокси-эндпоинт `/api/proxy` |
| **Database** | PostgreSQL (Neon) |
| **Infrastructure** | Render (Web Service), `cron-job.org` (keep-alive), GitHub Actions (CI) |

---

## Структура проекта

```text
.
├── assets/
│   └── icon/                     # Исходники иконок приложения (1024x1024)
├── backend/                      # FastAPI-сервер и встроенная админ-панель
│   └── admin.py                  # Роуты и авторизация админки
├── lib/
│   ├── core/
│   │   ├── network/              # api_client.dart (работа с API_URL)
│   │   ├── theme/                # app_theme.dart (AuroraBackground, TicketClipper, логотипы)
│   │   ├── utils/                # noyabrsk_time.dart, scroll_bus.dart
│   │   └── widgets/              # main_shell.dart (навигация, нижняя панель, меню)
│   ├── data/
│   │   ├── models/               # Модели событий, новостей, сторис и баннеров
│   │   └── repositories/         # api_repository.dart
│   ├── features/
│   │   ├── home/                 # Главный экран, баннеры, сторис, лента афиши
│   │   ├── event_detail/         # Карточка мероприятия и галерея
│   │   ├── news/                 # Лента и детальный просмотр новостей
│   │   ├── propose_event/        # Форма предложения мероприятия
│   │   ├── static_pages/         # Контакты и правовые документы
│   │   └── not_found/            # Экран 404
│   └── main.dart                 # Точка входа и маршрутизация
├── .env.example                  # Шаблон переменных окружения
├── flutter_launcher_icons.yaml   # Конфигурация генерации иконок Android
└── pubspec.yaml                  # Зависимости Flutter
```

---

## Быстрый старт

### 1. Переменные окружения

Скопируй шаблон и заполни реальные значения (файл `.env` добавлен в `.gitignore`):

```bash
cp .env.example .env
```

### 2. Локальный запуск бэкенда

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Запуск мобильного приложения (Flutter)

```bash
flutter pub get
flutter run --dart-define=API_URL=[https://ya-gorod-api.onrender.com](https://ya-gorod-api.onrender.com)
```

### 4. Сборка релизного Android APK

```bash
flutter analyze
flutter build apk --release --dart-define=API_URL=[https://ya-gorod-api.onrender.com](https://ya-gorod-api.onrender.com)
```

Готовый файл создаётся по пути:
`build/app/outputs/flutter-apk/app-release.apk`

---

## Обновление иконки приложения

После замены файлов в `assets/icon/` перегенерируй Android-ресурсы:

```bash
dart run flutter_launcher_icons
```

---

## Деплой и поддержание активности

* Бэкенд разворачивается на **Render** с переменными окружения из `.env.example`.
* На бесплатном тарифе Render и Neon переходят в спящий режим при простое. Для поддержания активности настроена задача в `cron-job.org`:
  * **Метод:** `GET`
  * **URL:** `https://ya-gorod-api.onrender.com/api/news?limit=1`
  * **Интервал:** каждые 10 минут (таймаут 30 сек)
