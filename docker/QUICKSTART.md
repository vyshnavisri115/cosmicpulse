# Docker Quick Start Guide

This guide will help you get the CosmicPulse infrastructure services up and running in minutes.

## 🚀 Quick Start (3 Steps)

### 1. Start All Services

```bash
cd docker
./start.sh
```

Or manually:
```bash
docker-compose up -d
```

### 2. Wait for Services to Initialize (~10 seconds)

```bash
# Check status
docker-compose ps

# Watch logs
docker-compose logs -f
```

### 3. Initialize MinIO Buckets (Optional)

```bash
./minio/init.sh
```

That's it! All services are now running.

---

## 📋 What's Running?

| Service | Port | Credentials | Purpose |
|---------|------|-------------|---------|
| **PostgreSQL** | 5432 | cosmic / cosmic | Main database |
| **Redis** | 6379 | (no auth) | Cache & pub/sub |
| **MinIO** | 9000, 9001 | cosmic / cosmic123 | Object storage |
| **PgAdmin** | 5050 | admin@cosmicpulse.local / cosmic | DB admin UI |

## 🔗 Connection Strings

```bash
# PostgreSQL
DATABASE_URL=postgresql://cosmic:cosmic@localhost:5432/cosmicpulse

# Redis
REDIS_URL=redis://localhost:6379

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=cosmic
MINIO_SECRET_KEY=cosmic123
```

## 🛠️ Common Tasks

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f postgres
docker-compose logs -f redis
docker-compose logs -f minio
```

### Restart Services
```bash
# All services
docker-compose restart

# Specific service
docker-compose restart postgres
```

### Stop Services
```bash
# Using script
./stop.sh

# Or manually (preserves data)
docker-compose down

# Stop and remove ALL data (⚠️ DESTRUCTIVE)
docker-compose down -v
```

### Access PostgreSQL

#### Using psql in container:
```bash
docker-compose exec postgres psql -U cosmic -d cosmicpulse
```

#### Using local psql:
```bash
psql postgresql://cosmic:cosmic@localhost:5432/cosmicpulse
```

#### Using PgAdmin Web Interface:
1. Open http://localhost:5050
2. Login: `admin@cosmicpulse.local` / `cosmic`
3. Add server:
   - Name: CosmicPulse
   - Host: postgres (or `host.docker.internal` if connecting from host)
   - Port: 5432
   - Database: cosmicpulse
   - Username: cosmic
   - Password: cosmic

### Access Redis

```bash
# Using redis-cli in container
docker-compose exec redis redis-cli

# Test connection
docker-compose exec redis redis-cli ping
# Should respond: PONG

# Test pub/sub
# Terminal 1:
docker-compose exec redis redis-cli
> SUBSCRIBE events

# Terminal 2:
docker-compose exec redis redis-cli
> PUBLISH events "test message"
```

### Access MinIO

#### Web Console:
1. Open http://localhost:9001
2. Login: `cosmic` / `cosmic123`
3. Browse buckets, upload files, manage access

#### Using MinIO Client (mc):

Install mc:
```bash
# macOS
brew install minio/stable/mc

# Linux
wget https://dl.min.io/client/mc/release/linux-amd64/mc
chmod +x mc
sudo mv mc /usr/local/bin/
```

Configure and use:
```bash
# Set up alias
mc alias set local http://localhost:9000 cosmic cosmic123

# List buckets
mc ls local

# Create bucket
mc mb local/my-bucket

# Upload file
mc cp file.fits local/skymaps/

# Download file
mc cp local/skymaps/file.fits ./
```

## 🗄️ Data Persistence

All data is stored in named Docker volumes:

```bash
# List volumes
docker volume ls | grep cosmicpulse

# Inspect volume
docker volume inspect cosmicpulse_postgres_data

# Backup PostgreSQL
docker-compose exec postgres pg_dump -U cosmic cosmicpulse > backup.sql

# Restore PostgreSQL
cat backup.sql | docker-compose exec -T postgres psql -U cosmic cosmicpulse

# Backup MinIO
mc mirror local/skymaps /path/to/backup/skymaps
```

## 🧹 Cleanup

### Remove stopped containers:
```bash
docker-compose down
```

### Remove containers AND volumes (⚠️ deletes all data):
```bash
docker-compose down -v
```

### Remove all CosmicPulse Docker resources:
```bash
docker-compose down -v --rmi all
docker volume prune -f
docker network prune -f
```

## 🐛 Troubleshooting

### Services won't start
```bash
# Check if ports are already in use
lsof -i :5432  # PostgreSQL
lsof -i :6379  # Redis
lsof -i :9000  # MinIO
lsof -i :5050  # PgAdmin

# Check Docker
docker info
docker-compose version
```

### PostgreSQL connection refused
```bash
# Wait for health check
docker-compose ps

# Check logs
docker-compose logs postgres

# Test connection
docker-compose exec postgres pg_isready -U cosmic
```

### MinIO not accessible
```bash
# Check if running
docker-compose ps minio

# Check logs
docker-compose logs minio

# Test health
curl http://localhost:9000/minio/health/live
```

### Reset everything
```bash
# Nuclear option: remove everything and start fresh
docker-compose down -v
docker volume prune -f
docker network prune -f
./start.sh
```

## 📊 Monitoring

### Resource Usage
```bash
# Stats for all containers
docker stats

# Specific service
docker stats cosmicpulse_postgres
```

### Check Health
```bash
# All services
docker-compose ps

# Specific service health
docker inspect --format='{{.State.Health.Status}}' cosmicpulse_postgres
```

## 🔒 Security Notes

⚠️ **These are DEVELOPMENT credentials!**

For production:
1. Change all passwords
2. Use Docker secrets or environment files
3. Enable TLS/SSL
4. Restrict network access
5. Use the production compose file:
   ```bash
   docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   ```

## 🎯 Next Steps

1. ✅ Services are running
2. 📝 Update your application's `.env` file with connection strings
3. 🗄️ Run database migrations (from `storage/` directory)
4. 🚀 Start your API service (from `api/` directory)
5. 📡 Start ingestion services (from `ingestion/` directory)
6. 🌐 Start web frontend (from `web/` directory)

## 📚 Additional Resources

- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [PostgreSQL Docker Hub](https://hub.docker.com/_/postgres)
- [Redis Docker Hub](https://hub.docker.com/_/redis)
- [MinIO Documentation](https://min.io/docs/minio/container/index.html)
- [PgAdmin Documentation](https://www.pgadmin.org/docs/)

## 💡 Tips

- Use `docker-compose logs -f` to monitor logs in real-time
- PgAdmin is optional - disable it by commenting out in docker-compose.yml
- For production, use strong passwords and enable authentication on Redis
- MinIO console is great for debugging object storage issues
- Use `docker-compose exec` to run commands inside containers

