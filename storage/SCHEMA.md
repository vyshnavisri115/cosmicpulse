# CosmicPulse Database Schema

Comprehensive PostgreSQL schema for multi-messenger astronomy event processing.

## 📋 Tables

### `alerts`
Core table storing cosmic event alerts from various streams.

**Columns:**
- `id` (UUID) - Primary key
- `stream` (TEXT) - Source stream: LIGO, Fermi, GOES, etc.
- `received_at` (TIMESTAMPTZ) - When alert was received
- `event_time` (TIMESTAMPTZ) - When cosmic event occurred
- `ra` (DOUBLE PRECISION) - Right Ascension (degrees, J2000)
- `dec` (DOUBLE PRECISION) - Declination (degrees, J2000)
- `energy` (DOUBLE PRECISION) - Event energy (units vary by stream)
- `p_area_sqdeg` (DOUBLE PRECISION) - 90% probability area (sq degrees)
- `revision` (INT) - Alert revision number (0 = initial)
- `status` (TEXT) - Alert status: active, retracted, superseded
- `raw` (JSONB) - Complete original alert data
- `created_at`, `updated_at` (TIMESTAMPTZ) - Timestamps

**Indexes:**
- `idx_alerts_received_at` - Descending on received_at
- `idx_alerts_event_time` - Descending on event_time
- `idx_alerts_stream` - On stream
- `idx_alerts_status` - On status
- `idx_alerts_stream_event_time` - Composite (stream, event_time)
- `idx_alerts_coordinates` - On (ra, dec) where not null
- `idx_alerts_raw_gin` - GIN index on raw JSONB

### `artifacts`
Data products associated with alerts (skymaps, spectra, plots, etc.)

