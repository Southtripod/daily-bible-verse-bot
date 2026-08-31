# 📖 Daily Bible Verse Bot (Telegram)

An elegant, feature-packed Telegram Bot built with Python, SQLite, APScheduler, and online/offline scripture engines that sends daily Bible verses with devotional reflections, allows looking up any passage, supports personalized delivery schedules and timezones, topic-based exploration, 1-click bookmarking, and multiple Bible translations.

---

## ✨ Features

- 🖼️ **Sacred Religious & Sermon Wallpapers**: Each daily verse, random verse, and topic exploration is paired with high-resolution Christian religious imagery (church sanctuaries, sermons & pulpits with open Bibles, chapel crosses, cathedral stained glass, altar candles, and classical sacred Christian art — no generic nature scenery). Can be toggled ON/OFF anytime in `/settings`.
- 📖 **Interactive Bible Reader**: Read through all 66 books of the Bible chapter-by-chapter with full pagination, inter-book seamless chapter navigation (⏮ / ⏭), and quick chapter selector grids.
- 📅 **365-Day Daily Bible Reading Plan**: Follow an inspiring daily 3-portion Scripture track (Old Testament, New Testament, and Psalms & Proverbs) with reading streak 🔥 tracking.
- ▶️ **Smart Reading Position Resume**: Remembers each user's last read chapter and track total chapters completed.
- ☀️ **Automated Daily Verse Dispatch**: Sends an uplifting scripture and devotional reflection every morning.
- ⏰ **Personalized Delivery Schedule**: Each user can set their own preferred delivery time (e.g. `07:30`, `08:00`, `21:00`) and timezone offset (e.g. `UTC+3`, `UTC-5`).
- 🔍 **Scripture Lookup**: Search and fetch any Bible chapter or verse on-demand (e.g. `/read John 1`, `/verse John 3:16`, `/verse Psalm 23:1-4`).
- 🌐 **Online & Offline Dual-Engine**:
  - Fetches from free online Bible APIs (`bible-api.com`) with support for multiple translations.
  - Bundled offline curated dataset with 365+ categorized verses and devotional reflections so the bot works even when offline.
- 📚 **Topic & Theme Exploration**: Browse verses categorized by theme (*Faith, Hope, Love, Peace, Strength, Comfort, Wisdom, Joy, Gratitude, Anxiety & Worry, Forgiveness, Protection, Praise*).
- ⭐ **1-Click Bookmark System**: Save your favorite scriptures to your personal bookmark collection directly from any message with one tap.
- 🌐 **Multiple Translations**: Switch easily between *World English Bible (WEB)*, *King James Version (KJV)*, *Bible in Basic English (BBE)*, *Reina-Valera (RVR)*, *Almeida*, and more.
- 👑 **Admin Capabilities**: Broadcast announcements to active subscribers and view real-time subscriber statistics.

---

## 📁 Project Structure

```
daily-bible-verse-bot/
├── .env.example              # Sample environment variables
├── .env                      # Active bot configuration & token
├── requirements.txt          # Python package dependencies
├── pytest.ini                # Pytest configuration
├── main.py                   # Main entry point & Telegram application
├── config.py                 # Configuration manager
├── database.py               # SQLite database (users, subscriptions, bookmarks, reading progress)
├── image_service.py          # Christian & Pinterest aesthetic wallpaper service
├── bible_books.py            # Canonical Bible book metadata, categories & reading plan
├── bible_service.py          # Scripture fetching & formatting engine
├── scheduler.py              # Background dispatch scheduler
├── data/
│   └── curated_verses.json   # Offline curated verse database with reflections
├── handlers/
│   ├── start.py              # /start, /help, and main interactive menu
│   ├── reading.py            # /read, /chapter, /bible, /plan, and interactive reader
│   ├── verse.py              # /today, /verse, /random, /topic, /search
│   ├── subscription.py       # /subscribe, /unsubscribe, /settime, /timezone, /translation, /settings
│   ├── bookmarks.py          # /bookmarks, /save, bookmark toggle callbacks
│   └── admin.py              # /stats, /broadcast, /testdaily
└── tests/
    ├── test_bible_service.py # Tests for scripture engine & offline fallback
    ├── test_database.py      # Tests for SQLite tables & timezone calculations
    ├── test_reading.py       # Tests for Bible reader, chapters, pagination & reading plan
    └── test_scheduler.py     # Tests for automated dispatcher & error handling
```

---

## 🚀 Quick Start Guide

