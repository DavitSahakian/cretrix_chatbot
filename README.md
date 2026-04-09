# Cretrix AI Chatbot

A real-time AI chat application built with Django Channels and OpenAI GPT-4o. Supports both authenticated users (with persistent history) and anonymous browser sessions (session-scoped, cleared on tab close).

## Features

- **Real-time streaming** — AI responses stream token-by-token over WebSockets
- **Authenticated users** — JWT-based login, persistent conversation history
- **Anonymous sessions** — chat without an account; history is scoped to the browser session and automatically cleared when the tab closes
- **User registration** — create an account directly from the chat UI
- **File attachments** — upload PDF, DOCX, TXT, CSV, JSON, or Python files as context for the AI
- **Multiple conversations** — create, switch between, and manage chats from the sidebar
- **System prompt** — per-conversation system instruction that shapes the AI's behavior
- **Docker Compose** — one-command local setup with PostgreSQL and Redis

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 4.2, Django REST Framework |
| Real-time | Django Channels 4, Daphne (ASGI) |
| Database | PostgreSQL 16 |
| Cache / Channel layer | Redis 7 |
| AI | OpenAI GPT-4o (`openai` SDK) |
| Auth | `djangorestframework-simplejwt` (JWT) |
| File parsing | pypdf, python-docx |
| Frontend | Vanilla JS + HTML/CSS (single-page template) |

## Project Structure

```
cretrix_chatbot/
├── chat/                   # Main application
│   ├── consumers.py        # WebSocket consumer (streaming AI responses)
│   ├── models.py           # Chat, Message, FileAttachment models
│   ├── views.py            # REST API views
│   ├── serializers.py      # DRF serializers + RegisterSerializer
│   ├── signals.py          # Cleans up anonymous chats on session expiry
│   ├── urls.py             # Chat API routes
│   ├── mixins.py           # WebSocket JWT auth mixin
│   └── utils.py            # File text extraction helpers
├── config/                 # Django project config
│   ├── settings.py
│   ├── urls.py             # Root URL conf
│   └── asgi.py             # ASGI + WebSocket routing
├── lib/
│   ├── mixins.py           # DRF auth mixins (OptionalAuthMixin, AuthenticatedAPIMixin)
│   └── extractors.py       # File content extractors
├── templates/
│   └── chat/chat.html      # Single-page chat UI
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose
- An [OpenAI API key](https://platform.openai.com/api-keys)

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/cretrix-chatbot.git
cd cretrix-chatbot
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in:

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key (generate one at [djecrety.ir](https://djecrety.ir)) |
| `DEBUG` | `True` for development, `False` for production |
| `DB_NAME` | PostgreSQL database name |
| `DB_USER` | PostgreSQL username |
| `DB_PASSWORD` | PostgreSQL password |
| `OPENAI_API_KEY` | Your OpenAI API key |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hostnames |

### 3. Start the application

```bash
docker compose up --build
```

On first boot, Docker will automatically:
1. Run database migrations
2. Clear expired sessions
3. Create a default superuser (`admin` / `admin123`)
4. Start the Daphne ASGI server

Open **http://localhost:8000** in your browser.

### 4. Log in

Use the default superuser credentials in the sidebar login form:

- **Username:** `admin`
- **Password:** `admin123`

Or click **Register** to create a new account.

## API Reference

### Auth

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/register/` | Create a new user account |
| `POST` | `/api/auth/login/` | Obtain JWT access + refresh tokens |
| `POST` | `/api/auth/refresh/` | Refresh an access token |
| `POST` | `/api/auth/logout/` | Blacklist a refresh token |

### Chat

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/chat/conversations/` | List conversations for current user/session |
| `POST` | `/api/chat/conversations/` | Create a new conversation |
| `GET` | `/api/chat/conversations/<id>/` | Get a conversation with full message history |
| `PATCH` | `/api/chat/conversations/<id>/` | Update title or system prompt |
| `DELETE` | `/api/chat/conversations/<id>/` | Deactivate a conversation |
| `GET` | `/api/chat/conversations/<id>/attachments/` | List attachments |
| `POST` | `/api/chat/conversations/<id>/attachments/` | Upload a file attachment |
| `DELETE` | `/api/chat/conversations/<id>/attachments/<att_id>/` | Remove an attachment |
| `POST` | `/api/chat/session/end/` | End anonymous session (called by browser beacon) |

### WebSocket

```
ws://localhost:8000/ws/chat/<conversation-id>/
ws://localhost:8000/ws/chat/<conversation-id>/?token=<jwt-access-token>
```

**Send:**
```json
{ "message": "Hello!" }
```

**Receive (streaming):**
```json
{ "type": "stream", "delta": "Hi" }
{ "type": "done",   "message": "Hi there! How can I help?" }
```

## Supported File Types for Attachments

| Extension | MIME type |
|---|---|
| `.pdf` | `application/pdf` |
| `.docx` | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| `.txt`, `.md`, `.csv`, `.py`, `.json` | `text/*` / `application/json` |

Maximum upload size: **10 MB**

## Development (without Docker)

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start PostgreSQL and Redis separately, then:
cp .env.example .env           # fill in DB_HOST=localhost, REDIS_URL=redis://localhost:6379
python manage.py migrate
python manage.py create_default_superuser
python manage.py runserver     # or: daphne config.asgi:application
```

## License

MIT
