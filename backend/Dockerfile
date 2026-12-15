# Multi-stage сборка dev-image и prod-image.

# ---------------------------------------------------------------
# Сборка base-image для дальнейшей сборки dev-image и prod-image
# ---------------------------------------------------------------
FROM python:3.12-slim AS base-image

# ghcr.io/astral-sh/uv:0.13.10 - Docker-образ uv
# COPY --from=... - копирует файлы из другого образа (из-за флага --from)
# /uv - путь того, что копируется из образа
# /bin/uv - путь куда копируется в собираемый образ
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/uv

# Выключает буферизацию stdout/stderr - логи сразу идут в Docker logs
ENV PYTHONUNBUFFERED=1
# venv вне директории с кодом, чтобы в dev при мотировании хост не перекрыл своим venv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv
# Копировать файлы библиотек из кеша uv в /opt/venv, не делать ссылки из venv на кеш,
# кеш монтируется отдельным томом.
ENV UV_LINK_MODE=copy
# uv будет заранее компилировать установленные .py-файлы библиотек в байт-код (.pyc-файлы)
# во время сборки образа в /opt/venv. Без этого файлы компилируются при первом запуске. Если не будет
# прав на запись файлов, то компилировать придется при каждом запуске.
ENV UV_COMPILE_BYTECODE=1
# Запрещает uv скачивать python другой версии, будет использоваться python из базового образа.
ENV UV_PYTHON_DOWNLOADS=never
# Добавляет папку с исполняемыми файлами виртуального окружения (/opt/venv/bin) в начало
# списка PATH, чтобы команды python, uvicorn и другие запускались из venv без его ручной активации.
# Без этого без активации виртуального окружения команды бы запускались через глобальный интерпретатор,
# в нем не были бы установлены uvicorn и другие библиотеки, поэтому была бы ошибка.
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app

COPY pyproject.toml uv.lock ./

# --mount=type=cache хранит кеш uv между сборками в томе, не кладёт его в образ
# target=/root/.cache/uv -  путь внутри контейнера, куда Docker монтирует постоянный том
# uv sync --locked --no-dev - команда, выполняемая внутри контейнера,
# uv sync - читает список зависимостей и устанавливает их в виртуальное окружение
# --locked - строгая проверка по файлу uv.lock, библиотеки не обновляются и не пересчитываются
# --no-dev - не устанавливаются dev-зависимости
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev


# ----------------------------------------------
# Сборка dev-образа, строится поверх base-image
# ----------------------------------------------
FROM base-image AS dev-image

# В /opt/venv устанавливаются dev-зависимости в дополнение к базовым (без флага --no-dev)
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked


# -----------------------------------------------------
# Сборка prod-образа, строится поверх python:3.12-slim,
# копируется venv из base-image
# -----------------------------------------------------
FROM python:3.12-slim AS prod-image

# Запрещает Python создавать .pyc файлы
ENV PYTHONDONTWRITEBYTECODE=1

ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"

# Создается группа пользователей
# -r (--system) - создание системной группы
# Создается новый пользователь и добавляется в созданную группу
# -r (--system) - создание системного пользователя (не создается домашняя директория)
# -g - задает основную группу для пользователя
RUN groupadd -r groupfastapi && useradd -r -g groupfastapi userfastapi

WORKDIR /app

# venv копируется из base-image
COPY --from=base-image /opt/venv /opt/venv

COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini .

USER userfastapi

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
