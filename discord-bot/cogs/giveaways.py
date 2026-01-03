"""
Giveaway System - Viral feature that attracts servers.
"""
import discord
from discord import app_commands
from discord.ext import commands, tasks
from datetime import datetime, timedelta
from typing import Optional
import random
import re

from database import DatabaseManager
from utils.embeds import Embeds
from config import Colors, Emojis, Messages


def parse_duration(duration: str) -> Optional[timedelta]:
    """Parse duration string like '1h', '30m', '2d' to timedelta."""
    pattern = r"^(\d+)([smhd])$"
    match = re.match(pattern, duration.lower())
    if not match:
        return None

    value = int(match.group(1))
    unit = match.group(2)

    units = {
        "s": timedelta(seconds=value),
        "m": timedelta(minutes=value),
        "h": timedelta(hours=value),
        "d": timedelta(days=value),
    }

    return units.get(unit)


class GiveawayView(discord.ui.View):
    """Giveaway participation view."""

    def __init__(self, cog: "Giveaways"):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Enter",
        style=discord.ButtonStyle.success,
        emoji=Emojis.GIVEAWAY,
        custom_id="giveaway:enter",
    )
    async def enter_giveaway(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self.cog.toggle_participation(interaction)


class Giveaways(commands.Cog):
    """Giveaway system with button participation."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db: DatabaseManager = bot.db

    async def cog_load(self) -> None:
        """Register persistent views and start check loop."""
        self.bot.add_view(GiveawayView(self))
        self.check_giveaways.start()

    async def cog_unload(self) -> None:
        """Stop check loop."""
        self.check_giveaways.cancel()

    @tasks.loop(seconds=30)
    async def check_giveaways(self) -> None:
        """Check for ended giveaways."""
        giveaways = await self.db.get_active_giveaways()
        now = datetime.utcnow()

        for giveaway in giveaways:
            ends_at = datetime.fromisoformat(giveaway["ends_at"])
            if now >= ends_at:
                await self.end_giveaway(giveaway)

    @check_giveaways.before_loop
    async def before_check_giveaways(self) -> None:
        await self.bot.wait_until_ready()

    async def toggle_participation(self, interaction: discord.Interaction) -> None:
        """Toggle user participation in giveaway."""
        giveaway = await self.db.get_giveaway(interaction.message.id)
        if not giveaway:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "This giveaway no longer exists."),
                ephemeral=True,
            )
            return

        if giveaway["ended"]:
            await interaction.response.send_message(
                embed=Embeds.warning("Giveaway Ended", "This giveaway has already ended."),
                ephemeral=True,
            )
            return

        # Try to add participant
        added = await self.db.add_giveaway_participant(giveaway["id"], interaction.user.id)

        if added:
            await interaction.response.send_message(
                embed=Embeds.success(
                    "Entered!",
                    f"You have entered the giveaway for **{giveaway['prize']}**!"
                ),
                ephemeral=True,
            )
        else:
            # Already participating - remove them
            await self.db.remove_giveaway_participant(giveaway["id"], interaction.user.id)
            await interaction.response.send_message(
                embed=Embeds.info("Left Giveaway", "You have left the giveaway."),
                ephemeral=True,
            )

        # Update participant count
        participants = await self.db.get_giveaway_participants(giveaway["id"])
        await self.update_giveaway_embed(interaction.message, giveaway, len(participants))

    async def update_giveaway_embed(
        self, message: discord.Message, giveaway: dict, participant_count: int
    ) -> None:
        """Update the giveaway embed with new participant count."""
        try:
            guild = message.guild
            if not guild:
                return

            host = guild.get_member(giveaway["host_id"])
            if not host:
                return

            ends_at = datetime.fromisoformat(giveaway["ends_at"])
            embed = Embeds.giveaway(
                prize=giveaway["prize"],
                host=host,
                ends_at=ends_at,
                winners_count=giveaway["winners_count"],
                participant_count=participant_count,
            )
            await message.edit(embed=embed)
        except discord.HTTPException:
            pass

    async def end_giveaway(self, giveaway: dict) -> None:
        """End a giveaway and pick winners."""
        await self.db.end_giveaway(giveaway["message_id"])

        try:
            channel = self.bot.get_channel(giveaway["channel_id"])
            if not channel or not isinstance(channel, discord.TextChannel):
                return

            message = await channel.fetch_message(giveaway["message_id"])

            participants = await self.db.get_giveaway_participants(giveaway["id"])

            winners: list[discord.Member] = []
            if participants:
                winner_count = min(giveaway["winners_count"], len(participants))
                winner_ids = random.sample(participants, winner_count)

                for winner_id in winner_ids:
                    member = channel.guild.get_member(winner_id)
                    if member:
                        winners.append(member)

            # Update embed
            embed = Embeds.giveaway_ended(giveaway["prize"], winners)
            await message.edit(embed=embed, view=None)

            # Announce winners
            if winners:
                winner_mentions = ", ".join(w.mention for w in winners)
                await channel.send(
                    f"{Emojis.GIVEAWAY} Congratulations {winner_mentions}! "
                    f"You won **{giveaway['prize']}**!"
                )
            else:
                await channel.send(
                    f"{Emojis.WARNING} No valid participants for the giveaway."
                )

        except discord.HTTPException:
            pass

    @app_commands.command(name="giveaway", description="Start a giveaway")
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(
        duration="Duration (e.g., 1h, 30m, 2d)",
        prize="What you're giving away",
        winners="Number of winners (default: 1)",
    )
    async def giveaway(
        self,
        interaction: discord.Interaction,
        duration: str,
        prize: str,
        winners: Optional[int] = 1,
    ) -> None:
        """Start a new giveaway."""
        if not interaction.guild or not isinstance(interaction.channel, discord.TextChannel):
            return

        delta = parse_duration(duration)
        if not delta:
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Invalid Duration",
                    "Use format like `1h`, `30m`, `2d`\n"
                    "s = seconds, m = minutes, h = hours, d = days"
                ),
                ephemeral=True,
            )
            return

        if winners < 1 or winners > 20:
            await interaction.response.send_message(
                embed=Embeds.error("Invalid Winners", "Winners must be between 1 and 20."),
                ephemeral=True,
            )
            return

        await interaction.response.defer()

        ends_at = datetime.utcnow() + delta

        embed = Embeds.giveaway(
            prize=prize,
            host=interaction.user,
            ends_at=ends_at,
            winners_count=winners,
            participant_count=0,
        )

        message = await interaction.channel.send(embed=embed, view=GiveawayView(self))

        await self.db.create_giveaway(
            guild_id=interaction.guild.id,
            channel_id=interaction.channel.id,
            message_id=message.id,
            host_id=interaction.user.id,
            prize=prize,
            winners_count=winners,
            ends_at=ends_at,
        )

        await interaction.followup.send(
            embed=Embeds.success("Giveaway Started!", f"Giveaway created in this channel."),
            ephemeral=True,
        )

    @app_commands.command(name="giveaway-end", description="End a giveaway early")
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(message_id="ID of the giveaway message")
    async def giveaway_end(
        self, interaction: discord.Interaction, message_id: str
    ) -> None:
        """End a giveaway early."""
        try:
            msg_id = int(message_id)
        except ValueError:
            await interaction.response.send_message(
                embed=Embeds.error("Invalid ID", "Please provide a valid message ID."),
                ephemeral=True,
            )
            return

        giveaway = await self.db.get_giveaway(msg_id)
        if not giveaway:
            await interaction.response.send_message(
                embed=Embeds.error("Not Found", "No giveaway found with that message ID."),
                ephemeral=True,
            )
            return

        if giveaway["ended"]:
            await interaction.response.send_message(
                embed=Embeds.warning("Already Ended", "This giveaway has already ended."),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)
        await self.end_giveaway(giveaway)

        await interaction.followup.send(
            embed=Embeds.success("Giveaway Ended", "The giveaway has been ended."),
            ephemeral=True,
        )

    @app_commands.command(name="giveaway-reroll", description="Reroll giveaway winners")
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(message_id="ID of the giveaway message")
    async def giveaway_reroll(
        self, interaction: discord.Interaction, message_id: str
    ) -> None:
        """Reroll winners for an ended giveaway."""
        if not interaction.guild or not isinstance(interaction.channel, discord.TextChannel):
            return

        try:
            msg_id = int(message_id)
        except ValueError:
            await interaction.response.send_message(
                embed=Embeds.error("Invalid ID", "Please provide a valid message ID."),
                ephemeral=True,
            )
            return

        giveaway = await self.db.get_giveaway(msg_id)
        if not giveaway:
            await interaction.response.send_message(
                embed=Embeds.error("Not Found", "No giveaway found with that message ID."),
                ephemeral=True,
            )
            return

        if not giveaway["ended"]:
            await interaction.response.send_message(
                embed=Embeds.warning("Still Active", "This giveaway hasn't ended yet."),
                ephemeral=True,
            )
            return

        participants = await self.db.get_giveaway_participants(giveaway["id"])
        if not participants:
            await interaction.response.send_message(
                embed=Embeds.error("No Participants", "No participants to reroll."),
                ephemeral=True,
            )
            return

        winner_id = random.choice(participants)
        member = interaction.guild.get_member(winner_id)

        if member:
            await interaction.response.send_message(
                f"{Emojis.GIVEAWAY} New winner: {member.mention}! "
                f"Congratulations, you won **{giveaway['prize']}**!"
            )
        else:
            await interaction.response.send_message(
                embed=Embeds.warning(
                    "Winner Left",
                    "The rerolled winner is no longer in the server. Try again."
                ),
                ephemeral=True,
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Giveaways(bot))
