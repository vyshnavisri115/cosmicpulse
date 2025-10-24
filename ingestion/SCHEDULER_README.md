# CosmicPulse NASA Data Ingestion Scheduler

Automated scheduler for NASA DONKI and GCN data ingestion using APScheduler.

## 🚀 **Features**

- **Automated Scheduling**: Runs NASA data ingestion at regular intervals
- **Multiple Data Sources**: NASA DONKI (solar) and GCN (GRB) events
- **Flexible Intervals**: Configurable timing for different data sources
- **Error Handling**: Robust error handling and logging
- **Production Ready**: Systemd service and startup scripts included

## 📋 **Scheduled Jobs**

### **NASA DONKI Solar Events**
- **Interval**: Every 60 minutes
- **Data**: Solar flares, CMEs, SEPs, geomagnetic storms
- **Source**: Real NASA DONKI API

### **NASA GCN GRB Events**
- **Interval**: Every 30 minutes
- **Data**: Gamma-ray bursts from multiple missions
- **Source**: Swift, Fermi, INTEGRAL, AGILE

### **Comprehensive Fetch**
- **Interval**: Every 2 hours
- **Data**: All NASA data sources
- **Purpose**: Backup and comprehensive data collection

### **Daily Fetch**
- **Schedule**: 6:00 AM daily
- **Data**: All NASA data sources
- **Purpose**: Daily comprehensive data collection

## 🛠️ **Usage**

### **Command Line Interface**

```bash
# Test mode (run once and exit)
python3 scheduler.py --test --verbose

# Run specific script
python3 scheduler.py --test --script donki
python3 scheduler.py --test --script gcn
python3 scheduler.py --test --script all

# Start continuous scheduler
python3 scheduler.py --verbose

# Custom API URL
python3 scheduler.py --api-url http://localhost:8000
```

### **Startup Script**

```bash
# Test the scheduler
./start_scheduler.sh test

# Start in foreground
./start_scheduler.sh start

# Start in background
./start_scheduler.sh background

# Stop background scheduler
./start_scheduler.sh stop

# Restart scheduler
./start_scheduler.sh restart

# Check status
./start_scheduler.sh status

# View logs
./start_scheduler.sh logs
```

### **Environment Variables**

```bash
# Set custom API URL
export API_URL=http://localhost:8000
./start_scheduler.sh start
```

## 🔧 **Installation**

### **1. Install Dependencies**

```bash
pip3 install apscheduler requests python-dateutil beautifulsoup4 lxml
```

### **2. Make Scripts Executable**

```bash
chmod +x scheduler.py
chmod +x start_scheduler.sh
```

### **3. Test Installation**

```bash
./start_scheduler.sh test
```

## 🏭 **Production Deployment**

### **Systemd Service**

1. **Copy service file**:
   ```bash
   sudo cp cosmicpulse-scheduler.service /etc/systemd/system/
   ```

2. **Edit service file** (update paths and user):
   ```bash
   sudo nano /etc/systemd/system/cosmicpulse-scheduler.service
   ```

3. **Enable and start service**:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable cosmicpulse-scheduler
   sudo systemctl start cosmicpulse-scheduler
   ```

4. **Check status**:
   ```bash
   sudo systemctl status cosmicpulse-scheduler
   sudo journalctl -u cosmicpulse-scheduler -f
   ```

### **Docker Deployment**

```yaml
version: '3.8'
services:
  cosmicpulse-scheduler:
    build: .
    command: python3 scheduler.py --api-url http://api:8000
    environment:
      - API_URL=http://api:8000
    depends_on:
      - api
    restart: unless-stopped
    volumes:
      - ./logs:/app/logs
```

### **Cron Alternative**

```bash
# Add to crontab
crontab -e

# Run every 30 minutes
*/30 * * * * cd /path/to/ingestion && python3 scheduler.py --test --script gcn >> /var/log/cosmicpulse.log 2>&1

# Run every hour
0 * * * * cd /path/to/ingestion && python3 scheduler.py --test --script donki >> /var/log/cosmicpulse.log 2>&1
```

## 📊 **Monitoring**

### **Log Files**

```bash
# Scheduler logs
tail -f logs/scheduler.log

# System logs (systemd)
journalctl -u cosmicpulse-scheduler -f

# Check status
./start_scheduler.sh status
```

### **Health Checks**

```bash
# Test API connectivity
curl http://localhost:8000/health

# Check recent events
curl http://localhost:8000/events?stream=SOL
curl http://localhost:8000/events?stream=GRB

# Test scheduler
./start_scheduler.sh test
```

### **Performance Monitoring**

```bash
# Check scheduler process
ps aux | grep scheduler

