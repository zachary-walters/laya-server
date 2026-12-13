venv := ".venv"
python := venv / "bin/python"
port := "1474"
pidfile := ".laya-serve.pid"

# Start the laya server (background, MPS-accelerated)
up: _ensure-venv
    @if [ -f {{pidfile}} ] && kill -0 $(cat {{pidfile}}) 2>/dev/null; then \
        echo "Server is already running (pid $(cat {{pidfile}}))"; \
    else \
        echo "Starting server on http://localhost:{{port}} ..."; \
        LAYA_DEVICE=mps LAYA_PRELOAD=1 {{python}} -m uvicorn server:app \
            --host 0.0.0.0 --port {{port}} \
            >> .laya-serve.log 2>&1 & \
        echo $! > {{pidfile}}; \
        echo "Server started (pid $!)"; \
        echo "Swagger UI: http://localhost:{{port}}/docs"; \
        echo "Logs: tail -f .laya-serve.log"; \
    fi

# Stop the laya server
down:
    @if [ -f {{pidfile}} ] && kill -0 $(cat {{pidfile}}) 2>/dev/null; then \
        kill $(cat {{pidfile}}); \
        rm -f {{pidfile}}; \
        echo "Server stopped."; \
    else \
        rm -f {{pidfile}}; \
        echo "Server is not running."; \
    fi

# Show server status
status:
    @if [ -f {{pidfile}} ] && kill -0 $(cat {{pidfile}}) 2>/dev/null; then \
        echo "Running (pid $(cat {{pidfile}}))"; \
    else \
        rm -f {{pidfile}}; \
        echo "Not running."; \
    fi

# View server logs
logs:
    tail -f .laya-serve.log

# Create venv and install dependencies
_ensure-venv:
    @if [ ! -d {{venv}} ]; then \
        echo "Creating venv and installing dependencies..."; \
        uv venv {{venv}} --python 3.13; \
        uv pip install --python {{python}} "laya[serve]==0.6.0" "slowapi==0.1.10"; \
    fi

# Reinstall dependencies from scratch
reinstall:
    rm -rf {{venv}}
    just _ensure-venv
