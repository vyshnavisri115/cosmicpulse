# Storage Layer

Database schema, migrations, and ORM models for CosmicPulse.

## Structure

```
storage/
├── schema.sql           # PostgreSQL schema definition
├── models.py            # SQLAlchemy ORM models
├── migrations/          # Alembic database migrations
│   ├── env.py
│   ├── versions/
│   └── alembic.ini
├── seeds/               # Seed data for development
│   ├── observatories.sql
│   └── test_events.sql
├── queries.py           # Common database queries
├── config.py            # Database configuration
├── requirements.txt
└── README.md
```

## Database Schema

### Core Tables

**events**
- Primary table for all cosmic events
- Columns: id, source, event_type, detection_time, ra, dec, error_radius, skymap_url, etc.

**alerts**
- User notifications and alert history
- Columns: id, event_id, user_id, alert_type, sent_at, status

**observations**
- Follow-up observation records
- Columns: id, event_id, observatory_id, observation_time, instrument, status

**users**
- User accounts and preferences
- Columns: id, email, preferences, created_at

**observatories**
- Observatory/telescope information
- Columns: id, name, latitude, longitude, elevation, capabilities

**crossmatch_results**
- Catalog cross-match results
- Columns: id, event_id, catalog_name, source_id, separation, probability

## Getting Started

### Initial Setup

```bash
pip install -r requirements.txt

# Initialize database
psql -U postgres -c "CREATE DATABASE cosmicpulse;"

# Run migrations
alembic upgrade head

# Load seed data
psql -U postgres -d cosmicpulse -f seeds/observatories.sql
```

### Creating Migrations

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "Add new column to events"

# Create empty migration
alembic revision -m "Custom migration"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## ORM Models

```python
from storage.models import Event, Alert, Observatory

# Create an event
event = Event(
    source="GCN",
    event_type="gravitational_wave",
    detection_time=datetime.utcnow(),
    ra=123.45,
    dec=23.45,
    error_radius=10.0
)

# Query events
recent_events = session.query(Event)\
    .filter(Event.detection_time > cutoff_time)\
    .order_by(Event.detection_time.desc())\
    .limit(10)\
    .all()
```

## Environment Variables

```env
DATABASE_URL=postgresql://user:password@localhost:5432/cosmicpulse
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_ECHO=false
```

## Indexing Strategy

Key indexes for performance:
- `events(detection_time)` - Time-based queries
- `events(event_type, detection_time)` - Filtered time queries
- `events USING GIST(ll_to_earth(dec, ra))` - Spatial queries
- `alerts(user_id, sent_at)` - User alert history
- `crossmatch_results(event_id)` - Join optimization

## Backup & Restore

```bash
# Backup
pg_dump -U postgres cosmicpulse > backup.sql

# Restore
psql -U postgres cosmicpulse < backup.sql
```

## Spatial Queries

PostgreSQL with PostGIS extension for spatial operations:

```sql
-- Find events within 10 degrees of a position
SELECT * FROM events
WHERE q3c_radial_query(ra, dec, 123.45, 23.45, 10.0);

-- Cross-match with catalog
SELECT e.*, c.name, c.distance
FROM events e
JOIN catalog c ON q3c_join(e.ra, e.dec, c.ra, c.dec, 1.0);
```

## Performance Tuning

- Use connection pooling (SQLAlchemy)
- Implement read replicas for heavy queries
- Partition events table by detection_time for large datasets
- Use materialized views for complex aggregations
- Cache frequently accessed data in Redis

