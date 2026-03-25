# Cron Job Monitor 🕐

Dead simple monitoring for cron jobs. Get alerted when a job fails or doesn't run on time.

## The Problem

Your cron job ran at 3 AM. It failed. Nobody noticed until Monday.

## The Solution

Wrap any cron job with the monitor. It tracks execution, detects failures, and sends alerts.

## Quick Start

```bash
git clone https://github.com/spinov001-art/cron-job-monitor
cd cron-job-monitor

# Wrap your cron job
python monitor.py --name "daily-backup" -- bash backup.sh

# Check status
python monitor.py --status

# Set up alerts (Telegram, Slack, or email)
python monitor.py --config
```

## How It Works

```bash
# Before (no monitoring)
0 3 * * * /path/to/backup.sh

# After (with monitoring)
0 3 * * * python /path/to/monitor.py --name "daily-backup" -- /path/to/backup.sh
```

The monitor:
1. Logs start time
2. Runs your command
3. Logs end time + exit code
4. If it fails → sends alert
5. If it doesn't run on schedule → sends "missed job" alert

## Dashboard

```
=== Cron Job Monitor ===

Job: daily-backup
  Last run: 2026-03-25 03:00:01
  Status: ✅ Success (exit code 0)
  Duration: 4m 23s
  Next expected: 2026-03-26 03:00:00

Job: db-cleanup
  Last run: 2026-03-25 02:00:00
  Status: 🔴 Failed (exit code 1)
  Duration: 0m 2s
  Error: "connection refused"
  Alert sent: Telegram ✅

Job: report-gen
  Last run: 2026-03-24 06:00:00
  Status: ⚠️ MISSED (expected 2026-03-25 06:00:00)
  Alert sent: Telegram ✅
```

## Alert Channels

- **Telegram** — bot token + chat ID
- **Slack** — webhook URL  
- **Email** — SMTP config
- **Discord** — webhook URL

## Configuration

```json
{
  "jobs": {
    "daily-backup": {
      "schedule": "0 3 * * *",
      "timeout": 600,
      "alert_on_failure": true,
      "alert_on_missed": true
    }
  },
  "alerts": {
    "telegram": {
      "bot_token": "YOUR_TOKEN",
      "chat_id": "YOUR_CHAT_ID"
    }
  }
}
```

## Related

- [Morning Briefing Bot](https://github.com/spinov001-art/morning-briefing-bot) — Telegram notifications
- [API Vulnerability Scanner](https://github.com/spinov001-art/api-vulnerability-scanner) — Security
- [Awesome Free APIs](https://github.com/spinov001-art/awesome-free-apis-2026) — 300+ free APIs

## License

MIT
