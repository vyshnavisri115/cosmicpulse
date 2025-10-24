# Docker Infrastructure

Docker Compose configuration for local development environment.

## Services

### PostgreSQL
- **Port**: 5432
- **Database**: cosmicpulse
- **User**: postgres
- **Extensions**: PostGIS (spatial queries), pg_trgm (text search)

### Redis
- **Port**: 6379
- **Use cases**: Caching, pub/sub for real-time updates, task queues

### MinIO
- **API Port**: 9000
- **Console Port**: 9001
- **Use case**: S3-compatible object storage for sky maps, FITS files, etc.

## Structure

```
docker/
├── docker-compose.yml           # Main compose file
├── docker-compose.prod.yml      # Production overrides
├── postgres/
│   ├── Dockerfile               # Custom PostgreSQL image
│   └── init.sql                 # Initialization script
├── redis/
│   └── redis.conf               # Redis configuration
└── minio/
    └── config.json              # MinIO configuration
```

## Quick Start

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes all data)
docker-compose down -v
```

## Service URLs

- **PostgreSQL**: `postgresql://postgres:postgres@localhost:5432/cosmicpulse`
- **Redis**: `redis://localhost:6379`
- **MinIO API**: `http://localhost:9000`
- **MinIO Console**: `http://localhost:9001` (minioadmin/minioadmin)

## Environment Variables

Create a `.env` file in this directory:

```env
# PostgreSQL
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=cosmicpulse

# Redis
REDIS_PASSWORD=

# MinIO
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
```

## Volumes

Data persistence:
- `postgres_data`: PostgreSQL database files
- `redis_data`: Redis persistence
- `minio_data`: MinIO object storage

## Networking

All services run on the `cosmicpulse_network` bridge network, allowing inter-container communication.

## Health Checks

All services include health checks:
- PostgreSQL: `pg_isready`
- Redis: `redis-cli ping`
- MinIO: HTTP endpoint check

## Development Tips

### Connecting to PostgreSQL

```bash
# Using psql in container
docker-compose exec postgres psql -U postgres -d cosmicpulse

# Using local psql
psql postgresql://postgres:postgres@localhost:5432/cosmicpulse
```

### Connecting to Redis

```bash
# Using redis-cli in container
docker-compose exec redis redis-cli

# Test pub/sub
docker-compose exec redis redis-cli
> SUBSCRIBE events
```

### MinIO Setup

```bash
# Install MinIO client
brew install minio/stable/mc  # macOS
# or download from https://min.io/download

# Configure alias
mc alias set local http://localhost:9000 minioadmin minioadmin

# Create bucket
mc mb local/skymaps
mc mb local/fits-files

# List buckets
mc ls local
```

## Production Deployment

For production, use `docker-compose.prod.yml`:

```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

Changes in production:
- Resource limits
- Restart policies
- Secure passwords (from secrets)
- Named volumes for backups
- Monitoring integration

## Monitoring

Consider adding to production:
- Prometheus for metrics
- Grafana for dashboards
- Loki for log aggregation
- Jaeger for tracing

## Backup Strategy

```bash
# PostgreSQL backup
docker-compose exec postgres pg_dump -U postgres cosmicpulse > backup.sql

# MinIO backup
mc mirror local/skymaps /backup/minio/skymaps

# Redis backup (if persistence is enabled)
docker-compose exec redis redis-cli BGSAVE
```

