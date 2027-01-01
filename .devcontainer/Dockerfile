FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        firefox-esr \
        fonts-dejavu-core \
        gettext \
        git \
        gnupg \
        openssh-client \
        libjpeg62-turbo-dev \
        libpq-dev \
        zlib1g-dev \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key \
        | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_24.x nodistro main" \
        > /etc/apt/sources.list.d/nodesource.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN python -m pip install --no-cache-dir pipenv==2026.10.3 wheel==0.48.0

RUN groupadd --gid 1000 vscode \
    && useradd --create-home --uid 1000 --gid 1000 --shell /bin/bash vscode \
    && install -d --owner=vscode --group=vscode \
        /workspaces/dbase/.venv \
        /workspaces/dbase/node_modules

USER vscode
WORKDIR /workspaces/dbase
