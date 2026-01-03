# ModularBot - Professional Discord Bot

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![discord.py](https://img.shields.io/badge/discord.py-2.3+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Status](https://img.shields.io/badge/Status-Production%20Ready-success.svg)

A **professional, modular Discord bot** with Tickets, Giveaways, Welcome System, Moderation, and more. Built for production with clean code and easy customization.

---

## Features

### Ticket System
- **Button-based ticket creation** - Clean panel with "Open Ticket" button
- **Private channels** - Automatic permission setup
- **Claim system** - Staff can claim tickets
- **Transcripts** - Automatic transcript sent via DM when closed
- **Add/Remove users** - Flexible ticket management

### Giveaway System
- **Button participation** - Users click to enter
- **Live countdown** - Shows time remaining
- **Multiple winners** - Support for 1-20 winners
- **Reroll** - Pick new winners if needed
- **Auto-end** - Automatically picks winners when time's up

### Welcome System
- **Custom messages** - Use variables: `{user}`, `{server}`, `{count}`
- **Auto-role** - Automatically assign roles to new members
- **Verification panel** - Button-based verification with role assignment
- **Beautiful embeds** - Professional welcome messages with avatars

### Moderation
- `/kick` - Kick members with logging
- `/ban` - Ban members with message deletion
- `/mute` - Timeout with custom duration
- `/warn` - Warning system with database storage
- `/warnings` - View user warnings
- `/clear` - Bulk delete messages
- **DM notifications** - Users receive DM with action details
- **Mod logs** - All actions logged to a channel

### Fun Commands
- `/8ball` - Magic 8ball
- `/coinflip` - Heads or tails
- `/roll` - Dice roller (supports notation like 2d6)
- `/rps` - Rock Paper Scissors
- `/choose` - Random choice picker
- `/rate` - Rate anything

### Utility
- `/serverinfo` - Server statistics
- `/userinfo` - User information
- `/avatar` - View user avatars
- `/membercount` - Member statistics
- `/ping` - Bot latency
- `/invite` - Bot invite link
- `/botinfo` - Bot statistics

---

## Quick Start

### 1. Clone & Install

```bash
# Clone the repository
git clone <your-repo-url>
cd discord-bot

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure

```bash
# Copy example config
cp .env.example .env

# Edit .env with your token
# DISCORD_TOKEN=your_bot_token_here
# OWNER_ID=your_discord_id
```

### 3. Run

```bash
python bot.py
```

---

## Commands

| Category | Command | Description |
|----------|---------|-------------|
| **Tickets** | `/ticket-setup` | Set up ticket panel |
| | `/add-user` | Add user to ticket |
| | `/remove-user` | Remove user from ticket |
| **Giveaways** | `/giveaway` | Start a giveaway |
| | `/giveaway-end` | End giveaway early |
| | `/giveaway-reroll` | Reroll winners |
| **Welcome** | `/welcome-setup` | Configure welcome messages |
| | `/welcome-test` | Preview welcome message |
| | `/verify-setup` | Set up verification panel |
| **Moderation** | `/kick` | Kick a member |
| | `/ban` | Ban a member |
| | `/unban` | Unban a user |
| | `/mute` | Timeout a member |
| | `/unmute` | Remove timeout |
| | `/warn` | Warn a member |
| | `/warnings` | View warnings |
| | `/clearwarnings` | Clear user warnings |
| | `/clear` | Delete messages |
| | `/setlogchannel` | Set mod log channel |
| **Fun** | `/8ball` | Ask the magic 8ball |
| | `/coinflip` | Flip a coin |
| | `/roll` | Roll dice |
| | `/rps` | Rock Paper Scissors |
| | `/choose` | Choose between options |
| | `/rate` | Rate something |
| **Utility** | `/serverinfo` | Server information |
| | `/userinfo` | User information |
| | `/avatar` | Get user avatar |
| | `/membercount` | Member count |
| | `/ping` | Bot latency |
| | `/invite` | Invite link |
| | `/botinfo` | Bot information |

---

## Customization

All customization is done in **`config.py`**:

### Colors
```python
class Colors:
    PRIMARY: int = 0x5865F2    # Your brand color
    SUCCESS: int = 0x57F287    # Green
    ERROR: int = 0xED4245      # Red
    ...
```

### Messages
```python
class Messages:
    FOOTER: str = "YourBot • Premium Discord Bot"
    WELCOME_DEFAULT: str = "Welcome {user} to **{server}**!"
    ...
```

### Emojis
```python
class Emojis:
    SUCCESS: str = ""
    ERROR: str = ""
    ...
```

---

## Project Structure

```
discord-bot/
├── bot.py              # Main entry point
├── config.py           # All customization here
├── requirements.txt    # Dependencies
├── .env.example        # Environment template
├── cogs/
│   ├── tickets.py      # Ticket system
│   ├── giveaways.py    # Giveaway system
│   ├── welcome.py      # Welcome & verification
│   ├── moderation.py   # Mod commands
│   ├── utility.py      # Info commands
│   └── fun.py          # Fun commands
├── database/
│   └── db_manager.py   # SQLite async manager
└── utils/
    ├── embeds.py       # Pre-designed embeds
    └── views.py        # Button components
```

---

## Requirements

- Python 3.11+
- discord.py 2.3+
- aiosqlite
- python-dotenv

---

## Bot Permissions

Required permissions for full functionality:
- Manage Channels (tickets)
- Manage Roles (auto-role, verification)
- Kick Members
- Ban Members
- Moderate Members (timeout)
- Manage Messages (clear)
- Send Messages
- Embed Links
- Attach Files
- Read Message History

**Recommended:** Use Administrator permission for simplicity.

---

## Support

Need a custom Discord bot? **I'm available for hire!**

- Custom features
- Hosting setup
- Priority support
- Modifications and extensions

**[Hire me on Fiverr](https://fiverr.com/yourusername)** | **[Discord Support Server](https://discord.gg/yoursupport)**

---

## License

MIT License - Feel free to use and modify for your projects.

---

Made with by a Professional Developer
