# CLAUDE.md

This file provides guidance to Claude Code when working with this project.

## Project Overview

**Claude Code Changelog Bot** is an automated Telegram bot that monitors the [Claude Code changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) and posts new releases to a Telegram channel in real-time.

### Purpose
- Automatically notify users of new Claude Code releases
- Provide formatted changelog entries with bold emphasis for code elements
- Run autonomously as a systemd service on a VPS

## Architecture

### Components

1. **bot.py** - Main application logic
   - Fetches changelog from GitHub raw URL every 60 seconds
   - Parses markdown using regex to extract version numbers and entries
   - Compares versions semantically (2.0.28 > 2.0.27)
   - Formats messages with Telegram MarkdownV2
   - Posts to Telegram channel via python-telegram-bot library
   - Persists state to prevent duplicate posts

2. **State Management** (state.json)
   - Tracks `last_version` posted to avoid duplicates
   - Stores `last_check` timestamp
   - Reset to `null` for testing or reposting

3. **Systemd Service** (changelog_bot.service)
   - Runs bot as background daemon
   - Auto-starts on system boot
   - Auto-restarts on failure (RestartSec=10)
   - Logs to journalctl

### Data Flow

```
[GitHub] → Fetch CHANGELOG.md every 60s
    ↓
[Parser] → Extract versions with regex: ^## ([\d.]+)
    ↓
[Comparator] → Semantic version comparison
    ↓
[Formatter] → Convert backticks to bold, escape MarkdownV2 chars
    ↓
[Telegram API] → Post to channel
    ↓
[State File] → Save last_version to prevent duplicates
```

## File Structure

```
/root/code/claude_code_changelog_bot/
├── bot.py                    # Main bot logic (6.5KB)
├── requirements.txt          # Python dependencies
├── .env                      # Credentials (gitignored)
├── .env.example              # Template for credentials
├── state.json                # Tracks last posted version
├── changelog_bot.service     # Systemd service definition
├── README.md                 # User-facing setup guide
├── CLAUDE.md                 # This file - developer guidance
└── .gitignore                # Protects .env from git
```

## Key Implementation Details

### 1. Changelog Parsing

The changelog uses simple markdown headers without brackets:
```markdown
## 2.0.28

- Feature 1
- Feature 2
```

**Regex pattern**: `^## ([\d.]+)\s*\n((?:(?!^## ).*\n?)*)`
- Matches version numbers at start of line
- Captures all content until next `##` or EOF
- Extracts bullet points starting with `-`

### 2. MarkdownV2 Formatting

**Challenge**: Telegram's MarkdownV2 requires escaping special characters but preserving formatting.

**Solution** (`escape_markdown_v2` function):
1. First converts backtick code to bold: `` `text` `` → `*text*`
2. Then escapes special chars: `_[]()~>#+-=|{}.!` (but NOT asterisk)
3. Result: Code elements appear **bold** for better readability

Example:
- Input: `Stop /terminal-setup from...`
- Output: `Stop **/terminal-setup** from...` (bold in Telegram)

### 3. Version Comparison

Semantic versioning comparison splits on dots and compares numerically:
```python
compare_versions("2.0.28", "2.0.27")  # Returns 1 (newer)
compare_versions("2.0.25", "2.0.28")  # Returns -1 (older)
```

### 4. First Run Behavior

On first run (`last_version: null`):
- Posts the **latest** changelog version immediately
- Saves version to state
- This verifies the bot is working correctly

## Setup & Deployment

See **README.md** for detailed setup instructions.

**Quick reference**:
```bash
# Install dependencies
python3 -m pip install --break-system-packages -r requirements.txt

# Configure
cp .env.example .env
nano .env  # Add bot token and channel ID

# Test manually
python3 bot.py

# Deploy as service
sudo cp changelog_bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable changelog_bot.service
sudo systemctl start changelog_bot.service
```

## Service Management

```bash
# Status
systemctl status changelog_bot.service

# Logs (live)
journalctl -u changelog_bot.service -f

# Logs (last 50 lines)
journalctl -u changelog_bot.service -n 50

# Restart
systemctl restart changelog_bot.service

# Stop
systemctl stop changelog_bot.service

# Disable auto-start
systemctl disable changelog_bot.service
```

## Development Notes

### Making Changes

1. Stop the service: `systemctl stop changelog_bot.service`
2. Edit bot.py or other files
3. Test manually: `python3 bot.py`
4. Restart service: `systemctl restart changelog_bot.service`

### Testing New Formatting

To repost the latest changelog for testing:
1. Stop service
2. Edit `state.json`: Set `last_version: null`
3. Restart service
4. Check Telegram channel for new post

### Adjusting Poll Interval

Edit `bot.py`:
```python
CHECK_INTERVAL = 60  # Change to desired seconds
```

Then restart service.

### Dependencies

- **requests**: HTTP library for fetching changelog
- **python-telegram-bot**: Telegram Bot API wrapper
- **python-dotenv**: Environment variable management

All installed with `--break-system-packages` due to Ubuntu 24.04's externally-managed Python environment.

## Troubleshooting

### Bot not posting
- Check service status: `systemctl status changelog_bot.service`
- View logs: `journalctl -u changelog_bot.service -n 50`
- Verify bot token in `.env`
- Ensure bot is admin in channel with "Post Messages" permission

### "Chat not found" error
- Verify channel username in `.env` (include `@`)
- Ensure bot is added to channel as administrator
- Check channel is public or bot has access

### Duplicate posts
- Check `state.json` - should contain last posted version
- If corrupted, reset to `{"last_version": null, "last_check": null}`

### Service won't start
- Check file permissions: `chmod +x bot.py`
- Verify Python path in service file: `/usr/bin/python3`
- Check systemd logs: `journalctl -xe`

## Environment Details

- **VPS**: Hetzner Ubuntu 24.04 (6.8.0-71-generic)
- **Python**: 3.12.3
- **Working Directory**: `/root/code/claude_code_changelog_bot`
- **Service User**: root
- **Log Location**: journalctl (systemd)

## Future Enhancements

Potential improvements:
- Support multiple channels
- Customizable message templates
- Rich formatting with emojis/icons
- Historical changelog posting
- Web dashboard for monitoring
- Database instead of JSON state file
- Environment-specific configs (dev/prod)

## Security Notes

- `.env` file contains bot token - never commit to git
- Bot token has channel posting privileges only
- Running as root user (consider dedicated service user)
- No external API exposure (push-only to Telegram)
