"""
Welcome System - Beautiful welcome messages with auto-role.
"""
import discord
from discord import app_commands
from discord.ext import commands
from typing import Optional

from database import DatabaseManager
from utils.embeds import Embeds
from config import Colors, Emojis, Messages


class WelcomeVerifyView(discord.ui.View):
    """Verification button for welcome system."""

    def __init__(self, cog: "Welcome"):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Verify",
        style=discord.ButtonStyle.success,
        emoji="",
        custom_id="welcome:verify",
    )
    async def verify(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self.cog.verify_member(interaction)


class Welcome(commands.Cog):
    """Welcome system with customizable messages."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db: DatabaseManager = bot.db

    async def cog_load(self) -> None:
        """Register persistent views on cog load."""
        self.bot.add_view(WelcomeVerifyView(self))

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        """Send welcome message when a member joins."""
        guild_data = await self.db.get_guild(member.guild.id)
        if not guild_data:
            return

        welcome_channel_id = guild_data.get("welcome_channel_id")
        if not welcome_channel_id:
            return

        channel = member.guild.get_channel(welcome_channel_id)
        if not channel or not isinstance(channel, discord.TextChannel):
            return

        # Get custom message or use default
        message = guild_data.get("welcome_message") or Messages.WELCOME_DEFAULT

        embed = Embeds.welcome(
            member=member,
            message=message,
            member_count=member.guild.member_count,
        )

        await channel.send(embed=embed)

        # Auto-assign role if configured (non-verification)
        welcome_role_id = guild_data.get("welcome_role_id")
        if welcome_role_id:
            role = member.guild.get_role(welcome_role_id)
            if role:
                try:
                    await member.add_roles(role, reason="Auto-role on join")
                except discord.Forbidden:
                    pass

    async def verify_member(self, interaction: discord.Interaction) -> None:
        """Handle verification button click."""
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return

        guild_data = await self.db.get_guild(interaction.guild.id)
        if not guild_data:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "Verification not set up."),
                ephemeral=True,
            )
            return

        verify_role_id = guild_data.get("welcome_role_id")
        if not verify_role_id:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "No verification role configured."),
                ephemeral=True,
            )
            return

        role = interaction.guild.get_role(verify_role_id)
        if not role:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "Verification role not found."),
                ephemeral=True,
            )
            return

        if role in interaction.user.roles:
            await interaction.response.send_message(
                embed=Embeds.warning("Already Verified", "You are already verified!"),
                ephemeral=True,
            )
            return

        try:
            await interaction.user.add_roles(role, reason="Verification")
            await interaction.response.send_message(
                embed=Embeds.success(
                    "Verified!",
                    f"You now have the {role.mention} role. Welcome!"
                ),
                ephemeral=True,
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "I don't have permission to assign roles."),
                ephemeral=True,
            )

    @app_commands.command(name="welcome-setup", description="Set up the welcome system")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        channel="Channel for welcome messages",
        message="Custom welcome message (use {user}, {server}, {count})",
        auto_role="Role to give new members automatically",
    )
    async def welcome_setup(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        message: Optional[str] = None,
        auto_role: Optional[discord.Role] = None,
    ) -> None:
        """Set up welcome messages."""
        if not interaction.guild:
            return

        await self.db.update_guild(
            interaction.guild.id,
            welcome_channel_id=channel.id,
            welcome_message=message,
            welcome_role_id=auto_role.id if auto_role else None,
        )

        response = f"Welcome channel set to {channel.mention}"
        if message:
            response += f"\nCustom message: `{message}`"
        if auto_role:
            response += f"\nAuto-role: {auto_role.mention}"

        await interaction.response.send_message(
            embed=Embeds.success("Welcome System Configured", response),
            ephemeral=True,
        )

    @app_commands.command(name="welcome-test", description="Test the welcome message")
    @app_commands.default_permissions(administrator=True)
    async def welcome_test(self, interaction: discord.Interaction) -> None:
        """Test the welcome message with yourself."""
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return

        guild_data = await self.db.get_guild(interaction.guild.id)
        if not guild_data or not guild_data.get("welcome_channel_id"):
            await interaction.response.send_message(
                embed=Embeds.error(
                    "Not Configured",
                    "Welcome system is not set up. Use `/welcome-setup` first."
                ),
                ephemeral=True,
            )
            return

        message = guild_data.get("welcome_message") or Messages.WELCOME_DEFAULT

        embed = Embeds.welcome(
            member=interaction.user,
            message=message,
            member_count=interaction.guild.member_count,
        )

        await interaction.response.send_message(
            content="**Preview:**",
            embed=embed,
            ephemeral=True,
        )

    @app_commands.command(name="verify-setup", description="Set up verification panel")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        channel="Channel to send verification panel",
        role="Role to give when verified",
        message="Custom message for the verification panel",
    )
    async def verify_setup(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        role: discord.Role,
        message: Optional[str] = None,
    ) -> None:
        """Set up a verification panel with button."""
        if not interaction.guild:
            return

        await self.db.update_guild(
            interaction.guild.id,
            welcome_role_id=role.id,
        )

        embed = discord.Embed(
            title=f"{Emojis.SUCCESS} Verification Required",
            description=message or "Click the button below to verify and gain access to the server.",
            color=Colors.SUCCESS,
        )
        embed.set_footer(text="Click the button to get verified!")

        await channel.send(embed=embed, view=WelcomeVerifyView(self))

        await interaction.response.send_message(
            embed=Embeds.success(
                "Verification Panel Created",
                f"Panel sent to {channel.mention}\nVerification role: {role.mention}"
            ),
            ephemeral=True,
        )

    @app_commands.command(name="welcome-disable", description="Disable the welcome system")
    @app_commands.default_permissions(administrator=True)
    async def welcome_disable(self, interaction: discord.Interaction) -> None:
        """Disable welcome messages."""
        if not interaction.guild:
            return

        await self.db.update_guild(
            interaction.guild.id,
            welcome_channel_id=None,
            welcome_message=None,
            welcome_role_id=None,
        )

        await interaction.response.send_message(
            embed=Embeds.success("Welcome System Disabled", "Welcome messages have been disabled."),
            ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Welcome(bot))
