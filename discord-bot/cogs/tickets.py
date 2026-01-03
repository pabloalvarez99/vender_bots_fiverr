"""
Ticket System - THE #1 FEATURE THAT SELLS ON FIVERR
Professional ticket system with buttons.
"""
import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime
from typing import Optional
import io

from database import DatabaseManager
from utils.embeds import Embeds
from config import Colors, Emojis, Messages


class TicketPanelView(discord.ui.View):
    """Persistent ticket panel view."""

    def __init__(self, cog: "Tickets"):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Open Ticket",
        style=discord.ButtonStyle.primary,
        emoji=Emojis.TICKET,
        custom_id="ticket:open",
    )
    async def open_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self.cog.create_ticket(interaction)


class TicketControlsView(discord.ui.View):
    """Controls shown inside a ticket channel."""

    def __init__(self, cog: "Tickets"):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Close",
        style=discord.ButtonStyle.danger,
        emoji="",
        custom_id="ticket:close",
    )
    async def close_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self.cog.close_ticket(interaction)

    @discord.ui.button(
        label="Claim",
        style=discord.ButtonStyle.secondary,
        emoji="",
        custom_id="ticket:claim",
    )
    async def claim_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self.cog.claim_ticket(interaction)


class Tickets(commands.Cog):
    """Ticket system for support."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db: DatabaseManager = bot.db

    async def cog_load(self) -> None:
        """Register persistent views on cog load."""
        self.bot.add_view(TicketPanelView(self))
        self.bot.add_view(TicketControlsView(self))

    async def create_ticket(self, interaction: discord.Interaction) -> None:
        """Create a new ticket channel for the user."""
        if not interaction.guild:
            return

        await interaction.response.defer(ephemeral=True)

        guild_data = await self.db.get_guild(interaction.guild.id)
        if not guild_data or not guild_data.get("ticket_category_id"):
            await interaction.followup.send(
                embed=Embeds.error(
                    "Setup Required",
                    "Ticket system is not set up. Ask an admin to run `/ticket-setup`."
                ),
                ephemeral=True,
            )
            return

        category = interaction.guild.get_channel(guild_data["ticket_category_id"])
        if not category or not isinstance(category, discord.CategoryChannel):
            await interaction.followup.send(
                embed=Embeds.error("Error", "Ticket category not found."),
                ephemeral=True,
            )
            return

        # Check for existing open ticket
        for channel in category.text_channels:
            if channel.topic and str(interaction.user.id) in channel.topic:
                ticket = await self.db.get_ticket_by_channel(channel.id)
                if ticket and ticket["status"] == "open":
                    await interaction.followup.send(
                        embed=Embeds.warning(
                            "Ticket Exists",
                            f"You already have an open ticket: {channel.mention}"
                        ),
                        ephemeral=True,
                    )
                    return

        # Create ticket channel
        ticket_count = await self.db.get_ticket_count(interaction.guild.id) + 1
        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                attach_files=True,
                read_message_history=True,
            ),
            interaction.guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                manage_messages=True,
            ),
        }

        # Add support role if configured
        support_role_id = guild_data.get("ticket_support_role_id")
        if support_role_id:
            support_role = interaction.guild.get_role(support_role_id)
            if support_role:
                overwrites[support_role] = discord.PermissionOverwrite(
                    view_channel=True,
                    send_messages=True,
                    attach_files=True,
                    read_message_history=True,
                )

        channel = await category.create_text_channel(
            name=f"ticket-{ticket_count:04d}",
            topic=f"Ticket by {interaction.user} ({interaction.user.id})",
            overwrites=overwrites,
        )

        # Save ticket to database
        await self.db.create_ticket(
            interaction.guild.id, channel.id, interaction.user.id
        )

        # Send initial message in ticket
        embed = Embeds.ticket_opened(interaction.user)
        await channel.send(
            content=f"{interaction.user.mention}",
            embed=embed,
            view=TicketControlsView(self),
        )

        await interaction.followup.send(
            embed=Embeds.success(
                "Ticket Created",
                f"Your ticket has been created: {channel.mention}"
            ),
            ephemeral=True,
        )

    async def close_ticket(self, interaction: discord.Interaction) -> None:
        """Close a ticket."""
        if not interaction.guild or not isinstance(interaction.channel, discord.TextChannel):
            return

        ticket = await self.db.get_ticket_by_channel(interaction.channel.id)
        if not ticket:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "This is not a ticket channel."),
                ephemeral=True,
            )
            return

        await interaction.response.defer()

        # Generate transcript
        transcript = await self.generate_transcript(interaction.channel)

        # Try to send transcript to ticket creator
        try:
            user = await self.bot.fetch_user(ticket["user_id"])
            await user.send(
                embed=Embeds.info(
                    "Ticket Closed",
                    f"Your ticket in **{interaction.guild.name}** has been closed."
                ),
                file=discord.File(
                    io.BytesIO(transcript.encode()),
                    filename=f"transcript-{interaction.channel.name}.txt"
                ),
            )
        except (discord.Forbidden, discord.HTTPException):
            pass

        # Update database
        await self.db.close_ticket(interaction.channel.id)

        # Send closing message and delete channel
        await interaction.followup.send(
            embed=Embeds.ticket_closed(interaction.user)
        )

        await discord.utils.sleep_until(
            datetime.utcnow().replace(second=datetime.utcnow().second + 5)
        )
        await interaction.channel.delete(reason=f"Ticket closed by {interaction.user}")

    async def claim_ticket(self, interaction: discord.Interaction) -> None:
        """Claim a ticket as a moderator."""
        if not interaction.guild or not isinstance(interaction.channel, discord.TextChannel):
            return

        ticket = await self.db.get_ticket_by_channel(interaction.channel.id)
        if not ticket:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "This is not a ticket channel."),
                ephemeral=True,
            )
            return

        if ticket.get("claimed_by"):
            claimer = interaction.guild.get_member(ticket["claimed_by"])
            await interaction.response.send_message(
                embed=Embeds.warning(
                    "Already Claimed",
                    f"This ticket is already claimed by {claimer.mention if claimer else 'someone'}."
                ),
                ephemeral=True,
            )
            return

        await self.db.claim_ticket(interaction.channel.id, interaction.user.id)
        await interaction.response.send_message(
            embed=Embeds.success(
                "Ticket Claimed",
                f"{interaction.user.mention} is now handling this ticket."
            )
        )

    async def generate_transcript(self, channel: discord.TextChannel) -> str:
        """Generate a text transcript of the ticket."""
        lines = [
            f"Transcript for #{channel.name}",
            f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "=" * 50,
            "",
        ]

        async for message in channel.history(limit=500, oldest_first=True):
            timestamp = message.created_at.strftime("%Y-%m-%d %H:%M:%S")
            lines.append(f"[{timestamp}] {message.author}: {message.content}")
            for attachment in message.attachments:
                lines.append(f"  [Attachment: {attachment.filename}]")

        return "\n".join(lines)

    @app_commands.command(name="ticket-setup", description="Set up the ticket system")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        channel="Channel to send the ticket panel",
        category="Category for ticket channels",
        support_role="Role that can see tickets (optional)",
    )
    async def ticket_setup(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        category: discord.CategoryChannel,
        support_role: Optional[discord.Role] = None,
    ) -> None:
        """Set up the ticket system."""
        if not interaction.guild:
            return

        await interaction.response.defer(ephemeral=True)

        # Update database
        await self.db.update_guild(
            interaction.guild.id,
            ticket_category_id=category.id,
            ticket_support_role_id=support_role.id if support_role else None,
        )

        # Send panel
        embed = Embeds.ticket_panel()
        await channel.send(embed=embed, view=TicketPanelView(self))

        await interaction.followup.send(
            embed=Embeds.success(
                "Ticket System Set Up",
                f"Ticket panel sent to {channel.mention}\n"
                f"Tickets will be created in {category.mention}"
                + (f"\nSupport role: {support_role.mention}" if support_role else "")
            ),
            ephemeral=True,
        )

    @app_commands.command(name="add-user", description="Add a user to the ticket")
    @app_commands.default_permissions(manage_channels=True)
    @app_commands.describe(user="User to add to this ticket")
    async def add_user(
        self, interaction: discord.Interaction, user: discord.Member
    ) -> None:
        """Add a user to the current ticket."""
        if not isinstance(interaction.channel, discord.TextChannel):
            return

        ticket = await self.db.get_ticket_by_channel(interaction.channel.id)
        if not ticket:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "This is not a ticket channel."),
                ephemeral=True,
            )
            return

        await interaction.channel.set_permissions(
            user,
            view_channel=True,
            send_messages=True,
            attach_files=True,
            read_message_history=True,
        )

        await interaction.response.send_message(
            embed=Embeds.success("User Added", f"{user.mention} has been added to this ticket.")
        )

    @app_commands.command(name="remove-user", description="Remove a user from the ticket")
    @app_commands.default_permissions(manage_channels=True)
    @app_commands.describe(user="User to remove from this ticket")
    async def remove_user(
        self, interaction: discord.Interaction, user: discord.Member
    ) -> None:
        """Remove a user from the current ticket."""
        if not isinstance(interaction.channel, discord.TextChannel):
            return

        ticket = await self.db.get_ticket_by_channel(interaction.channel.id)
        if not ticket:
            await interaction.response.send_message(
                embed=Embeds.error("Error", "This is not a ticket channel."),
                ephemeral=True,
            )
            return

        await interaction.channel.set_permissions(user, overwrite=None)

        await interaction.response.send_message(
            embed=Embeds.success("User Removed", f"{user.mention} has been removed from this ticket.")
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tickets(bot))
