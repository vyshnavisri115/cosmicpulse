# NASA Live Data Ingestion System

This system provides real-time ingestion of NASA solar and gamma-ray burst data into the CosmicPulse platform.

## 🚀 **Available Modules**

### **1. NASA DONKI Solar Events (`nasa_donki.py`)**
Fetches solar flare, CME, and SEP event data from NASA DONKI API.

**Features:**
- Solar flares (FLR) with class types (X, M, C, B, A)
- Coronal Mass Ejections (CME)
- Solar Energetic Particles (SEP)
- Geomagnetic Storms (GST)
- Duplicate event detection
- Configurable date ranges

### **2. NASA GCN GRB Events (`nasa_gcn.py`)**
Fetches gamma-ray burst data from NASA GCN REST feed.

**Features:**
- GRB events with coordinates and error radii
- GCN notices with detailed information
- Recent events filtering
- Sky localization data
- Mission and instrument tracking

### **3. Unified Scheduler (`nasa_scheduler.py`)**
Manages both NASA data sources with scheduling and monitoring.

**Features:**
- Single script execution
- Continuous mode operation
- Status monitoring
- Error handling and recovery
- Configurable intervals

## 📋 **Usage Examples**

### **Single Script Execution**

```bash
# NASA DONKI Solar Events
python3 nasa_donki.py --days 1 --event-types flr cme sep
python3 nasa_donki.py --days 7 --event-types flr --verbose
python3 nasa_donki.py --continuous --interval 3600

# NASA GCN GRB Events
python3 nasa_gcn.py --recent --limit 50
python3 nasa_gcn.py --recent --limit 100 --verbose
python3 nasa_gcn.py --continuous --interval 1800
```

### **Unified Scheduler**

```bash
# Run all NASA data sources once
python3 nasa_scheduler.py

# Run specific script
python3 nasa_scheduler.py --script donki
python3 nasa_scheduler.py --script gcn

# Continuous mode
python3 nasa_scheduler.py --continuous --interval 3600

# Check status
python3 nasa_scheduler.py --status
```

### **Command Line Options**

#### **NASA DONKI Options:**
- `--days N`: Number of days to look back (default: 1)
- `--api-key KEY`: NASA API key (default: DEMO_KEY)
- `--event-types TYPE`: Event types to ingest (flr, cme, sep, gst)
- `--continuous`: Run continuously
- `--interval SEC`: Interval in seconds for continuous mode
- `--verbose`: Enable verbose logging

#### **NASA GCN Options:**
- `--recent`: Fetch recent events (default: True)
- `--limit N`: Maximum number of events to fetch (default: 50)
- `--continuous`: Run continuously
- `--interval SEC`: Interval in seconds for continuous mode
- `--verbose`: Enable verbose logging

#### **Scheduler Options:**
- `--script NAME`: Run specific script (donki, gcn)
- `--continuous`: Run continuously
- `--interval SEC`: Interval in seconds for continuous mode
- `--status`: Show status and exit
- `--verbose`: Enable verbose logging

## 🔧 **Configuration**

### **API Configuration**
```bash
# Default API URL
--api-url http://localhost:8000

# Custom API URL
--api-url https://api.cosmicpulse.org
```

### **NASA API Keys**
```bash
# Use demo key (limited requests)
--api-key DEMO_KEY

# Use your NASA API key
--api-key YOUR_NASA_API_KEY
```

### **Event Filtering**
```bash
# Solar events only
--event-types flr

# Multiple event types
--event-types flr cme sep

# All event types
--event-types flr cme sep gst
```

## 📊 **Data Normalization**

### **Solar Events (DONKI)**
```json
{
  "id": "SOL_FLR_20251024_123456",
  "stream": "SOL",
  "event_time": "2025-10-24T12:34:56Z",
  "status": "active",
  "energy": 1.0,
  "raw": {
    "source": "nasa_donki",
    "event_type": "solar_flare",
    "class_type": "M1.0",
    "source_location": "N24W79",
    "active_region_num": 14246,
    "begin_time": "2025-10-24T12:30:00Z",
    "peak_time": "2025-10-24T12:34:56Z",
    "end_time": "2025-10-24T12:40:00Z"
  }
}
```

### **GRB Events (GCN)**
```json
{
  "id": "GRB_251024A_20251024_123456",
  "stream": "GRB",
  "event_time": "2025-10-24T12:34:56Z",
  "status": "active",
  "ra": 250.123,
  "dec": -45.678,
  "p_area_sqdeg": 12.56,
  "energy": 100.0,
  "raw": {
    "source": "nasa_gcn",
    "event_type": "gamma_ray_burst",
    "mission": "Swift",
    "instrument": "BAT",
    "trigger_time": "2025-10-24T12:34:56Z",
    "error_radius": 2.0,
    "duration": 45.2,
    "fluence": 1.5e-6
  }
}
```

## ⏰ **Scheduling**

