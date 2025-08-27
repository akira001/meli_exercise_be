# Project Setup Guide

This document provides step-by-step instructions to set up and run the application using Python virtual environments, Poetry, Uvicorn, and code quality enforcement with pre-commit.

---

## 1. Create a Virtual Environment

Create a new Python virtual environment to isolate your project dependencies.

```sh
python3 -m venv .venv
```

---

## 2. Activate the Virtual Environment

**For Linux/macOS:**

```sh
source .venv/bin/activate
```

**For Windows:**

```sh
.venv/Scripts/activate
```

---

## 3. Install Poetry and Plugins

Install Poetry (a Python dependency manager), the export plugin, and `uv` for fast dependency installation.

```sh
pip install poetry
poetry self add poetry-plugin-export
pip install uv
```

---

## 4. Install Project Requirements

Export dependencies to a `requirements.txt` file, then install them with `uv`:

```sh
poetry export -f requirements.txt --output requirements.txt
poetry run uv pip install -r requirements.txt
```

---

## 5. Install pre-commit Hooks

To ensure code quality, install [pre-commit](https://pre-commit.com/) and set up the git hooks:

```sh
pip install pre-commit
pre-commit install
```

This will automatically run checks on your code before each commit.

---


## 6. Set Required Environment Variables

Before running the app, export the following environment variables (update values as needed):

```sh
export POSTGRES_SERVER="localhost"
export POSTGRES_PORT="5432"
export POSTGRES_USER="your_username"
export POSTGRES_PASSWORD="your_password"
export POSTGRES_DB="your_database"
export SECRET_KEY="your_secret_key"
export WRS_CLIENT_KEY="your_wrs_client_key"
export WRS_CLIENT_SECRET="your_wrs_client_secret"
export IS_SANDBOX="true"  # or "false"
```

> You can place these in a `.env` file and use a package like [`python-dotenv`](https://pypi.org/project/python-dotenv/) to load them automatically, or set them manually in your terminal before running the app.

---

## 7. Run the Application

```sh
uvicorn "src.main:app" --host "127.0.0.1" --port "8000"
```

---

## Notes

* Ensure you have Python 3.8+ installed.
* All commands are to be run from your project’s root directory.
* For any issues, check the official documentation of [Poetry](https://python-poetry.org/), [Uvicorn](https://www.uvicorn.org/), and [pre-commit](https://pre-commit.com/).

---
