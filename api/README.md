# API Service

FastAPI-based REST API and WebSocket service for CosmicPulse.

## Structure

```
api/
├── main.py              # FastAPI application entry point
├── routers/             # API route handlers
│   ├── events.py        # Event endpoints
│   ├── alerts.py        # Alert management
│   └── websocket.py     # Real-time WebSocket connections
├── models/              # Pydantic models for request/response
├── services/            # Business logic
├── dependencies.py      # FastAPI dependencies (auth, DB, etc.)
├── config.py            # Configuration management
├── requirements.txt     # Python dependencies
└── tests/               # API tests
```

## Getting Started

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Key Features

- **Event API**: CRUD operations for cosmic events
- **Real-time WebSocket**: Push notifications for new events
- **Authentication**: JWT-based user authentication
- **Filtering**: Advanced query capabilities for events
- **Rate Limiting**: Protection against abuse
- **CORS**: Configured for frontend integration

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