### **Cron Configuration**
```bash
# Edit crontab
crontab -e

# Add these lines:
# Solar events every hour
0 * * * * cd /path/to/ingestion && python3 nasa_donki.py --days 1 >> /var/log/nasa_donki.log 2>&1

# GRB events every 30 minutes
*/30 * * * * cd /path/to/ingestion && python3 nasa_gcn.py --recent >> /var/log/nasa_gcn.log 2>&1

# Unified scheduler every hour
0 * * * * cd /path/to/ingestion && python3 nasa_scheduler.py >> /var/log/nasa_scheduler.log 2>&1
```

### **Systemd Service (Linux)**
```ini
[Unit]
Description=NASA Data Ingestion
After=network.target

[Service]
Type=simple
User=cosmicpulse
WorkingDirectory=/path/to/ingestion
ExecStart=/usr/bin/python3 nasa_scheduler.py --continuous --interval 3600
Restart=always
RestartSec=60

[Install]
WantedBy=multi-user.target
```

### **Docker Compose**
```yaml
version: '3.8'
services:
  nasa-ingestion:
    build: .
    command: python3 nasa_scheduler.py --continuous --interval 3600
    environment:
      - API_URL=http://api:8000
    depends_on:
      - api
    restart: unless-stopped
```

## 🔍 **Monitoring and Logging**

### **Log Files**
```bash
# Check logs
tail -f /var/log/nasa_donki.log
tail -f /var/log/nasa_gcn.log
tail -f /var/log/nasa_scheduler.log

# Verbose logging
python3 nasa_donki.py --verbose
python3 nasa_gcn.py --verbose
python3 nasa_scheduler.py --verbose
```

### **Status Monitoring**
```bash
# Check scheduler status
python3 nasa_scheduler.py --status

# Test individual scripts
python3 nasa_donki.py --days 1 --verbose
python3 nasa_gcn.py --recent --limit 10 --verbose
```

### **Health Checks**
```bash
# Check API connectivity
curl http://localhost:8000/health

# Check recent events
curl http://localhost:8000/events?stream=SOL
curl http://localhost:8000/events?stream=GRB
```

## 🚨 **Error Handling**

### **Common Issues**
1. **API Connection Errors**: Check API server status
2. **Authentication Errors**: Verify NASA API key
3. **Rate Limiting**: Reduce request frequency
4. **Duplicate Events**: Scripts handle duplicates automatically
5. **Network Timeouts**: Increase timeout values

### **Troubleshooting**
```bash
# Test API connectivity
curl -v https://api.nasa.gov/DONKI/FLR?api_key=DEMO_KEY
curl -v https://gcn.nasa.gov/api/grb

# Check script dependencies
python3 -c "import requests, asyncio, logging"

# Run with debug logging
python3 nasa_donki.py --verbose --days 1
python3 nasa_gcn.py --verbose --recent --limit 5
```

## 📈 **Performance Optimization**

### **Resource Usage**
- **Memory**: ~50MB per script
- **CPU**: Low usage, mostly I/O bound
- **Network**: ~1MB per hour for solar events, ~500KB for GRB events
- **Storage**: Minimal, only logs

### **Optimization Tips**
1. **Batch Processing**: Use appropriate limits
2. **Interval Tuning**: Balance freshness vs. resource usage
3. **Error Recovery**: Implement exponential backoff
4. **Monitoring**: Set up alerts for failures

## 🔒 **Security Considerations**

### **API Keys**
- Store NASA API keys securely
- Use environment variables
- Rotate keys regularly
- Monitor usage limits

### **Network Security**
- Use HTTPS for API calls
- Implement rate limiting
- Monitor for suspicious activity
- Use VPN for sensitive deployments

## 📚 **API Documentation**

### **NASA DONKI API**
- **Base URL**: `https://api.nasa.gov/DONKI/`
- **Endpoints**: FLR, CME, SEP, GST
- **Rate Limit**: 1000 requests/hour
- **Documentation**: https://api.nasa.gov/

### **NASA GCN API**
- **Base URL**: `https://gcn.nasa.gov/api/`
- **Endpoints**: grb, notices, circulars
- **Rate Limit**: No official limit
- **Documentation**: https://gcn.nasa.gov/

## 🎯 **Best Practices**

1. **Start Small**: Begin with demo keys and limited data
2. **Monitor Logs**: Check for errors and performance issues
3. **Test Thoroughly**: Validate data quality and completeness
4. **Scale Gradually**: Increase frequency and data volume over time
5. **Backup Data**: Ensure data persistence and recovery
6. **Update Regularly**: Keep scripts and dependencies current

## 🚀 **Getting Started**

1. **Install Dependencies**:
   ```bash
   pip install requests asyncio
   ```

2. **Test API Connectivity**:
   ```bash
   python3 nasa_donki.py --days 1 --verbose
   python3 nasa_gcn.py --recent --limit 5 --verbose
   ```

3. **Run Scheduler**:
   ```bash
   python3 nasa_scheduler.py --status
   python3 nasa_scheduler.py
   ```

4. **Set Up Monitoring**:
   ```bash
   python3 nasa_scheduler.py --continuous --interval 3600
   ```

The NASA live data ingestion system is now ready for production use! 🎉
