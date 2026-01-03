"""
Moderation System - Essential commands for server management.
"""
import discord
from discord import app_commands
from discord.ext import commands
from datetime import timedelta
from typing import Optional
import re

from database import DatabaseManager
from utils.embeds import Embeds
from config import Colors, Emojis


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


class Moderation(commands.Cog):
    """Moderation commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db: DatabaseManager = bot.db

    async def log_action(
        self,
        guild: discord.Guild,
        embed: discord.Embed,
    ) -> None:
        """Log a moderation action to the log channel."""
        guild_data = await self.db.get_guild(guild.id)
        if not guild_data:
            return

        log_channel_id = guild_data.get("log_channel_id")
        if not log_channel_id:
            return

        channel = guild.get_channel(log_channel_id)
        if channel and isinstance(channel, discord.TextChannel):
            try:
                await channel.send(embed=embed)
            except discord.Forbidden:
                pass

    async def dm_user(
        self,
        user: discord.Member | discord.User,
        embed: discord.Embed,
    ) -> bool:
        """Try to DM a user. Returns True if successful."""
        try:
            await user.send(embed=embed)
            return True
        except (discord.Forbidden, discord.HTTPException):
            return False

    @app_commands.command(name="kick", description="Kick a member from the server")
    @app_commands.default_permissions(kick_members=True)
    @app_commands.describe(
        member="Member to kick",
        reason="Reason for the kick",
    )
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Optional[str] = None,
    ) -> None:
        """Kick a member."""
        if not interaction.guild:
            return

        reason = reason or "No reason provided"

        # Check hierarchy
        if member.top_role >= interaction.user.top_role:
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Cannot Kick",
                    "You cannot kick someone with equal or higher role."
                ),
                ephemeral=True,
            )
            return

        if member.top_role >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Cannot Kick",
                    "I cannot kick someone with equal or higher role than me."
                ),
                ephemeral=True,
            )
            return

        # DM user before kick
        dm_embed = Embeds.moderation(
            action="Kicked",
            user=member,
            moderator=interaction.user,
            reason=reason,
        )
        dm_embed.description = f"You have been kicked from **{interaction.guild.name}**."
        await self.dm_user(member, dm_embed)

        # Kick
        await member.kick(reason=f"{interaction.user}: {reason}")

        # Response
        embed = Embeds.moderation(
            action="Kicked",
            user=member,
            moderator=interaction.user,
            reason=reason,
        )
        await interaction.response.send_message(embed=embed)
        await self.log_action(interaction.guild, embed)

    @app_commands.command(name="ban", description="Ban a member from the server")
    @app_commands.default_permissions(ban_members=True)
    @app_commands.describe(
        member="Member to ban",
        reason="Reason for the ban",
        delete_days="Days of messages to delete (0-7)",
    )
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Optional[str] = None,
        delete_days: Optional[int] = 0,
    ) -> None:
        """Ban a member."""
        if not interaction.guild:
            return

        reason = reason or "No reason provided"
        delete_days = max(0, min(7, delete_days or 0))

        # Check hierarchy
        if member.top_role >= interaction.user.top_role:
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Cannot Ban",
                    "You cannot ban someone with equal or higher role."
                ),
                ephemeral=True,
            )
            return

        if member.top_role >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Cannot Ban",
                    "I cannot ban someone with equal or higher role than me."
                ),
                ephemeral=True,
            )
            return

        # DM user before ban
        dm_embed = Embeds.moderation(
            action="Banned",
            user=member,
            moderator=interaction.user,
            reason=reason,
        )
        dm_embed.description = f"You have been banned from **{interaction.guild.name}**."
        await self.dm_user(member, dm_embed)

        # Ban
        await member.ban(
            reason=f"{interaction.user}: {reason}",
            delete_message_days=delete_days,
        )

        # Response
        embed = Embeds.moderation(
            action="Banned",
            user=member,
            moderator=interaction.user,
            reason=reason,
        )
        await interaction.response.send_message(embed=embed)
        await self.log_action(interaction.guild, embed)

    @app_commands.command(name="unban", description="Unban a user")
    @app_commands.default_permissions(ban_members=True)
    @app_commands.describe(user_id="User ID to unban")
    async def unban(
        self,
        interaction: discord.Interaction,
        user_id: str,
    ) -> None:
        """Unban a user by ID."""
        if not interaction.guild:
            return

        try:
            uid = int(user_id)
        except ValueError:
            await interaction.response.send_message(
                embed=Embeds.error("Invalid ID", "Please provide a valid user ID."),
                ephemeral=True,
            )
            return

        try:
            user = await self.bot.fetch_user(uid)
            await interaction.guild.unban(user, reason=f"Unbanned by {interaction.user}")
            await interaction.response.send_message(
                embed=Embeds.success("Unbanned", f"**{user}** has been unbanned.")
            )
        except discord.NotFound:
            await interaction.response.send_message(
                embed=Embeds.error("Not Found", "User not found or not banned."),
                ephemeral=True,
            )

    @app_commands.command(name="mute", description="Timeout a member")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(
        member="Member to mute",
        duration="Duration (e.g., 1h, 30m, 2d)",
        reason="Reason for the mute",
    )
    async def mute(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        duration: str,
        reason: Optional[str] = None,
    ) -> None:
        """Timeout a member."""
        if not interaction.guild:
            return

        reason = reason or "No reason provided"
        delta = parse_duration(duration)

        if not delta:
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Invalid Duration",
                    "Use format like `1h`, `30m`, `2d`"
                ),
                ephemeral=True,
            )
            return

        # Max timeout is 28 days
        if delta > timedelta(days=28):
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Duration Too Long",
                    "Maximum timeout duration is 28 days."
                ),
                ephemeral=True,
            )
            return

        # Check hierarchy
        if member.top_role >= interaction.user.top_role:
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Cannot Mute",
                    "You cannot mute someone with equal or higher role."
                ),
                ephemeral=True,
            )
            return

        # Timeout
        await member.timeout(delta, reason=f"{interaction.user}: {reason}")

        # Response
        embed = Embeds.moderation(
            action="Muted",
            user=member,
            moderator=interaction.user,
            reason=reason,
        )
        embed.add_field(name="Duration", value=duration, inline=True)
        await interaction.response.send_message(embed=embed)
        await self.log_action(interaction.guild, embed)

    @app_commands.command(name="unmute", description="Remove timeout from a member")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="Member to unmute")
    async def unmute(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
    ) -> None:
        """Remove timeout from a member."""
        if not member.is_timed_out():
            await interaction.response.send_message(
                embed=Embeds.warning("Not Muted", f"{member.mention} is not muted."),
                ephemeral=True,
            )
            return

        await member.timeout(None, reason=f"Unmuted by {interaction.user}")
        await interaction.response.send_message(
            embed=Embeds.success("Unmuted", f"{member.mention} has been unmuted.")
        )

    @app_commands.command(name="clear", description="Delete messages")
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(amount="Number of messages to delete (1-100)")
    async def clear(
        self,
        interaction: discord.Interaction,
        amount: int,
    ) -> None:
        """Delete messages from the channel."""
        if not isinstance(interaction.channel, discord.TextChannel):
            return

        amount = max(1, min(100, amount))

        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=amount)

        await interaction.followup.send(
            embed=Embeds.success("Messages Deleted", f"Deleted **{len(deleted)}** messages."),
            ephemeral=True,
        )

    @app_commands.command(name="warn", description="Warn a member")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(
        member="Member to warn",
        reason="Reason for the warning",
    )
    async def warn(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str,
    ) -> None:
        """Warn a member."""
        if not interaction.guild:
            return

        warning_id = await self.db.add_warning(
            interaction.guild.id,
            member.id,
            interaction.user.id,
            reason,
        )

        warnings = await self.db.get_warnings(interaction.guild.id, member.id)
        warning_count = len(warnings)

        embed = Embeds.moderation(
            action="Warned",
            user=member,
            moderator=interaction.user,
            reason=reason,
        )
        embed.add_field(name="Warning ID", value=f"#{warning_id}", inline=True)
        embed.add_field(name="Total Warnings", value=str(warning_count), inline=True)

        await interaction.response.send_message(embed=embed)

        # DM user
        dm_embed = discord.Embed(
            title=f"{Emojis.WARNING} Warning",
            description=f"You have been warned in **{interaction.guild.name}**.",
            color=Colors.WARNING,
        )
        dm_embed.add_field(name="Reason", value=reason, inline=False)
        dm_embed.add_field(name="Total Warnings", value=str(warning_count), inline=True)
        await self.dm_user(member, dm_embed)

        await self.log_action(interaction.guild, embed)

    @app_commands.command(name="warnings", description="View warnings for a member")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="Member to check warnings for")
    async def warnings(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
    ) -> None:
        """View all warnings for a member."""
        if not interaction.guild:
            return

        warnings = await self.db.get_warnings(interaction.guild.id, member.id)

        if not warnings:
            await interaction.response.send_message(
                embed=Embeds.info("No Warnings", f"{member.mention} has no warnings."),
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title=f"{Emojis.WARNING} Warnings for {member}",
            description=f"**{len(warnings)}** warning(s)",
            color=Colors.WARNING,
        )
        embed.set_thumbnail(url=member.display_avatar.url)

        for warn in warnings[:10]:  # Show max 10
            moderator = interaction.guild.get_member(warn["moderator_id"])
            mod_name = moderator.name if moderator else f"ID: {warn['moderator_id']}"
            embed.add_field(
                name=f"#{warn['id']} - {warn['created_at'][:10]}",
                value=f"**Reason:** {warn['reason']}\n**By:** {mod_name}",
                inline=False,
            )

        if len(warnings) > 10:
            embed.set_footer(text=f"Showing 10 of {len(warnings)} warnings")

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="clearwarnings", description="Clear all warnings for a member")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(member="Member to clear warnings for")
    async def clearwarnings(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
    ) -> None:
        """Clear all warnings for a member."""
        if not interaction.guild:
            return

        count = await self.db.clear_warnings(interaction.guild.id, member.id)

        if count == 0:
            await interaction.response.send_message(
                embed=Embeds.info("No Warnings", f"{member.mention} has no warnings to clear."),
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                embed=Embeds.success(
                    "Warnings Cleared",
                    f"Cleared **{count}** warning(s) for {member.mention}."
                )
            )

    @app_commands.command(name="setlogchannel", description="Set the moderation log channel")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(channel="Channel for moderation logs")
    async def setlogchannel(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
    ) -> None:
        """Set the log channel for moderation actions."""
        if not interaction.guild:
            return

        await self.db.update_guild(interaction.guild.id, log_channel_id=channel.id)

        await interaction.response.send_message(
            embed=Embeds.success(
                "Log Channel Set",
                f"Moderation logs will be sent to {channel.mention}"
            ),
            ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