### 1. Obtain a Telegram Bot Token
1. Open Telegram and start a chat with [@BotFather](https://t.me/BotFather).
2. Send `/newbot` and follow the prompts to choose a name and username (e.g. `MyDailyBibleVerseBot`).
3. Copy the HTTP API token provided by BotFather (e.g. `123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ`).

### 2. Configure Environment Variables
Copy `.env.example` to `.env` (if not already done) and insert your bot token:

```bash
# In daily-bible-verse-bot/.env
TELEGRAM_BOT_TOKEN=123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ
DATABASE_PATH=data/bible_bot.db
DEFAULT_DELIVERY_TIME=08:00
DEFAULT_TIMEZONE=UTC
DEFAULT_TRANSLATION=web
ADMIN_USER_IDS=
```

### 3. Test Scripture Engine (No Token Required)
You can verify the scripture engine and offline fallback in your terminal anytime:

```bash
python3 main.py --test-verse
```

### 4. Run the Bot
Start the bot with long-polling:

```bash
python3 main.py
```

---

## 🤖 Bot Commands Reference

| Command | Description |
| :--- | :--- |
| `/start` | Open the main interactive menu and register |
| `/read [book] [ch]` | Open the interactive Bible Reader or read a chapter (e.g. `/read John 1`) |
| `/plan` | View today's 3-portion Bible Reading Plan with streak tracking |
| `/today` or `/daily` | Get today's Verse of the Day with daily reflection |
| `/verse <reference>` | Look up any passage (e.g. `/verse John 3:16` or `/verse Psalm 23:1-4`) |
| `/random` | Get a random inspiring scripture verse |
| `/topic [topic]` | Browse scripture themes (e.g. `/topic Peace` or tap interactive topic buttons) |
| `/search <keyword>` | Search curated verses for specific keywords (e.g. `/search light`) |
| `/bookmarks` | View and manage your saved favorite verses |
| `/save <reference>` | Save a verse directly to your bookmarks |
| `/settings` | Open interactive settings dashboard (time, timezone, translation) |
| `/subscribe` | Enable automated daily morning verse notifications |
| `/unsubscribe` | Pause automated daily notifications |
| `/settime HH:MM` | Set preferred daily delivery time in 24h format (e.g. `/settime 07:30`) |
| `/timezone <offset>` | Set UTC timezone offset (e.g. `/timezone +3` or `/timezone -5`) |
| `/translation <version>` | Choose Bible version (e.g. `/translation kjv` or `/translation web`) |
| `/help` | Show complete command list and instructions |

### Admin Commands (Configured in `ADMIN_USER_IDS`):
- `/stats` — View total registered users, active subscribers, and bookmark counts.
- `/broadcast <message>` — Send an announcement to all active subscribers.
- `/testdaily` — Instantly trigger and deliver today's verse to test formatting.

---

## 🧪 Running Automated Tests

Run the test suite with `pytest`:

```bash
pytest -v
```

All unit and integration tests covering the database layer, scripture search, timezone math, and scheduler will execute.

---

## 🌐 Running as a System Background Service (systemd)

To keep your bot running 24/7 on a Linux server:

1. Create a systemd service file:
```bash
sudo nano /etc/systemd/system/bible-bot.service
```

2. Add the configuration:
```ini
[Unit]
Description=Daily Bible Verse Telegram Bot
After=network.target

[Service]
Type=simple
User=ezana
WorkingDirectory=/home/ezana/daily-bible-verse-bot
ExecStart=/usr/bin/python3 main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

3. Enable and start the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable bible-bot
sudo systemctl start bible-bot
sudo systemctl status bible-bot
```

---

## 🚀 24/7 Free Cloud Hosting (Render + UptimeRobot)

1. **Push your repository to GitHub**:
   - Ensure `keep_alive.py` and `Procfile` are included.

2. **Deploy on Render**:
   - Go to [render.com](https://render.com) and create a **Web Service** connected to your repository.
   - Set **Runtime** to `Python 3` (or Docker).
   - Set **Build Command**: `pip install -r requirements.txt`
   - Set **Start Command**: `python main.py`
   - Add your Environment Variables under **Environment** (e.g. `TELEGRAM_BOT_TOKEN`).

3. **Set up UptimeRobot to Keep it Awake 24/7**:
   - Go to [uptimerobot.com](https://uptimerobot.com) and create a free account.
   - Click **Add New Monitor**.
   - Monitor Type: `HTTP(s)`
   - Friendly Name: `Daily Bible Verse Bot`
   - URL (or IP): `https://your-service-name.onrender.com/` (or `https://your-service-name.onrender.com/health`)
   - Monitoring Interval: `Every 5 minutes`
   - Click **Create Monitor**.

UptimeRobot will ping your Render service every 5 minutes, keeping it active and preventing the free tier from going to sleep!

