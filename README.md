# Я-Город (Ноябрьск)

![Flutter](https://img.shields.io/badge/Flutter-3.x-02569B?logo=flutter&logoColor=white)
![Dart](https://img.shields.io/badge/Dart-3.x-0175C2?logo=dart&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)
![Render](https://img.shields.io/badge/Hosting-Render-46E3B7?logo=render&logoColor=black)
![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions%20APK-2088FF?logo=githubactions&logoColor=white)
[![Release](https://img.shields.io/github/v/release/juw3x/ya-gorod?label=Android%20APK&color=3DDC84&logo=android&logoColor=white)](https://github.com/juw3x/ya-gorod/releases/latest)

Городское мобильное и веб-приложение с бэкендом для Ноябрьска: афиша мероприятий, городские и официальные новости, тематические сторис, баннеры и форма отправки событий в редакцию.

---

## Скачать приложение

Актуальная релизная сборка Android (**`Ya-Gorod.apk`**, `arm64-v8a` + `x86_64` для телефонов и эмуляторов) публикуется автоматически в разделе **[GitHub Releases](https://github.com/juw3x/ya-gorod/releases/latest)**.

---

## Возможности

* **Афиша города:** группировка событий по датам, категории мероприятий, билетные бейджи с ценой (`от ... ₽`, `Бесплатно`, `По пригласительным`), время сеансов, возрастные метки, детальная карточка с картой, галереей и покупкой билетов.
* **Тематические сторис:** 6 городских рубрик (**Глава города**, **Выходные**, **Культура**, **Спорт**, **Семья**, **Инфраструктура**) с автоматическим наполнением и дедупликацией из живых сторис и городских новостей.
* **Новости:** фильтрация по категориям (`ОФИЦИАЛЬНЫЕ`, `ГОРОДСКИЕ`), карточки в стиле glassmorphism, встроенный видеоплеер, фотослайдер и проксирование медиаконтента.
* **Предложить мероприятие:** форма по макету Figma для организаторов с выбором даты/времени, типа оплаты (`Платно`, `Бесплатно`, `Пригласительный`) и загрузкой до 10 файлов (до 20 МБ каждый).
* **Информационные разделы:** контакты редакции, политика конфиденциальности, обработка персональных данных и условия использования.
* **Админ-панель и парсер:** современный интерфейс с вкладками (**Афиша**, **Новости**, **Сторисы**, **Баннеры**, **Заявки**), редактирование афиши/новостей/сторисов, поиск, модерация заявок («Одобрить в афишу» / «Отклонить») и автоматический парсинг афиши (`rus-noyabrsk.ru`) и Telegram-каналов Ноябрьска.

---

## Ссылки и сервисы

| Сервис | URL | Назначение |
| :--- | :--- | :--- |
| **Android APK (Releases)** | [GitHub Releases](https://github.com/juw3x/ya-gorod/releases/latest) | Скачивание готового `Ya-Gorod.apk` |
| **Production API** | `https://ya-gorod-api.onrender.com` | Базовый URL для мобильного и веб-приложения |
| **Админ-панель** | `https://ya-gorod-api.onrender.com/admin` | Управление афишей, новостями и заявками |
| **API Docs (Swagger)** | `https://ya-gorod-api.onrender.com/docs` | Интерактивная документация эндпоинтов |
| **Keep-Alive (Cron)** | `.github/workflows/keep-alive.yml` | Пинг `GET /api/health` (Render + Neon DB) каждые 5 мин |

> Учётные данные админ-панели хранятся в переменных окружения Render (`Environment`) и не коммитятся в репозиторий.

---

## Архитектура

```mermaid
flowchart LR
    User([Пользователь Android / Web]) --> App[Flutter App<br/>Я-Город]
    Admin([Редактор]) --> AdminUI[Admin Panel<br/>/admin]
    Cron[GitHub Actions Cron<br/>каждые 5 мин] -->|GET /api/health| API

    App -->|HTTPS REST / Media Proxy| API[FastAPI + Uvicorn<br/>Render]
    AdminUI --> API
    API -->|SQL| DB[(PostgreSQL<br/>Neon)]
    API -->|Парсинг и прокси медиа| CDN[rus-noyabrsk.ru / Telegram CDN]
```

---

## Стек технологий

| Слой | Технологии |
| :--- | :--- |
| **Frontend (Mobile & Web)** | Flutter 3.x, Dart 3.x, `go_router`, `flutter_riverpod`, `dio`, `cached_network_image`, `video_player`, `flutter_svg`, `file_picker`, `url_launcher`, `intl` |
| **Backend** | Python 3.12, FastAPI, Uvicorn, SQLAlchemy, BeautifulSoup4, HTTPX, встроенная админ-панель (`backend/admin.py`), парсер (`backend/parser.py`) |
| **Database** | PostgreSQL (Neon) |
| **Infrastructure & CI/CD** | Render (API), GitHub Actions (анализ, тесты, кэшированная сборка Android APK, публикация в Releases, Docker-образ Web, Keep-Alive Cron) |

---

## Структура проекта

```text
ya-gorod
├── .github/
│   └── workflows/
│       ├── ci-cd.yml             # Анализ, тесты, сборка APK, Releases и Docker Web
│       └── keep-alive.yml        # Cron-пинг Render API и Neon DB каждые 5 минут
├── backend/                      # Модульный FastAPI-сервер, парсер и админ-панель
│   ├── main.py                   # Точка входа FastAPI, lifespan и middleware
│   ├── config.py                 # Переменные окружения, константы и лимиты
│   ├── database.py               # SQLAlchemy engine, сессии и миграции init_db
│   ├── models.py                 # ORM-модели БД и Pydantic-схемы
│   ├── validators.py             # Валидация входящих заявок
│   ├── media.py                  # Проксирование медиа (CORS/Telegram/rus-noyabrsk) и загрузки
│   ├── routes.py                 # REST API эндпоинты (/api/*)
│   ├── admin.py                  # Админ-панель с вкладками, редактированием и модерацией
│   ├── parser.py                 # Парсер афиши rus-noyabrsk.ru и Telegram-каналов
│   └── requirements.txt          # Python-зависимости
├── frontend/                     # Flutter-приложение (Android + Web)
│   ├── android/                  # Конфигурация Gradle и адаптивные иконки Android
│   ├── assets/                   # Иконки SVG, шрифты OpenSans, ассеты из Figma (Aurora, сторис)
│   ├── lib/
│   │   ├── core/
│   │   │   ├── network/          # api_client.dart (API_URL и прокси медиа)
│   │   │   ├── router/           # app_router.dart (go_router, вкладки и вложенные роуты)
│   │   │   ├── theme/            # app_theme.dart (AuroraBackground, TicketClipper, форматы)
│   │   │   ├── utils/            # noyabrsk_time.dart, scroll_bus.dart
│   │   │   └── widgets/          # main_shell.dart (шапка, нижнее меню, drawer)
│   │   ├── data/
│   │   │   ├── models/           # Модели событий, новостей, сторис и баннеров
│   │   │   └── repositories/     # api_repository.dart
│   │   ├── features/
│   │   │   ├── home/             # Главный экран, сторис, баннеры, лента афиши
│   │   │   ├── event_detail/     # Детальная карточка мероприятия, карта и билеты
│   │   │   ├── news/             # Лента новостей (glassmorphism) и экран статьи
│   │   │   ├── propose_event/    # Форма предложения мероприятия
│   │   │   ├── static_pages/     # Контакты и правовые документы
│   │   │   └── not_found/        # Экран 404
│   │   └── main.dart             # Точка входа
│   ├── test/                     # Unit- и widget-тесты
│   ├── web/                      # Web-манифест и иконки
│   └── pubspec.yaml              # Зависимости Flutter
├── .env.example                  # Шаблон переменных окружения
├── CONTRIBUTING.md               # Правила разработки и внесения изменений
├── docker-compose.yml            # Локальный запуск сервисов через Docker
└── README.md
```

---

## Быстрый старт

### 1. Переменные окружения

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

### 3. Быстрый просмотр приложения в браузере (Hot Restart)

```bash
cd frontend
flutter pub get
flutter run -d web-server --web-hostname=0.0.0.0 --web-port=8085 \
  --dart-define=API_URL=https://ya-gorod-api.onrender.com
```

Откройте `http://localhost:8085` в Chrome и включите мобильный режим в DevTools (`F12` -> `Ctrl+Shift+M`, `440×956`).

### 4. Сборка релизного Android APK (`arm64-v8a` + `x86_64`)

```bash
cd frontend
flutter analyze --no-fatal-infos
flutter test
flutter build apk --release --target-platform android-arm64,android-x64 \
  --dart-define=API_URL=https://ya-gorod-api.onrender.com
```

Готовый файл создаётся по пути:
`frontend/build/app/outputs/flutter-apk/app-release.apk`

---

## CI/CD и публикация релизов

* При каждом пуше в `main` GitHub Actions (`ci-cd.yml`) запускает проверку бэкенда, `flutter analyze`, `flutter test`, кэшированную сборку `Ya-Gorod.apk` и сборку Web Docker-образа.
* Чтобы автоматически выпустить новый релиз с прикреплённым `Ya-Gorod.apk` в **GitHub Releases**, достаточно запушить тег формата `vX.Y.Z`:
  ```bash
  git tag v1.0.3
  git push origin v1.0.3
  ```
* Поддержание активности бесплатного Render и базы Neon Postgres обеспечивает [keep-alive.yml](.github/workflows/keep-alive.yml) каждые 5 минут через `GET /api/health` (`SELECT 1`).

---

## Участие в разработке

Правила работы с ветками, коммитами и проверками описаны в **[CONTRIBUTING.md](CONTRIBUTING.md)**.
