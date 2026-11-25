#!/bin/bash
# OPTIONAL. Install (or remove) a macOS LaunchAgent that runs scripted discovery
# on a timer. Headless: no Claude, no browser, no account, no LinkedIn. It only
# fills _jobbank/. Install it only after the user says yes (skills/job-hunt/SCHEDULE.md).
#
#   bash jobhunt/schedule/install_launchd.sh install [hours]   # default every 6 hours
#   bash jobhunt/schedule/install_launchd.sh uninstall
#   bash jobhunt/schedule/install_launchd.sh status
#
# On Linux, use cron instead (the "cron" command prints the line to add with crontab -e).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
# One agent per workspace: the label carries a short hash of the workspace path.
TAG="$(printf '%s' "$ROOT" | shasum | cut -c1-8)"
LABEL="local.applymod.jobhunt.discover.$TAG"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOGDIR="$ROOT/_jobbank/logs"
PY="$(command -v python3)"

case "${1:-status}" in
  install)
    HOURS="${2:-6}"
    if ! [[ "$HOURS" =~ ^[0-9]+$ ]] || [ "$HOURS" -lt 2 ]; then
      echo "Interval must be a whole number of hours, at least 2." >&2; exit 2
    fi
    mkdir -p "$LOGDIR" "$HOME/Library/LaunchAgents"
    cat > "$PLIST" <<PLISTEOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$PY</string><string>$ROOT/jobhunt/discover.py</string>
    <string>--window</string><string>day</string><string>--quiet</string>
  </array>
  <key>WorkingDirectory</key><string>$ROOT</string>
  <key>StartInterval</key><integer>$((HOURS * 3600))</integer>
  <key>RunAtLoad</key><false/>
  <key>StandardOutPath</key><string>$LOGDIR/discover.log</string>
  <key>StandardErrorPath</key><string>$LOGDIR/discover-error.log</string>
</dict></plist>
PLISTEOF
    launchctl unload "$PLIST" 2>/dev/null || true
    launchctl load "$PLIST"
    echo "Installed $LABEL: discovery every $HOURS h. Logs in _jobbank/logs/. Remove with: $0 uninstall"
    ;;
  uninstall)
    launchctl unload "$PLIST" 2>/dev/null || true
    rm -f "$PLIST"
    echo "Removed $LABEL."
    ;;
  status)
    if launchctl list 2>/dev/null | grep -q "$LABEL"; then echo "$LABEL is loaded"; else echo "$LABEL is not installed"; fi
    ls -t "$ROOT/_jobbank/runs" 2>/dev/null | head -3 | sed 's/^/last runs: /'
    ;;
  cron)
    HOURS="${2:-6}"
    echo "0 */$HOURS * * * cd \"$ROOT\" && \"$PY\" jobhunt/discover.py --window day --quiet >> _jobbank/logs/discover.log 2>&1"
    ;;
  *)
    echo "usage: $0 install [hours] | uninstall | status | cron [hours]" >&2; exit 2
    ;;
esac