# Monitor resource usage
top -p $(pgrep -f scheduler.py)

# Check disk usage
du -sh logs/
```

## 🔍 **Troubleshooting**

### **Common Issues**

1. **Scheduler not starting**:
   ```bash
   # Check dependencies
   python3 -c "import apscheduler, requests"
   
   # Check API connectivity
   curl http://localhost:8000/health
   ```

2. **Jobs failing**:
   ```bash
   # Check logs
   ./start_scheduler.sh logs
   
   # Test individual scripts
   python3 nasa_donki.py --days 1 --verbose
   python3 nasa_gcn.py --recent --verbose
   ```

3. **Permission issues**:
   ```bash
   # Fix permissions
   chmod +x scheduler.py start_scheduler.sh
   
   # Check user permissions
   ls -la scheduler.py
   ```

### **Debug Mode**

```bash
# Run with verbose logging
python3 scheduler.py --verbose

# Test specific components
python3 scheduler.py --test --script donki --verbose
python3 scheduler.py --test --script gcn --verbose
```

## 📈 **Configuration**

### **Custom Intervals**

Edit `scheduler.py` to modify intervals:

```python
# NASA DONKI - every 30 minutes
self.scheduler.add_job(
    self.fetch_donki_data,
    trigger=IntervalTrigger(minutes=30),
    id='nasa_donki',
    name='NASA DONKI Solar Events',
    replace_existing=True
)

# NASA GCN - every 15 minutes
self.scheduler.add_job(
    self.fetch_gcn_data,
    trigger=IntervalTrigger(minutes=15),
    id='nasa_gcn',
    name='NASA GCN GRB Events',
    replace_existing=True
)
```

### **Custom Schedules**

```python
# Run at specific times
self.scheduler.add_job(
    self.fetch_all_data,
    trigger=CronTrigger(hour=6, minute=0),  # 6:00 AM daily
    id='nasa_daily',
    name='Daily NASA Data Fetch',
    replace_existing=True
)

# Run on weekdays only
self.scheduler.add_job(
    self.fetch_all_data,
    trigger=CronTrigger(day_of_week='mon-fri', hour=9, minute=0),  # 9:00 AM weekdays
    id='nasa_weekdays',
    name='Weekday NASA Data Fetch',
    replace_existing=True
)
```

## 🚨 **Alerts and Notifications**

### **Email Notifications**

```python
# Add to scheduler.py
import smtplib
from email.mime.text import MIMEText

def send_alert(self, subject, message):
    # Configure email settings
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    sender_email = "your-email@gmail.com"
    sender_password = "your-password"
    receiver_email = "admin@example.com"
    
    msg = MIMEText(message)
    msg['Subject'] = subject
    msg['From'] = sender_email
    msg['To'] = receiver_email
    
    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
```

### **Slack Notifications**

```python
# Add to scheduler.py
import requests

def send_slack_alert(self, message):
    webhook_url = "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
    payload = {"text": message}
    requests.post(webhook_url, json=payload)
```

## 📚 **API Reference**

### **Scheduler Class**

```python
class NASADataScheduler:
    def __init__(self, api_url: str = "http://localhost:8000")
    def run_script(self, script_name: str, args: list = None) -> bool
    def fetch_donki_data(self) -> bool
    def fetch_gcn_data(self) -> bool
    def fetch_all_data(self) -> bool
    def setup_schedules(self)
    def start(self)
```

### **Command Line Options**

```bash
python3 scheduler.py [OPTIONS]

Options:
  --api-url URL     CosmicPulse API URL
  --verbose         Enable verbose logging
  --test            Run single test and exit
  --script SCRIPT   Run specific script (donki|gcn|all)
  --help            Show help message
```

## 🎯 **Best Practices**

1. **Start with Test Mode**: Always test before production deployment
2. **Monitor Logs**: Regularly check logs for errors
3. **Resource Management**: Monitor CPU and memory usage
4. **Backup Configuration**: Keep configuration files in version control
5. **Update Dependencies**: Regularly update Python packages
6. **Security**: Use proper user permissions and network security

## 🚀 **Getting Started**

1. **Install Dependencies**:
   ```bash
   pip3 install apscheduler requests python-dateutil beautifulsoup4 lxml
   ```

2. **Test Installation**:
   ```bash
   ./start_scheduler.sh test
   ```

3. **Start Scheduler**:
   ```bash
   ./start_scheduler.sh background
   ```

4. **Monitor Status**:
   ```bash
   ./start_scheduler.sh status
   ./start_scheduler.sh logs
   ```

The CosmicPulse NASA Data Ingestion Scheduler is now ready for production use! 🎉
