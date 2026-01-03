"""
=============================================================================
BOT CONFIGURATION - EDIT THIS FILE TO CUSTOMIZE FOR EACH CLIENT
=============================================================================
"""
import os
from dotenv import load_dotenv

load_dotenv()

# =============================================================================
# CREDENTIALS (from .env file)
# =============================================================================
TOKEN: str = os.getenv("DISCORD_TOKEN", "")
OWNER_ID: int = int(os.getenv("OWNER_ID", "0"))

# =============================================================================
# BOT BRANDING - CHANGE THESE FOR EACH CLIENT
# =============================================================================
BOT_NAME: str = "ModularBot"
BOT_VERSION: str = "1.0.0"
SUPPORT_SERVER: str = "https://discord.gg/yoursupport"

# =============================================================================
# EMBED COLORS - CUSTOMIZE FOR CLIENT'S BRAND
# =============================================================================
class Colors:
    PRIMARY: int = 0x5865F2    # Main brand color (Discord Blurple)
    SUCCESS: int = 0x57F287    # Green - for success messages
    ERROR: int = 0xED4245      # Red - for errors
    WARNING: int = 0xFEE75C    # Yellow - for warnings
    INFO: int = 0x5865F2       # Blue - for info
    TICKET: int = 0x2B2D31     # Dark - for tickets
    GIVEAWAY: int = 0xEB459E   # Pink - for giveaways
    MODERATION: int = 0xF47B67 # Orange - for mod actions

# =============================================================================
# EMBED TEXTS - CUSTOMIZE MESSAGES
# =============================================================================
class Messages:
    # Footer text (appears on all embeds)
    FOOTER: str = "ModularBot • Premium Discord Bot"

    # Welcome messages
    WELCOME_DEFAULT: str = "Welcome {user} to **{server}**! You are member #{count}"

    # Ticket messages
    TICKET_PANEL_TITLE: str = "Support Tickets"
    TICKET_PANEL_DESC: str = "Click the button below to open a support ticket.\nOur team will assist you as soon as possible."
    TICKET_OPENED: str = "Your ticket has been created! Our team will be with you shortly."
    TICKET_CLOSED: str = "This ticket has been closed."

    # Giveaway messages
    GIVEAWAY_ENDED: str = "Giveaway Ended!"
    GIVEAWAY_WIN: str = "Congratulations {winners}! You won **{prize}**!"
    GIVEAWAY_NO_WINNER: str = "No valid participants. Giveaway cancelled."

# =============================================================================
# DATABASE
# =============================================================================
DATABASE_PATH: str = "data/bot.db"

# =============================================================================
# EMOJIS - CUSTOMIZE OR USE DEFAULTS
# =============================================================================
class Emojis:
    SUCCESS: str = ""
    ERROR: str = ""
    WARNING: str = ""
    INFO: str = ""
    TICKET: str = ""
    GIVEAWAY: str = ""
    LOADING: str = ""
    MEMBER: str = ""
    MODERATOR: str = ""

# =============================================================================
# LOGGING
# =============================================================================
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"
