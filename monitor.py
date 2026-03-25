#!/usr/bin/env python3
"""Cron Job Monitor - Track cron executions and alert on failures"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

DB_FILE = Path.home() / '.cron-monitor.json'


def load_db():
    if DB_FILE.exists():
        return json.loads(DB_FILE.read_text())
    return {'jobs': {}, 'config': {}}


def save_db(db):
    DB_FILE.write_text(json.dumps(db, indent=2, default=str))


def send_telegram(token, chat_id, message):
    try:
        import urllib.request
        url = f'https://api.telegram.org/bot{token}/sendMessage'
        data = json.dumps({'chat_id': chat_id, 'text': message, 'parse_mode': 'HTML'}).encode()
        req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception:
        return False


def send_slack(webhook_url, message):
    try:
        import urllib.request
        data = json.dumps({'text': message}).encode()
        req = urllib.request.Request(webhook_url, data=data, headers={'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception:
        return False


def send_alert(db, message):
    config = db.get('config', {}).get('alerts', {})
    sent = False
    
    if 'telegram' in config:
        t = config['telegram']
        if send_telegram(t['bot_token'], t['chat_id'], message):
            sent = True
    
    if 'slack' in config:
        if send_slack(config['slack']['webhook_url'], message):
            sent = True
    
    return sent


def run_job(name, command, timeout=None):
    db = load_db()
    
    start = datetime.now()
    print(f'[{start.isoformat()}] Starting job: {name}')
    print(f'Command: {" ".join(command)}')
    
    try:
        result = subprocess.run(
            command, capture_output=True, text=True,
            timeout=timeout
        )
        end = datetime.now()
        duration = (end - start).total_seconds()
        
        job_data = {
            'last_run': start.isoformat(),
            'end_time': end.isoformat(),
            'duration': duration,
            'exit_code': result.returncode,
            'status': 'success' if result.returncode == 0 else 'failed',
            'stdout_tail': result.stdout[-500:] if result.stdout else '',
            'stderr_tail': result.stderr[-500:] if result.stderr else ''
        }
        
        db['jobs'][name] = {**db['jobs'].get(name, {}), **job_data}
        save_db(db)
        
        if result.returncode != 0:
            msg = f'🔴 <b>Cron Job Failed</b>\n\nJob: {name}\nExit code: {result.returncode}\nDuration: {duration:.1f}s\nError: {result.stderr[:200] if result.stderr else "no stderr"}'
            send_alert(db, msg)
            print(f'FAILED (exit code {result.returncode})')
            sys.exit(result.returncode)
        else:
            print(f'SUCCESS ({duration:.1f}s)')
    
    except subprocess.TimeoutExpired:
        end = datetime.now()
        db['jobs'][name] = {
            'last_run': start.isoformat(), 'status': 'timeout',
            'duration': timeout, 'exit_code': -1
        }
        save_db(db)
        msg = f'⏰ <b>Cron Job Timeout</b>\n\nJob: {name}\nTimeout: {timeout}s'
        send_alert(db, msg)
        print(f'TIMEOUT after {timeout}s')
        sys.exit(1)


def show_status():
    db = load_db()
    
    if not db['jobs']:
        print('No jobs tracked yet. Run a job with: python monitor.py --name "job" -- command')
        return
    
    print('=== Cron Job Monitor ===\n')
    for name, data in db['jobs'].items():
        status_icon = {'success': '✅', 'failed': '🔴', 'timeout': '⏰'}.get(data.get('status', ''), '❓')
        print(f'Job: {name}')
        print(f'  Last run: {data.get("last_run", "never")}')
        print(f'  Status: {status_icon} {data.get("status", "unknown")} (exit code {data.get("exit_code", "?")})')
        print(f'  Duration: {data.get("duration", 0):.1f}s')
        if data.get('stderr_tail'):
            print(f'  Error: {data["stderr_tail"][:100]}')
        print()


def configure():
    db = load_db()
    print('=== Configure Alerts ===')
    print('1. Telegram')
    print('2. Slack')
    choice = input('Choose (1/2): ').strip()
    
    if choice == '1':
        token = input('Bot token: ').strip()
        chat_id = input('Chat ID: ').strip()
        db.setdefault('config', {}).setdefault('alerts', {})['telegram'] = {
            'bot_token': token, 'chat_id': chat_id
        }
    elif choice == '2':
        url = input('Webhook URL: ').strip()
        db.setdefault('config', {}).setdefault('alerts', {})['slack'] = {'webhook_url': url}
    
    save_db(db)
    print('Configuration saved!')


def main():
    parser = argparse.ArgumentParser(description='Cron Job Monitor')
    parser.add_argument('--name', help='Job name')
    parser.add_argument('--timeout', type=int, help='Timeout in seconds')
    parser.add_argument('--status', action='store_true', help='Show status')
    parser.add_argument('--config', action='store_true', help='Configure alerts')
    parser.add_argument('command', nargs='*', help='Command to run')
    args = parser.parse_args()
    
    if args.status:
        show_status()
    elif args.config:
        configure()
    elif args.name and args.command:
        # Remove '--' separator if present
        cmd = [c for c in args.command if c != '--']
        run_job(args.name, cmd, args.timeout)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
