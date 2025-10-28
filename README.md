# Claude Code Changelog Bot

A simple Telegram bot that monitors the [Claude Code changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) and posts new releases to a Telegram channel.

## Features

- Checks for new Claude Code releases every 5 minutes
- Posts formatted updates to Telegram channel using MarkdownV2
- Tracks version history to avoid duplicate posts
- Runs as a systemd service with auto-restart
- Lightweight and efficient

## Setup

### 1. Install Dependencies

```bash
cd /root/code/claude_code_changelog_bot
pip3 install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment file and add your credentials:

```bash
cp .env.example .env
nano .env
```

Set these values:
- `TELEGRAM_BOT_TOKEN`: Your bot token from @BotFather
- `TELEGRAM_CHANNEL_ID`: Your channel username (e.g., `@mychannel`) or chat ID (e.g., `-1001234567890`)

**Note**: Make sure your bot is added as an administrator to the channel with permission to post messages.

### 3. Test the Bot

Run manually to test:

```bash
python3 bot.py
```

On first run, it will initialize with the current latest version without posting. To test posting, you can manually edit `state.json` and set `last_version` to an older version (e.g., `"2.0.20"`).

### 4. Install as System Service

Copy the service file to systemd:

```bash
sudo cp changelog_bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable changelog_bot.service
sudo systemctl start changelog_bot.service
```

Check status:

```bash
sudo systemctl status changelog_bot.service
```

View logs:

```bash
sudo journalctl -u changelog_bot.service -f
```

## How It Works

1. **Fetching**: Downloads the CHANGELOG.md from GitHub every 5 minutes
2. **Parsing**: Extracts version numbers and bullet point entries using regex
3. **Comparison**: Compares versions semantically (e.g., 2.0.28 > 2.0.27)
4. **Posting**: Sends formatted messages to Telegram with MarkdownV2
5. **State**: Saves last posted version to `state.json` to prevent duplicates

## File Structure

- `bot.py` - Main bot logic
- `requirements.txt` - Python dependencies
- `.env` - Configuration (not in git)
- `state.json` - Tracks last posted version
- `changelog_bot.service` - Systemd service file
- `README.md` - This file

## Maintenance

### Stop the Service
```bash
sudo systemctl stop changelog_bot.service
```

### Restart the Service
```bash
sudo systemctl restart changelog_bot.service
```

### Update the Bot
```bash
cd /root/code/claude_code_changelog_bot
git pull  # if using git
sudo systemctl restart changelog_bot.service
```

### Reset State
To repost older versions or reset tracking:
```bash
nano state.json  # Edit last_version to desired version or null
sudo systemctl restart changelog_bot.service
```

## Troubleshooting

**Bot not posting**: Check that:
1. Bot token is correct in `.env`
2. Channel ID is correct (include @ for public channels)
3. Bot is admin in the channel with post permissions
4. Check logs: `sudo journalctl -u changelog_bot.service -n 50`

**Permission errors**: Ensure bot.py is executable:
```bash
chmod +x /root/code/claude_code_changelog_bot/bot.py
```
