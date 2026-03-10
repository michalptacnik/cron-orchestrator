# Cron Orchestrator

Cron Orchestrator is a local browser dashboard for OpenClaw cron automations.

It provides:
- grouped and flat views by agent
- prompt inspection
- enable, disable, run, remove, and edit controls
- direct agent messaging
- per-job attached-tab binding for browser automations
- watchdog health sweeps
- per-job activity logs with current and recent actions
- launchd startup installation on macOS

## Files

- `cron-station.py`: main HTTP server
- `cron-station`: executable wrapper
- `start-cron-station`: local foreground launcher
- `stop-cron-station`: local stopper for the foreground launcher
- `install_cron_station_launch_agent.sh`: installs a login-time macOS LaunchAgent

## Run

```bash
./cron-station
```

Then open [http://127.0.0.1:8791](http://127.0.0.1:8791).

## Install On Startup

```bash
./install_cron_station_launch_agent.sh
```

## Notes

This utility expects a local OpenClaw installation and reads cron jobs from `~/.openclaw/cron/jobs.json`.
