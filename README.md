# AI-Powered Knowledge Loss Prevention and Retrieval System

A complete Windows setup, architecture, operation, and troubleshooting guide for an AI-assisted repository knowledge assistant.

**Repository:** [JEEVAN27705/BE_PROJECT_2026_2027](https://github.com/JEEVAN27705/BE_PROJECT_2026_2027)  
**Development branch:** `dev`

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-6-3178C6?logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-000000)

## Table of Contents

- [What This Project Does](#what-this-project-does)
- [Implementation Status](#implementation-status)
- [System Architecture](#system-architecture)
- [RAG and Exact-Reference Workflow](#rag-and-exact-reference-workflow)
- [Technology Stack](#technology-stack)
- [Project Directory Structure](#project-directory-structure)
- [Ports and Default URLs](#ports-and-default-urls)
- [Prerequisites](#prerequisites)
- [First-Time Windows Setup](#first-time-windows-setup)
- [Environment Files](#environment-files)
- [PostgreSQL Setup](#postgresql-setup)
- [Database Migrations](#database-migrations)
- [Ollama and the LLM](#ollama-and-the-llm)
- [ChromaDB and Repository Indexing](#chromadb-and-repository-indexing)
- [Starting the Application](#starting-the-application)
- [Registering, Logging In, and Testing](#registering-logging-in-and-testing)
- [API Reference](#api-reference)
- [Docker Setup and Known Limitations](#docker-setup-and-known-limitations)
- [Normal Startup After Installation](#normal-startup-after-installation)
- [Stopping the Application](#stopping-the-application)
- [Troubleshooting Handbook](#troubleshooting-handbook)
- [Setup Verification Checklist](#setup-verification-checklist)
- [Screenshots](#screenshots)
- [Security Considerations](#security-considerations)
- [Limitations and Future Enhancements](#limitations-and-future-enhancements)
- [Contribution and License](#contribution-and-license)

## What This Project Does

Employees lose project context when roles, projects, or organizations change. Knowledge may exist in source code, documents, previous decisions, tickets, and individual experience, but manual handovers may not preserve it completely.

This project provides:

1. A React login and employee chat interface.
2. A PostgreSQL-backed user database.
3. JWT authentication.
4. A FastAPI backend that validates requests and calls a separate AI service.
5. A ChromaDB code index built from repository structures.
6. Semantic search through Sentence Transformers.
7. Exact source-code identifier/reference search.
8. A local Ollama/Qwen response generator.

The implemented primary feature is repository/source-code question answering. Several HR, team-lead, document, and dashboard screens exist as frontend pages, but they are not all complete database-backed workflows.

## Implementation Status

### Implemented

- bcrypt password hashing.
- User registration and login.
- JWT bearer authentication and token expiration.
- Role values in login and registration.
- JWT-protected `/api/v1/knowledge/ask`.
- React employee chat.
- Semantic code retrieval.
- Exact identifier/reference retrieval.
- Ollama response generation.
- Persistent ChromaDB collection.
- PostgreSQL/SQLAlchemy/Alembic data model.
- Dockerfiles and Docker Compose for the application services.

### Partially Implemented or UI-Only

- Employee administration UI is not backed by a complete employee-management API.
- Document upload/manage pages are frontend/UI content, not verified document-storage APIs.
- HR/team-lead dashboards contain UI or static content.
- Manager and stakeholder routes are placeholders.
- No project/task database models or routes were found.
- No GitHub webhook indexing workflow was found.
- No role-based knowledge retrieval permissions exist in the backend.

Do not describe these areas as fully implemented enterprise features.

## System Architecture

```mermaid
flowchart LR
    U[Authenticated User] --> F[React 19 and TypeScript Frontend]
    F -->|POST /api/v1/knowledge/ask<br/>Bearer JWT| B[FastAPI Main Backend]
    B -->|Validate JWT and user| PG[(PostgreSQL users)]
    B -->|POST /ask| A[FastAPI AI Service]
    A --> E[Sentence Transformers<br/>all-MiniLM-L6-v2]
    E --> C[(ChromaDB<br/>github_repository)]
    C -->|Relevant code chunks| A
    A -->|Ollama /api/generate| O[Ollama Qwen]
    O -->|Generated answer| A
    A --> B
    B --> F
```

### What Each Service Is For

| Service | Default address | Responsibility |
|---|---|---|
| React frontend | `http://localhost:5173` | Login, navigation, chat UI |
| Main FastAPI | `http://localhost:8000` | Authentication, PostgreSQL, AI proxy |
| AI service | `http://localhost:9000` | Embeddings, ChromaDB, Ollama calls |
| Ollama | `http://localhost:11434` | Local LLM server |
| PostgreSQL | `localhost:5432` | Users and future persistent application data |

## RAG and Exact-Reference Workflow

1. The user enters a question in the React chat.
2. React sends `POST /api/v1/knowledge/ask` to the backend with `Authorization: Bearer <JWT>`.
3. The backend verifies the token and loads the matching PostgreSQL user.
4. The backend calls the AI service's `POST /ask` endpoint.
5. The AI service embeds the question using `all-MiniLM-L6-v2`.
6. ChromaDB returns up to five semantically similar code chunks.
7. If the question contains an identifier, the AI service performs an exact identifier scan.
8. Reference questions use Python logic to identify occurrences. Function and variable definitions are excluded.
9. Normal questions send the retrieved repository evidence and question to Ollama.
10. Ollama generates an answer using Qwen.
11. The answer and optional source code are returned through the backend to React.

Semantic retrieval finds conceptually similar code. Exact retrieval finds complete identifier names. These are distinct retrieval strategies.

## Technology Stack

| Category | Technology | Verified purpose |
|---|---|---|
| Frontend | React 19.2.8, TypeScript 6.0.2, Vite 8.2.0 | Single-page application |
| Routing | React Router DOM 7.18.3 | Login and role navigation |
| Main backend | FastAPI 0.141.1, Uvicorn 0.52.3 | REST API |
| AI backend | FastAPI, HTTPX | ChromaDB/Ollama API |
| Database | PostgreSQL 16 | Persistent user data |
| ORM | SQLAlchemy 2.0.52 | Models and database sessions |
| Migrations | Alembic 1.19.1 | Database schema migration |
| Authentication | python-jose, passlib, bcrypt 4.0.1 | JWT and password hashing |
| Embeddings | Sentence Transformers `all-MiniLM-L6-v2` | Code/question vectors |
| Vector database | ChromaDB | Semantic retrieval |
| Code parsing | Tree-sitter language pack | Code structure extraction |
| LLM | Ollama `qwen2.5:3b` | Answer generation |
| Frontend server | Nginx Alpine | Docker frontend container |
| Containers | Docker and Docker Compose | Multi-service deployment |

## Project Directory Structure

```text
BE PROJECT/
├── .env                    # Your local secrets; do not commit
├── .env.example            # Safe setup template
├── docker-compose.yml      # PostgreSQL, backend, AI, frontend
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   └── app/
│       ├── main.py
│       ├── api/v1/auth.py
│       ├── api/v1/knowledge.py
│       ├── core/
│       ├── models/
│       ├── schemas/
│       └── services/
├── ai_service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/main.py
│   └── data/chroma_db/
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── .env
│   ├── .env.example
│   └── src/
└── model/
    ├── requirements.txt
    ├── github/
    ├── ollama/
    └── processing/
```

Commands in this guide are executed by opening **Windows PowerShell**. VS Code's integrated terminal is also PowerShell and behaves the same way.

## Ports and Default URLs

| Service | Port | URL |
|---|---:|---|
| React/Vite | 5173 | `http://localhost:5173` |
| Main backend | 8000 | `http://localhost:8000` |
| AI service | 9000 | `http://localhost:9000` |
| Ollama | 11434 | `http://localhost:11434` |
| PostgreSQL | 5432 | `localhost:5432` |

Stop or change only a conflicting service after identifying which process owns the port. Unrelated applications should not be terminated blindly.

## Prerequisites

### Minimum Recommended for a Fresh Windows Computer

- Windows 10 or Windows 11, 64-bit
- 8 GB RAM minimum
- 16 GB RAM recommended
- 10 GB free disk space for Python, Node.js, containers, and model data
- Internet access for cloning, packages, Docker images, and model downloads
- A Microsoft account is not required to run the application

CPU-only operation works, but Ollama response generation will be slower than on a GPU-equipped computer.

### Software to Install

| Software | Why |
|---|---|
| Git | Clone and update the repository |
| Python 3.12 | Backend virtual environment and Docker image |
| Python 3.11 | AI and model scripts |
| Node.js 22 with npm | React/Vite frontend |
| Docker Desktop | PostgreSQL and container deployment |
| Ollama | Local Qwen LLM |
| VS Code | Optional editor and integrated terminal |

The repository's Docker images use Python 3.12 for the backend and Python 3.11 for the AI service.

## First-Time Windows Setup

Follow these steps in order. Do not skip the verification commands.

### Step 1: Open Windows PowerShell

Press `Start`, type `PowerShell`, and open **Windows PowerShell** or **Terminal**.

From this point, commands beginning with `cd` must be run from the directory containing the project. Commands are case-insensitive for Windows paths.

### Step 2: Install Git

```powershell
winget install --id Git.Git -e
```

Close and reopen PowerShell after installation. Verify:

```powershell
git --version
```

Success looks like `git version 2.xx.x`.

If `winget` is unavailable, download Git from <https://git-scm.com/download/win>, run the installer, choose the default options, reopen PowerShell, and verify with `git --version`.

### Step 3: Install Python

Install Python 3.12:

```powershell
winget install --id Python.Python.3.12 -e
```

Install Python 3.11 for the AI/model environment:

```powershell
winget install --id Python.Python.3.11 -e
```

Close and reopen PowerShell, then verify:

```powershell
py -0p
py -3.12 --version
py -3.11 --version
```

If `py -0p` does not list Python, reopen PowerShell and verify the installer added Python to `PATH`. If it is still unavailable, repair the Python installations from **Apps > Installed apps**.

### Step 4: Install Node.js

Install Node.js 22:

```powershell
winget install --id OpenJS.NodeJS.LTS -e
```

Close and reopen PowerShell, then verify:

```powershell
node --version
npm --version
```

The Node major version should be 22 or later.

### Step 5: Install Docker Desktop

```powershell
winget install --id Docker.DockerDesktop -e
```

After installation:

1. Restart Windows if Docker Desktop requests it.
2. Open Docker Desktop from the Start menu.
3. Accept the WSL2 or recommended setup prompts if shown.
4. Wait until Docker Desktop reports **Engine running**.

Verify:

```powershell
docker --version
docker compose version
docker info
```

`docker info` must not report `Cannot connect to the Docker daemon`. If it does, open Docker Desktop and wait for the engine.

Docker Desktop is optional for native development. PostgreSQL can be run directly by Docker in the setup below.

### Step 6: Install Ollama

```powershell
winget install --id Ollama.Ollama -e
```

If the package is unavailable:

1. Open <https://ollama.com/download/windows>
2. Download and run the Windows installer.
3. Reopen PowerShell.

Verify:

```powershell
ollama --version
ollama list
```

At this stage, `ollama list` may be empty. That is expected until the model is downloaded.

### Step 7: Install VS Code, Optional but Recommended

```powershell
winget install --id Microsoft.VisualStudioCode -e
```

VS Code is optional. It provides a simple integrated terminal and easy `.env` editing.

### Step 8: Clone the Repository

Choose a parent directory such as `C:\Projects`:

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\Documents\BE_PROJECTS"
Set-Location "$HOME\Documents\BE_PROJECTS"
git clone https://github.com/JEEVAN27705/BE_PROJECT_2026_2027.git
Set-Location .\BE_PROJECT_2026_2027
```

This creates a directory named `BE_PROJECT_2026_2027`. All commands labelled **project root** must be executed inside this directory.

Verify the clone:

```powershell
git remote -v
Get-ChildItem
```

You should see `backend`, `ai_service`, `frontend`, `model`, `docker-compose.yml`, and `.env.example`.

### Step 9: Checkout the Development Branch

```powershell
git fetch origin
git switch dev
git pull origin dev
```

Verify:

```powershell
git branch --show-current
git --no-pager status
```

The branch must print `dev`. `git status` may show modifications if your local environment differs; do not commit `.env` or virtual environments.

### Step 10: Open the Correct Project Directory

For a later PowerShell session:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027"
Get-Location
```

`Get-Location` must end in `BE_PROJECT_2026_2027`.

## Environment Files

There are two relevant environment files.

### Root `.env`

The root `.env` configures the main backend and Docker Compose.

It must contain:

```dotenv
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/knowledge_db
SECRET_KEY=replace-with-your-own-long-random-value
AI_SERVICE_URL=http://localhost:9000
```

For Docker Compose, the backend connects to the `postgres` Compose service. In this case use:

```dotenv
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/knowledge_db
SECRET_KEY=replace-with-your-own-long-random-value
AI_SERVICE_URL=http://ai_service:9000
```

Create the Docker/native template:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027"
Copy-Item .env.example .env
```

Generate a secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copy the printed value into `SECRET_KEY` without quotes.

Open `.env`:

```powershell
notepad .env
```

Save with PowerShell:

```powershell
Get-Content .env
```

Expected key names are `DATABASE_URL` and `SECRET_KEY`. Do not commit `.env`.

### Frontend `.env`

The frontend is already configured to use `http://localhost:8000`. If it is missing:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\frontend"
Copy-Item .env.example .env
notepad .env
```

Use:

```dotenv
VITE_API_URL=http://localhost:8000
```

After changing this file, restart Vite. Restarting the browser alone is insufficient.

### Optional AI Environment Variables

These are read by `ai_service/app/main.py`:

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_BASE_URL` or `OLLAMA_URL` | `http://localhost:11434` | Ollama address |
| `LLM_MODEL_NAME` | `qwen2.5:3b` | Ollama model |
| `EMBEDDING_MODEL_NAME` | `all-MiniLM-L6-v2` | Embedding model |
| `CHROMA_COLLECTION_NAME` | `github_repository` | ChromaDB collection |
| `CHROMA_PATH` | Automatic | Custom ChromaDB directory |
| `OLLAMA_NUM_CTX` | `8192` | Context size |
| `OLLAMA_NUM_PREDICT` | `4096` | Maximum generated tokens |

Do not add secrets to these values.

## PostgreSQL Setup

The simplest supported setup uses PostgreSQL 16 in Docker.

### Start PostgreSQL Only

From the project root:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027"
docker compose up -d postgres
docker compose ps
```

`docker compose ps` should show `knowledge-postgres` with status `Up`.

Check logs:

```powershell
docker compose logs postgres
```

The Compose file creates:

- database: `knowledge_db`
- username: `postgres`
- password: `postgres`
- port: `5432`

Test the port:

```powershell
Test-NetConnection localhost -Port 5432
```

`TcpTestSucceeded` should be `True`.

Inside Docker, use `postgres` as the hostname. Outside Docker, use `localhost`.

### Native PostgreSQL Alternative

PostgreSQL can instead be installed manually, but Docker is recommended because the credentials and database are already defined by `docker-compose.yml`.

If you install PostgreSQL manually:

1. Install PostgreSQL 16.
2. Run `pgAdmin` or `psql`.
3. Create a database named `knowledge_db`.
4. Set `DATABASE_URL=postgresql://<user>:<password>@localhost:5432/knowledge_db`.
5. Replace `<user>` and `<password>` with the actual PostgreSQL account.

Example format:

```dotenv
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/knowledge_db
```

Do not put `< >` symbols in the final value.

## Python Virtual Environments

Virtual environments isolate dependencies. Create one for the backend and one for the AI service.

### Create the Backend Environment

From the project root:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\backend"
py -3.12 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Successful activation prefixes the terminal prompt with `(venv)`.

Verify the backend packages:

```powershell
python -c "import fastapi, sqlalchemy, sqlalchemy.orm, jose, passlib; print('Backend imports OK')"
```

Return to the project root:

```powershell
Set-Location ..
Set-Location ..
```

### Create the AI-Service Environment

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\ai_service"
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import fastapi, chromadb, sentence_transformers, httpx; print('AI imports OK')"
```

The first embedding-model use may download several hundred MB. Internet access is required for that initial download.

## Frontend Dependencies

The repository does not include `frontend/package-lock.json`. Therefore use `npm install`, not `npm ci`, for native setup.

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\frontend"
npm install
npm run build
npm run lint
```

`npm run build` should create `frontend/dist`. `npm run lint` may report pre-existing UI lint issues; it is separate from whether Vite starts.

## Database Migrations

From the backend directory:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\backend"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/knowledge_db"
$env:SECRET_KEY="replace-with-the-same-random-secret-used-in-.env"
python -m alembic upgrade head
python -m alembic current
```

`upgrade head` creates the `users` table and adds `role`.

`alembic current` should print the revision `b20da7bcfeba` with no error.

The Docker backend image currently copies `backend/app` but not `backend/alembic` or `alembic.ini`. For Docker-only startup, run migrations natively once using the command above before starting the backend container.

## Ollama and the LLM

Start Ollama if it is not already running:

```powershell
Start-Process ollama
```

Verify:

```powershell
ollama list
curl.exe http://localhost:11434/api/tags
```

Download the configured model:

```powershell
ollama pull qwen2.5:3b
ollama list
```

Test it:

```powershell
ollama run qwen2.5:3b "Reply with OK"
```

Type `/bye` to exit interactive mode.

The AI service also supports `LLM_MODEL_NAME` and can attempt to pull another configured model automatically.

Do not use Docker for Ollama unless you add it to Compose; the existing Compose file expects Ollama on the Windows host.

## ChromaDB and Repository Indexing

### Use Existing Indexed Data

The repository already contains:

- `ai_service/data/chroma_db/chroma.sqlite3`
- `model/processing/chroma_db/chroma.sqlite3`

Start the AI service and open `http://localhost:9000/health`. If `chroma_records` is greater than zero, no reindexing is required.

### Rebuild the Index

The current model scripts target `model/repositories/2048-Game`.

Create a model environment:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\model"
py -3.11 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install tree-sitter-language-pack
```

Run all four stages:

```powershell
python processing\semantic_extractor.py
python processing\chunk_builder.py
python processing\embedding_generator.py
python processing\chroma_store.py
```

Expected final output includes `Storage completed successfully!` and the stored record count.

The rebuilt database is written to `model/processing/chroma_db`. To serve it through the AI service, set:

```powershell
$env:CHROMA_PATH="$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\model\processing\chroma_db"
```

Without `CHROMA_PATH`, the AI service prefers `ai_service/data/chroma_db`.

## Starting the Application

Use four terminals for native startup.

### Terminal 1: PostgreSQL

Docker method:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027"
docker compose up -d postgres
docker compose ps postgres
```

Do not stop this terminal or container; it is the database process.

### Terminal 2: Ollama

Ollama Desktop normally runs automatically. Verify:

```powershell
curl.exe http://localhost:11434/api/tags
```

If it fails, open Ollama from the Start menu and repeat the command.

### Terminal 3: Main Backend

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\backend"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/knowledge_db"
$env:SECRET_KEY="replace-with-the-same-random-secret"
$env:AI_SERVICE_URL="http://localhost:9000"
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Keep this terminal open.

Successful output includes `Uvicorn running on http://0.0.0.0:8000` and no database/JWT startup error.

Verify:

```powershell
curl.exe http://localhost:8000/
```

Open Swagger:

- <http://localhost:8000/docs>
- <http://localhost:8000/redoc>

### Terminal 4: AI Service

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\ai_service"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
$env:OLLAMA_BASE_URL="http://localhost:11434"
$env:LLM_MODEL_NAME="qwen2.5:3b"
$env:EMBEDDING_MODEL_NAME="all-MiniLM-L6-v2"
$env:CHROMA_COLLECTION_NAME="github_repository"
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 9000
```

Keep this terminal open.

Verify:

```powershell
curl.exe http://localhost:9000/
curl.exe http://localhost:9000/health
```

The health JSON should show `status: healthy` and a nonnegative `chroma_records` value.

### Terminal 5: React Frontend

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\frontend"
npm run dev
```

Keep this terminal open. Vite will print a local address, normally `http://localhost:5173`.

Open:

- <http://localhost:5173>

Do not close the backend, AI, Ollama, or database processes while using the application.

## Registering, Logging In, and Testing

### Register

1. Open `http://localhost:8000/docs`.
2. Expand `POST /api/v1/auth/register`.
3. Select **Try it out**.
4. Enter:

```json
{
  "name": "Local Test Employee",
  "email": "employee@example.com",
  "password": "replace-with-a-test-password",
  "role": "employee"
}
```

5. Select **Execute**.
6. Expected status: `201`.

Registration also works in PowerShell:

```powershell
$body = @{
    name = "Local Test Employee"
    email = "employee@example.com"
    password = "replace-with-a-test-password"
    role = "employee"
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/v1/auth/register" -ContentType "application/json" -Body $body
```

### Login

Use the frontend login page or Swagger `POST /api/v1/auth/login`:

```json
{
  "email": "employee@example.com",
  "password": "replace-with-a-test-password",
  "role": "employee"
}
```

Expected status: `200` and a JSON object containing `access_token` and `token_type`.

PowerShell login test:

```powershell
$body = @{
    email = "employee@example.com"
    password = "replace-with-a-test-password"
    role = "employee"
} | ConvertTo-Json

$login = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/v1/auth/login" -ContentType "application/json" -Body $body
$login
```

### Test the Chatbot

In Swagger, open `POST /api/v1/knowledge/ask`, authorize with the JWT, and submit:

```json
{
  "question": "Where is startNewGame() used?"
}
```

PowerShell test:

```powershell
$headers = @{ Authorization = "Bearer $($login.access_token)" }
$body = @{ question = "Where is startNewGame() used?" } | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/v1/knowledge/ask" -Headers $headers -ContentType "application/json" -Body $body
```

The answer may show repository evidence or “context not available.” The latter means the collection does not contain matching evidence or is empty.

### Frontend Modules

The following routes exist:

- `/login`
- `/employee`
- `/hr/dashboard`
- `/hr/create-credentials`
- `/hr/manage-credentials`
- `/team-lead/dashboard`
- `/documents/upload`
- `/documents/manage`
- `/manager` placeholder
- `/stakeholder` placeholder

Only employee chat and authentication should be treated as verified end-to-end features.

## API Reference

### Main Backend

| Method | Path | Authentication | Purpose |
|---|---|---|---|
| `GET` | `/` | None | Backend status |
| `POST` | `/api/v1/auth/register` | None | Create a user |
| `POST` | `/api/v1/auth/login` | None | Return JWT |
| `POST` | `/api/v1/knowledge/ask` | Bearer JWT | Repository question |

Allowed role values are strings: `hr`, `team_lead`, `employee`, `manager`, or `stakeholder`. The login role must match the registered role.

### AI Service

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Service status |
| `GET` | `/health` | ChromaDB and Ollama configuration |
| `POST` | `/ask` | Retrieve code and generate answer |

AI request:

```json
{
  "question": "Explain the App component"
}
```

## Docker Setup and Known Limitations

### Docker-Based Startup Attempt

From the project root:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027"
Copy-Item .env.example .env
notepad .env
```

Set `.env` to:

```dotenv
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/knowledge_db
SECRET_KEY=replace-with-your-own-long-random-secret
```

Then:

```powershell
docker compose up --build
```

Ollama must run on the Windows host. Docker Compose maps the AI service to `http://host.docker.internal:11434`.

Current Docker limitations:

- The backend Docker image does not copy Alembic migration files, so run migrations natively first.
- The frontend Docker build uses `npm ci`, but `frontend/package-lock.json` is not currently present.
- Ollama is not configured as a Compose service.
- Docker is not the quickest fresh setup because native migration and Ollama setup are still required.

If Docker reports that `package-lock.json` is missing, create the lock only after reviewing and restoring dependencies:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\frontend"
npm install
npm run build
```

Do not commit a lock file without confirming the dependency versions and Docker build.

## Normal Startup After Installation

After dependencies and the database have already been installed:

1. Open Docker Desktop.
2. Open Ollama.
3. Start PostgreSQL:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027"
docker compose up -d postgres
```

4. Open Terminal 1 and start the backend:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\backend"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/knowledge_db"
$env:SECRET_KEY="replace-with-the-same-random-secret"
$env:AI_SERVICE_URL="http://localhost:9000"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

5. Open Terminal 2 and start AI:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\ai_service"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
$env:OLLAMA_BASE_URL="http://localhost:11434"
$env:LLM_MODEL_NAME="qwen2.5:3b"
$env:EMBEDDING_MODEL_NAME="all-MiniLM-L6-v2"
python -m uvicorn app.main:app --host 0.0.0.0 --port 9000
```

6. Open Terminal 3 and start frontend:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\frontend"
npm run dev
```

7. Open `http://localhost:5173`.

You do not need to reinstall packages, run migrations, download the model, or rebuild ChromaDB during normal startup unless dependencies or data changed.

## Stopping the Application

In each native terminal:

```powershell
Ctrl+C
```

Stop PostgreSQL containers without deleting data:

```powershell
docker compose stop postgres
```

Restart it:

```powershell
docker compose start postgres
```

Remove containers without deleting the database volume:

```powershell
docker compose down
```

Delete PostgreSQL data only if an intentional reset is required:

```powershell
docker compose down -v
```

The `-v` option is destructive.

## Troubleshooting Handbook

### Git `git clone` Fails

Verify DNS and internet:

```powershell
Test-NetConnection github.com -Port 443
git ls-remote https://github.com/JEEVAN27705/BE_PROJECT_2026_2027.git
```

If authentication prompts appear, use the GitHub sign-in flow or clone over HTTPS. Do not place a personal access token in `.env`.

### Python is Not Recognized

```powershell
py -0p
py -3.12 --version
py -3.11 --version
```

Close and reopen PowerShell after installing Python. Repair Python from **Settings > Apps > Installed apps** if the launcher is missing.

### Virtual Environment Activation Is Blocked

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

If the folder is `ai_service`, use:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Pip Installation Fails

Diagnose:

```powershell
python --version
python -m pip --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Confirm the terminal is in the correct directory and the virtual environment prompt is visible.

For package build failures, confirm Python is 64-bit and supported by the package. Do not use Python 3.14 for this project.

### npm Installation Fails

```powershell
node --version
npm --version
npm cache verify
npm install
```

If an old `node_modules` directory is problematic:

```powershell
Remove-Item -Recurse -Force node_modules
npm install
```

Do not delete project source files. This only removes dependencies.

### Docker Will Not Start

```powershell
docker version
docker info
docker compose version
```

Open Docker Desktop and wait for **Engine running**. Restart Docker Desktop or Windows if WSL2 setup is incomplete. Docker Desktop may require BIOS virtualization and WSL2.

### Port 5432 Is Occupied

Identify the listener:

```powershell
Get-NetTCPConnection -LocalPort 5432 -State Listen |
    Select-Object LocalAddress, OwningProcess
Get-CimInstance Win32_Process -Filter "ProcessId = 1234" |
    Select-Object ProcessId, Name, ExecutablePath
```

Replace `1234` with the `OwningProcess` value.

Do not terminate it until you identify it. If it is an existing PostgreSQL instance, use native PostgreSQL or change the Docker host port. The backend URL must match the selected port.

To move Docker PostgreSQL to another host port, change `ports` from `"5432:5432"` to `"5433:5432"` and use `localhost:5433` in native `DATABASE_URL`. This requires editing `docker-compose.yml`.

### Port 8000, 9000, or 5173 Is Occupied

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
Get-NetTCPConnection -LocalPort 9000 -State Listen
Get-NetTCPConnection -LocalPort 5173 -State Listen
```

Identify each process:

```powershell
Get-CimInstance Win32_Process -Filter "ProcessId = 1234" |
    Select-Object ProcessId, Name, ExecutablePath
```

Stop only the confirmed project process or configure a supported alternative port:

- backend: change Uvicorn `--port` and frontend `VITE_API_URL`
- AI: change Uvicorn `--port` and backend `AI_SERVICE_URL`
- Vite: change `npm run dev -- --port 5174` and frontend CORS configuration if needed

Do not change ports unless you update every dependent URL.

### PostgreSQL Connection Refused

```powershell
docker compose ps postgres
docker compose logs postgres
Test-NetConnection localhost -Port 5432
```

Verify the native URL uses `localhost`, while a container URL uses `postgres`.

Confirm the database URL:

```powershell
$env:DATABASE_URL
```

No password should be printed in shared screenshots or logs.

### Database Migration Fails

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\backend"
.\venv\Scripts\Activate.ps1
$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/knowledge_db"
python -m alembic upgrade head
python -m alembic current
```

Confirm PostgreSQL is running and the password matches.

### Backend Starts but JWT Requests Fail

Confirm the backend has `SECRET_KEY` set:

```powershell
$env:SECRET_KEY
```

Do not expose the value in screenshots. Restart the backend after changing the secret.

### Backend Cannot Reach AI Service

```powershell
Test-NetConnection localhost -Port 9000
curl.exe http://localhost:9000/health
```

Set native backend `AI_SERVICE_URL=http://localhost:9000`. Set Docker backend `AI_SERVICE_URL=http://ai_service:9000`.

### CORS Error in Browser

Check backend CORS configuration. It allows `http://localhost:5173`, `http://127.0.0.1:5173`, and configured Vercel domains.

If Vite starts on another port, open it on 5173 or add the exact origin in `backend/app/main.py`. Restart the backend after source changes.

### Ollama Returns Connection Refused

```powershell
curl.exe http://localhost:11434/api/tags
ollama list
ollama ps
```

Open Ollama Desktop, or run:

```powershell
Start-Process ollama
```

For Docker, use `OLLAMA_BASE_URL=http://host.docker.internal:11434`.

### Ollama Model Is Missing

```powershell
ollama pull qwen2.5:3b
ollama list
```

If the model download fails, verify internet access and free disk space.

### AI Health Reports No Chroma Records

```powershell
curl.exe http://localhost:9000/health
Get-ChildItem "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\ai_service\data\chroma_db"
Get-ChildItem "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\model\processing\chroma_db"
```

If neither database has records, run the model indexing pipeline described earlier.

### Embedding Model Download Fails

Verify internet access and disk space, then restart the AI service. The model `all-MiniLM-L6-v2` is downloaded on first use unless already cached.

### FastAPI or AI Import Error

Confirm the correct virtual environment is active and dependency:

```powershell
python --version
python -m pip show fastapi sentence-transformers chromadb
python -c "import fastapi, chromadb, sentence_transformers; print('Imports OK')"
```

Reactivate the environment and reinstall requirements if imports fail.

### Frontend Cannot Reach Backend

Verify `frontend/.env`:

```dotenv
VITE_API_URL=http://localhost:8000
```

Then:

```powershell
curl.exe http://localhost:8000/
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\frontend"
npm run dev
```

Restart Vite after changing `VITE_API_URL`.

### Docker Frontend Build Fails on `npm ci`

The repository does not currently include `frontend/package-lock.json`.

For native startup, use `npm install`. For Docker, this limitation must be resolved by generating and committing a lock file or changing the Dockerfile to use `npm install`; do not assume Docker build currently succeeds until that change is made and the build is verified.

### Docker Backend Does Not Apply Migrations

Run migrations natively:

```powershell
Set-Location "$HOME\Documents\BE_PROJECTS\BE_PROJECT_2026_2027\backend"
.\venv\Scripts\Activate.ps1
$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/knowledge_db"
python -m alembic upgrade head
```

Then start the backend container or native backend.

## Setup Verification Checklist

Complete each item only after verification succeeds.

- [ ] Git installed: `git --version`
- [ ] Repository cloned
- [ ] Project root found
- [ ] `git branch --show-current` prints `dev`
- [ ] Python 3.12 installed
- [ ] Python 3.11 installed
- [ ] Node.js 22+ and npm installed
- [ ] Docker Desktop reports engine running
- [ ] Ollama installed and `ollama list` works
- [ ] Root `.env` exists with `DATABASE_URL` and `SECRET_KEY`
- [ ] Frontend `.env` exists with `VITE_API_URL=http://localhost:8000`
- [ ] PostgreSQL container is `Up`
- [ ] `Test-NetConnection localhost -Port 5432` returns `TcpTestSucceeded True`
- [ ] Backend virtual environment activates
- [ ] Backend imports succeed
- [ ] AI virtual environment activates
- [ ] AI imports succeed
- [ ] Frontend dependencies install
- [ ] Alembic migration applies
- [ ] `python -m alembic current` prints the latest migration
- [ ] Ollama model `qwen2.5:3b` appears in `ollama list`
- [ ] Backend Swagger loads at `/docs`
- [ ] AI `/health` reports the collection and records
- [ ] Frontend loads at `http://localhost:5173`
- [ ] User registration returns `201`
- [ ] Login returns `access_token`
- [ ] Chat request with bearer token returns an answer or documented no-context result
- [ ] Employee chat route works
- [ ] Known partial HR/document/team-lead pages are identified as UI-only where applicable

Do not mark Docker Compose as fully verified until the frontend lock-file limitation is resolved and a complete container build succeeds.

## Screenshots

No verified application screenshots or screenshot directory were found.

Add real screenshots later under `docs/screenshots/`:

```markdown
![Login page](docs/screenshots/login.png)
```

Do not publish screenshots containing employee data or credentials.

## Security Considerations

Implemented:

- bcrypt password hashing.
- JWT bearer authentication.
- 60-minute access-token expiration.
- Password and role verification.
- CORS allowlist for local frontend and configured Vercel domains.
- Local Ollama model processing.
- Environment variables for database and JWT secrets.

Not yet implemented:

- Role/project-based knowledge authorization.
- Safe startup rejection for missing `SECRET_KEY`.
- Refresh tokens or token revocation.
- Login throttling and account lockout.
- Audit logging.
- Production secret manager integration.
- HTTPS by default.
- Restricted source-code tenant/organization permissions.

The project is suitable for local academic/development use, not as an enterprise-secure deployment without further hardening.

## Limitations and Future Enhancements

- No complete project/task database workflow.
- No complete employee-management API.
- No document indexing API.
- Frontend role navigation is not backend authorization.
- Indexing currently targets `model/repositories/2048-Game`.
- No RAG accuracy evaluation suite.
- No answer-citation or conversation-history model.
- No GitHub webhook automation.
- No audit logging or retrieval monitoring.
- Docker migration and frontend lock-file issues remain.

Future work could add role-based retrieval, GitHub webhooks, Jira integration, complete document/project/task APIs, knowledge graphs, reranking, RAG evaluation, and scalable deployment.

## Contribution and License

No `LICENSE` or `COPYING` file was found. The repository does not specify a public software license.

Before contributing:

1. Branch from `dev`.
2. Keep changes focused.
3. Run relevant build, lint, migration, or startup checks.
4. Never commit `.env`, virtual environments, `node_modules`, credentials, or generated model caches.
5. Open a pull request targeting `dev`.
