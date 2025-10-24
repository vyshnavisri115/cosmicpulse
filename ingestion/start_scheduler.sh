#!/bin/bash
# CosmicPulse NASA Data Ingestion Scheduler Startup Script

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$SCRIPT_DIR/logs"
API_URL="${API_URL:-http://localhost:8000}"

# Create log directory
mkdir -p "$LOG_DIR"

# Function to start scheduler
start_scheduler() {
    echo "🚀 Starting CosmicPulse NASA Data Ingestion Scheduler..."
    echo "📁 Working directory: $SCRIPT_DIR"
    echo "🌐 API URL: $API_URL"
    echo "📝 Logs: $LOG_DIR"
    
    # Start scheduler with logging
    cd "$SCRIPT_DIR"
    python3 scheduler.py --api-url "$API_URL" 2>&1 | tee "$LOG_DIR/scheduler.log"
}

# Function to start in background
start_background() {
    echo "🚀 Starting CosmicPulse NASA Data Ingestion Scheduler in background..."
    echo "📁 Working directory: $SCRIPT_DIR"
    echo "🌐 API URL: $API_URL"
    echo "📝 Logs: $LOG_DIR"
    
    # Start scheduler in background
    cd "$SCRIPT_DIR"
    nohup python3 scheduler.py --api-url "$API_URL" > "$LOG_DIR/scheduler.log" 2>&1 &
    echo $! > "$LOG_DIR/scheduler.pid"
    echo "✅ Scheduler started with PID $(cat "$LOG_DIR/scheduler.pid")"
}

# Function to stop scheduler
stop_scheduler() {
    if [ -f "$LOG_DIR/scheduler.pid" ]; then
        PID=$(cat "$LOG_DIR/scheduler.pid")
        echo "🛑 Stopping scheduler (PID: $PID)..."
        kill "$PID" 2>/dev/null || true
        rm -f "$LOG_DIR/scheduler.pid"
        echo "✅ Scheduler stopped"
    else
        echo "❌ No scheduler PID file found"
    fi
}

# Function to show status
show_status() {
    if [ -f "$LOG_DIR/scheduler.pid" ]; then
        PID=$(cat "$LOG_DIR/scheduler.pid")
        if kill -0 "$PID" 2>/dev/null; then
            echo "✅ Scheduler is running (PID: $PID)"
        else
            echo "❌ Scheduler is not running (stale PID file)"
            rm -f "$LOG_DIR/scheduler.pid"
        fi
    else
        echo "❌ Scheduler is not running"
    fi
}

# Function to show logs
show_logs() {
    if [ -f "$LOG_DIR/scheduler.log" ]; then
        echo "📝 Recent scheduler logs:"
        tail -n 50 "$LOG_DIR/scheduler.log"
    else
        echo "❌ No log file found"
    fi
}

# Main script logic
case "${1:-start}" in
    start)
        start_scheduler
        ;;
    background)
        start_background
        ;;
    stop)
        stop_scheduler
        ;;
    restart)
        stop_scheduler
        sleep 2
        start_background
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    test)
        echo "🧪 Running scheduler test..."
        cd "$SCRIPT_DIR"
        python3 scheduler.py --test --verbose
        ;;
    *)
        echo "Usage: $0 {start|background|stop|restart|status|logs|test}"
        echo ""
        echo "Commands:"
        echo "  start      - Start scheduler in foreground"
        echo "  background - Start scheduler in background"
        echo "  stop       - Stop background scheduler"
        echo "  restart    - Restart background scheduler"
        echo "  status     - Show scheduler status"
        echo "  logs       - Show recent logs"
        echo "  test       - Run single test"
        echo ""
        echo "Environment variables:"
        echo "  API_URL    - CosmicPulse API URL (default: http://localhost:8000)"
        exit 1
        ;;
esac
