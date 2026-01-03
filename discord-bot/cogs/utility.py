"""
Utility Commands - Essential info commands.
"""
import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime

from utils.embeds import Embeds
from config import Colors, Emojis, BOT_NAME, BOT_VERSION


class Utility(commands.Cog):
    """Utility commands for information."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="ping", description="Check bot latency")
    async def ping(self, interaction: discord.Interaction) -> None:
        """Show bot latency."""
        latency = round(self.bot.latency * 1000)

        embed = discord.Embed(
            title=f"{Emojis.INFO} Pong!",
            description=f"**Latency:** {latency}ms",
            color=Colors.SUCCESS if latency < 200 else Colors.WARNING,
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="serverinfo", description="Get server information")
    async def serverinfo(self, interaction: discord.Interaction) -> None:
        """Show server information."""
        if not interaction.guild:
            return

        embed = Embeds.server_info(interaction.guild)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="userinfo", description="Get user information")
    @app_commands.describe(member="User to get info about (defaults to you)")
    async def userinfo(
        self,
        interaction: discord.Interaction,
        member: discord.Member = None,
    ) -> None:
        """Show user information."""
        member = member or interaction.user
        if not isinstance(member, discord.Member):
            return

        embed = Embeds.user_info(member)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="avatar", description="Get user's avatar")
    @app_commands.describe(member="User to get avatar of (defaults to you)")
    async def avatar(
        self,
        interaction: discord.Interaction,
        member: discord.Member = None,
    ) -> None:
        """Show user's avatar."""
        member = member or interaction.user
        if not isinstance(member, discord.Member):
            return

        embed = discord.Embed(
            title=f"{member}'s Avatar",
            color=member.color if member.color != discord.Color.default() else Colors.PRIMARY,
        )
        embed.set_image(url=member.display_avatar.url)
        embed.add_field(
            name="Links",
            value=f"[PNG]({member.display_avatar.replace(format='png').url}) | "
                  f"[JPG]({member.display_avatar.replace(format='jpg').url}) | "
                  f"[WEBP]({member.display_avatar.replace(format='webp').url})",
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="invite", description="Get bot invite link")
    async def invite(self, interaction: discord.Interaction) -> None:
        """Show bot invite link."""
        invite_url = f"https://discord.com/api/oauth2/authorize?client_id={self.bot.user.id}&permissions=8&scope=bot%20applications.commands"

        embed = discord.Embed(
            title=f"{Emojis.INFO} Invite {BOT_NAME}",
            description=f"Click the button below to invite me to your server!",
            color=Colors.PRIMARY,
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        view = discord.ui.View()
        view.add_item(
            discord.ui.Button(
                label="Invite Bot",
                style=discord.ButtonStyle.link,
                url=invite_url,
                emoji="",
            )
        )

        await interaction.response.send_message(embed=embed, view=view)

    @app_commands.command(name="botinfo", description="Get bot information")
    async def botinfo(self, interaction: discord.Interaction) -> None:
        """Show bot information."""
        embed = discord.Embed(
            title=f"{Emojis.INFO} {BOT_NAME}",
            description="A professional, modular Discord bot.",
            color=Colors.PRIMARY,
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        embed.add_field(name="Version", value=BOT_VERSION, inline=True)
        embed.add_field(name="Servers", value=str(len(self.bot.guilds)), inline=True)
        embed.add_field(
            name="Users",
            value=str(sum(g.member_count or 0 for g in self.bot.guilds)),
            inline=True,
        )
        embed.add_field(
            name="Latency",
            value=f"{round(self.bot.latency * 1000)}ms",
            inline=True,
        )
        embed.add_field(name="Library", value="discord.py", inline=True)
        embed.add_field(name="Python", value="3.11+", inline=True)

        embed.set_footer(text="Made with  by a professional developer")

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="membercount", description="Get server member count")
    async def membercount(self, interaction: discord.Interaction) -> None:
        """Show server member count."""
        if not interaction.guild:
            return

        total = interaction.guild.member_count or 0
        humans = len([m for m in interaction.guild.members if not m.bot])
        bots = total - humans

        embed = discord.Embed(
            title=f"{Emojis.MEMBER} Member Count",
            color=Colors.PRIMARY,
        )
        embed.add_field(name="Total", value=str(total), inline=True)
        embed.add_field(name="Humans", value=str(humans), inline=True)
        embed.add_field(name="Bots", value=str(bots), inline=True)

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Utility(bot))
