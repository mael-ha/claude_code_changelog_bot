#!/usr/bin/env python3
import os
import re
import json
import time
import logging
from datetime import datetime
from pathlib import Path

import requests
from telegram import Bot
from telegram.constants import ParseMode
from dotenv import load_dotenv

# Configuration
load_dotenv()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID")
CHANGELOG_URL = "https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md"
STATE_FILE = Path(__file__).parent / "state.json"
CHECK_INTERVAL = 60  # 1 minute in seconds

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def fetch_changelog():
    """Fetch the changelog from GitHub."""
    try:
        response = requests.get(CHANGELOG_URL, timeout=10)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        logger.error(f"Failed to fetch changelog: {e}")
        return None


def parse_changelog(content):
    """Parse changelog content and extract versions with their entries."""
    versions = []
    # Match version headers and capture content until next version or EOF
    pattern = r'^## ([\d.]+)\s*\n((?:(?!^## ).*\n?)*)'
    matches = re.finditer(pattern, content, re.MULTILINE)

    for match in matches:
        version = match.group(1)
        entries_text = match.group(2).strip()
        # Extract bullet points
        entries = [line.strip('- ').strip() for line in entries_text.split('\n')
                   if line.strip().startswith('-')]
        versions.append({
            'version': version,
            'entries': entries
        })

    return versions


def compare_versions(v1, v2):
    """Compare two semantic versions. Returns 1 if v1 > v2, -1 if v1 < v2, 0 if equal."""
    parts1 = [int(x) for x in v1.split('.')]
    parts2 = [int(x) for x in v2.split('.')]

    for i in range(max(len(parts1), len(parts2))):
        p1 = parts1[i] if i < len(parts1) else 0
        p2 = parts2[i] if i < len(parts2) else 0
        if p1 > p2:
            return 1
        elif p1 < p2:
            return -1
    return 0


def escape_markdown_v2(text):
    """Escape special characters for Telegram MarkdownV2, converting code to bold."""
    # First, convert backtick code to bold asterisks
    text = re.sub(r'`([^`]+)`', r'*\1*', text)

    # Characters that need escaping in MarkdownV2 (asterisk excluded - used for bold)
    escape_chars = r'_[]()~`>#+-=|{}.!'
    return ''.join(f'\\{char}' if char in escape_chars else char for char in text)


def format_version_message(version_data):
    """Format a version's changelog entries as a Telegram MarkdownV2 message."""
    version = version_data['version']
    entries = version_data['entries']

    # Build message
    message_parts = [
        f"*Claude Code {escape_markdown_v2(version)}*\n"
    ]

    for entry in entries:
        # Escape the entry text while preserving URLs and bold formatting intent
        escaped_entry = escape_markdown_v2(entry)
        message_parts.append(f"• {escaped_entry}")

    return "\n".join(message_parts)


def load_state():
    """Load the last posted version from state file."""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Failed to load state: {e}")

    return {"last_version": None, "last_check": None}


def save_state(version):
    """Save the current version to state file."""
    state = {
        "last_version": version,
        "last_check": datetime.now().isoformat()
    }
    try:
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2)
    except IOError as e:
        logger.error(f"Failed to save state: {e}")


async def post_to_telegram(bot, message):
    """Post a message to the Telegram channel."""
    try:
        await bot.send_message(
            chat_id=TELEGRAM_CHANNEL_ID,
            text=message,
            parse_mode=ParseMode.MARKDOWN_V2
        )
        logger.info("Successfully posted update to Telegram")
        return True
    except Exception as e:
        logger.error(f"Failed to post to Telegram: {e}")
        return False


async def check_and_post_updates():
    """Check for new changelog versions and post them."""
    logger.info("Checking for changelog updates...")

    # Fetch changelog
    content = fetch_changelog()
    if not content:
        return

    # Parse versions
    versions = parse_changelog(content)
    if not versions:
        logger.warning("No versions found in changelog")
        return

    # Get state
    state = load_state()
    last_version = state.get("last_version")

    # If first run, post the latest version and save state
    if last_version is None:
        latest_version_data = versions[0]
        logger.info(f"First run - posting latest version {latest_version_data['version']}")
        bot = Bot(token=TELEGRAM_BOT_TOKEN)
        message = format_version_message(latest_version_data)
        success = await post_to_telegram(bot, message)
        if success:
            save_state(latest_version_data['version'])
        return

    # Find new versions
    new_versions = []
    for version_data in versions:
        version = version_data['version']
        if compare_versions(version, last_version) > 0:
            new_versions.append(version_data)

    # Post new versions (oldest first)
    if new_versions:
        logger.info(f"Found {len(new_versions)} new version(s)")
        bot = Bot(token=TELEGRAM_BOT_TOKEN)

        new_versions.reverse()  # Post oldest to newest
        for version_data in new_versions:
            message = format_version_message(version_data)
            success = await post_to_telegram(bot, message)
            if success:
                save_state(version_data['version'])
                time.sleep(1)  # Brief delay between posts
            else:
                logger.error(f"Failed to post version {version_data['version']}")
                break
    else:
        logger.info("No new versions found")


def main():
    """Main bot loop."""
    logger.info("Claude Code Changelog Bot starting...")

    # Validate configuration
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHANNEL_ID:
        logger.error("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHANNEL_ID in environment")
        return

    # Import asyncio here to avoid issues
    import asyncio

    # Main loop
    while True:
        try:
            asyncio.run(check_and_post_updates())
        except Exception as e:
            logger.error(f"Error in main loop: {e}")

        logger.info(f"Sleeping for {CHECK_INTERVAL} seconds...")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