**Columns:**
- `id` (UUID) - Primary key
- `alert_id` (UUID) - Foreign key to alerts
- `type` (TEXT) - Artifact type: skymap, spectrum, lightcurve, plot, fits
- `uri` (TEXT) - Storage location (minio://, s3://, https://)
- `meta` (JSONB) - Artifact metadata (format, size, checksums)
- `created_at` (TIMESTAMPTZ)

**Indexes:**
- `idx_artifacts_alert_id` - On alert_id
- `idx_artifacts_type` - On type
- `idx_artifacts_created_at` - Descending

### `campaigns`
Observing campaigns or curated alert collections

**Columns:**
- `id` (UUID) - Primary key
- `name` (TEXT) - Unique campaign name
- `description` (TEXT) - Campaign description
- `created_at` (TIMESTAMPTZ)
- `owner` (TEXT) - Campaign owner/PI
- `active` (BOOLEAN) - Is campaign active
- `config` (JSONB) - Campaign configuration (filters, criteria)

**Indexes:**
- `idx_campaigns_owner` - On owner
- `idx_campaigns_active` - On active
- `idx_campaigns_created_at` - Descending

### `campaign_alerts`
Many-to-many relationship between campaigns and alerts

**Columns:**
- `campaign_id` (UUID) - Foreign key to campaigns
- `alert_id` (UUID) - Foreign key to alerts
- `added_at` (TIMESTAMPTZ) - When alert was added
- `notes` (TEXT) - Optional notes

**Primary Key:** (campaign_id, alert_id)

**Indexes:**
- `idx_campaign_alerts_campaign_id`
- `idx_campaign_alerts_alert_id`
- `idx_campaign_alerts_added_at`

## 📊 Views

### `v_recent_alerts`
Recent active alerts with counts of artifacts and campaigns.

```sql
SELECT * FROM v_recent_alerts;
```

### `v_campaign_stats`
Campaign statistics with alert counts and date ranges.

```sql
SELECT * FROM v_campaign_stats;
```

## 🔧 Usage

### Apply Schema

```bash
# Using the helper script
cd storage
./apply.sh

# Or manually
docker compose -f docker/docker-compose.yml exec -T postgres \
    psql -U cosmic -d cosmicpulse < storage/models.sql
```

### Load Sample Data

```bash
docker compose -f docker/docker-compose.yml exec -T postgres \
    psql -U cosmic -d cosmicpulse < storage/seeds.sql
```

### Connect to Database

```bash
# Interactive psql
docker compose -f docker/docker-compose.yml exec postgres \
    psql -U cosmic -d cosmicpulse

# From host machine
psql postgresql://cosmic:cosmic@localhost:5432/cosmicpulse
```

## 📝 Example Queries

### Find Recent Alerts

```sql
SELECT stream, event_time, ra, dec, status
FROM alerts
WHERE received_at > NOW() - INTERVAL '7 days'
ORDER BY received_at DESC;
```

### Query JSONB Data

```sql
-- Find high-significance GW events
SELECT 
    stream,
    event_time,
    raw->>'event_id' as event_id,
    (raw->'classification'->>'BBH')::float as bbh_prob
FROM alerts
WHERE stream = 'LIGO'
    AND (raw->>'p_astro')::float > 0.9
ORDER BY event_time DESC;
```

### Alerts with Artifacts

```sql
SELECT 
    a.stream,
    a.event_time,
    a.raw->>'event_id' as event_id,
    json_agg(json_build_object(
        'type', ar.type,
        'uri', ar.uri
    )) as artifacts
FROM alerts a
LEFT JOIN artifacts ar ON a.id = ar.alert_id
WHERE a.stream = 'LIGO'
GROUP BY a.id
ORDER BY a.event_time DESC;
```

### Campaign Summary

```sql
SELECT 
    c.name,
    c.owner,
    COUNT(DISTINCT ca.alert_id) as total_alerts,
    COUNT(DISTINCT a.stream) as unique_streams,
    MIN(a.event_time) as first_event,
    MAX(a.event_time) as latest_event
FROM campaigns c
LEFT JOIN campaign_alerts ca ON c.id = ca.campaign_id
LEFT JOIN alerts a ON ca.alert_id = a.id
WHERE c.active = true
GROUP BY c.id, c.name, c.owner;
```

### Spatial Queries

```sql
-- Find alerts within 10 degrees of a position
SELECT 
    stream,
    event_time,
    ra,
    dec,
    SQRT(POWER(ra - 180.0, 2) + POWER(dec - -20.0, 2)) as angular_distance
FROM alerts
WHERE ra IS NOT NULL 
    AND dec IS NOT NULL
    AND SQRT(POWER(ra - 180.0, 2) + POWER(dec - -20.0, 2)) < 10.0
ORDER BY angular_distance;
```

## 🎯 Sample Data

The `seeds.sql` file includes:

**3 Mock Alerts:**
1. **LIGO Gravitational Wave** (S251013a)
   - Binary black hole merger
   - RA: 183.67°, Dec: -23.45°
   - 90% area: 124.8 sq deg
   - 2 artifacts (skymap, plot)

2. **Fermi Gamma-Ray Burst** (GRB251012A)
   - Long-duration GRB
   - RA: 45.23°, Dec: 12.89°
   - 90% area: 8.6 sq deg
   - 2 artifacts (lightcurve, spectrum)

3. **Solar Flare** (SOL2025-10-11)
   - X2.3 class flare
   - Active region AR3845
   - Associated CME
   - 1 artifact (X-ray flux plot)

**3 Campaigns:**
1. GW O4 Follow-up
2. High-Energy Transients
3. Space Weather

## 🔐 Permissions

All tables are accessible to the `cosmic` user with full privileges:
- SELECT, INSERT, UPDATE, DELETE on all tables
- EXECUTE on all functions
- Usage on all sequences

## 🗄️ Storage Considerations

### JSONB Performance

The `raw` JSONB column uses a GIN index for fast queries:

```sql
-- Fast JSONB queries
SELECT * FROM alerts WHERE raw @> '{"event_type": "gravitational_wave"}';
SELECT * FROM alerts WHERE raw ? 'far';
SELECT * FROM alerts WHERE raw->>'p_astro' > '0.9';
```

### Data Volume Estimates

Assuming 1000 alerts/day:
- alerts: ~200 KB/day
- artifacts: ~2 MB/day (metadata only, files in MinIO)
- Total: ~70 GB/year (with indexes)

### Maintenance

```sql
-- Vacuum and analyze
VACUUM ANALYZE alerts;
VACUUM ANALYZE artifacts;

-- Reindex if needed
REINDEX TABLE alerts;

-- Check table sizes
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

## 🚀 Next Steps

1. ✅ Schema applied
2. ✅ Sample data loaded
3. Create migrations system (Alembic/Flyway)
4. Add spatial extensions (PostGIS/Q3C) for advanced coordinate queries
5. Set up replication for production
6. Implement archival strategy for old alerts
7. Add full-text search on JSONB fields

## 📚 References

- [PostgreSQL JSONB](https://www.postgresql.org/docs/current/datatype-json.html)
- [GIN Indexes](https://www.postgresql.org/docs/current/gin-intro.html)
- [Timestamp with Time Zone](https://www.postgresql.org/docs/current/datatype-datetime.html)

