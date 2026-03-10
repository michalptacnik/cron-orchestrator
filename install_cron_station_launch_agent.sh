#!/bin/zsh
set -euo pipefail

LABEL="com.johnboby.cron-station"
RUNTIME_ROOT="$HOME/Library/Application Support/Openclaw/cron-station"
WRAPPER="$RUNTIME_ROOT/run_cron_station.sh"
LOG_DIR="$HOME/Library/Logs/Openclaw/cron-station"
PLIST_PATH="$HOME/Library/LaunchAgents/$LABEL.plist"
APP="/Users/johnboby/Desktop/Openclaw/cron-station.py"
RUNTIME_APP="$RUNTIME_ROOT/cron-station.py"
URL="http://127.0.0.1:8791"

mkdir -p "$RUNTIME_ROOT" "$LOG_DIR" "$HOME/Library/LaunchAgents"

rm -f "$RUNTIME_APP"
cp "$APP" "$RUNTIME_APP"
chmod 755 "$RUNTIME_APP"

cat > "$WRAPPER" <<EOF
#!/bin/zsh
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export HOME="$HOME"
exec /usr/bin/python3 -u "$RUNTIME_APP"
EOF
chmod 755 "$WRAPPER"

cat > "$PLIST_PATH" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>

  <key>ProgramArguments</key>
  <array>
    <string>$WRAPPER</string>
  </array>

  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    <key>HOME</key>
    <string>$HOME</string>
  </dict>

  <key>WorkingDirectory</key>
  <string>$RUNTIME_ROOT</string>

  <key>LimitLoadToSessionType</key>
  <array>
    <string>Aqua</string>
  </array>

  <key>RunAtLoad</key>
  <true/>

  <key>KeepAlive</key>
  <true/>

  <key>StandardOutPath</key>
  <string>$LOG_DIR/launchd.out.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/launchd.err.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_PATH"
launchctl enable "gui/$(id -u)/$LABEL"
launchctl kickstart -k "gui/$(id -u)/$LABEL"
open "$URL"

echo "Installed $LABEL"
echo "Wrapper: $WRAPPER"
echo "Plist: $PLIST_PATH"
echo "Logs: $LOG_DIR"
