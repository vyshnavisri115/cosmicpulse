# CosmicPulse

A real-time multi-messenger astronomy event processing and notification platform. CosmicPulse ingests, processes, and serves alerts from gravitational wave events (GCN), solar activity, and other cosmic phenomena.

## 🏗️ Project Structure

```
cosmicpulse/
├── api/                 # FastAPI backend - REST API and WebSocket services
├── web/                 # Next.js frontend - User dashboard and visualization
├── ingestion/           # Live feed listeners (GCN, GW, Solar, etc.)
├── processing/          # Data processing pipelines (normalize, skymap, crossmatch, observability)
├── storage/             # Database schema, migrations, and ORM models
├── docker/              # Docker Compose configuration for Postgres/Redis/MinIO
├── notebooks/           # Jupyter notebooks for per-event analysis
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- Docker & Docker Compose
- Poetry (Python package manager)
- pnpm or npm (Node package manager)

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd cosmicpulse
   ```

2. **Start infrastructure services**
   ```bash
   cd docker
   docker-compose up -d
   ```
   This starts:
   - PostgreSQL (database)
   - Redis (caching & pub/sub)
   - MinIO (S3-compatible object storage)

3. **Set up the API backend**
   ```bash
   cd api
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

4. **Set up the frontend**
   ```bash
   cd web
   npm install
   npm run dev
   ```

5. **Start ingestion services**
   ```bash
   cd ingestion
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python gcn_listener.py
   ```

## 📦 Components

### API (`/api`)
FastAPI-based REST API providing:
- Event retrieval and filtering
- Real-time WebSocket feeds
- User authentication and preferences
- Alert management

### Web (`/web`)
Next.js dashboard featuring:
- Real-time event monitoring
- Sky map visualizations
- Event timeline and details
- User notification settings

### Ingestion (`/ingestion`)
Event stream listeners for:
- **GCN (General Coordinates Network)**: Gravitational wave and high-energy events
- **Solar events**: Flares, CMEs, geomagnetic storms
- **Custom feeds**: Extensible architecture for new sources

### Processing (`/processing`)
Data processing pipelines:
- **Normalize**: Standardize events from different sources
- **Skymap**: Process and visualize localization probability maps
- **Crossmatch**: Match events across catalogs and sources
- **Observability**: Calculate follow-up observation priorities

### Storage (`/storage`)
Database management:
- PostgreSQL schema definitions
- Alembic migrations
- SQLAlchemy ORM models
- Seed data and fixtures

### Docker (`/docker`)
Infrastructure as code:
- `docker-compose.yml`: Local development environment
- Configuration for PostgreSQL, Redis, MinIO
- Volume management and networking

### Notebooks (`/notebooks`)
Jupyter notebook templates:
- Per-event analysis workflows
- Data exploration and visualization
- Algorithm prototyping

## 🔧 Configuration

Configuration is managed through environment variables. Copy `.env.example` to `.env` and customize:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/cosmicpulse

# Redis
REDIS_URL=redis://localhost:6379

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# API
API_SECRET_KEY=your-secret-key
API_HOST=0.0.0.0
API_PORT=8000

# GCN
GCN_CLIENT_ID=your-client-id
GCN_CLIENT_SECRET=your-client-secret
```

## 🧪 Testing

```bash
# Backend tests
cd api
pytest

# Frontend tests
cd web
npm test

# Integration tests
cd tests
pytest integration/
```

## 📊 Monitoring

- **API Docs**: http://localhost:8000/docs
- **Frontend**: http://localhost:3000
- **MinIO Console**: http://localhost:9001
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🌟 Acknowledgments

- NASA GCN for real-time alerts
- LIGO/Virgo/KAGRA collaborations
- Open source astronomy community

## 📧 Contact

For questions and support, please open an issue or contact the maintainers.

