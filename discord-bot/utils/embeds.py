"""
Pre-designed embeds for consistent, professional look.
"""
import discord
from datetime import datetime
from typing import Optional

from config import Colors, Messages, Emojis, BOT_NAME


class Embeds:
    """Factory class for creating beautiful, consistent embeds."""

    @staticmethod
    def _base(
        title: str,
        description: str,
        color: int,
        thumbnail: Optional[str] = None,
        image: Optional[str] = None,
    ) -> discord.Embed:
        """Create base embed with standard footer."""
        embed = discord.Embed(
            title=title,
            description=description,
            color=color,
            timestamp=datetime.utcnow(),
        )
        embed.set_footer(text=Messages.FOOTER)
        if thumbnail:
            embed.set_thumbnail(url=thumbnail)
        if image:
            embed.set_image(url=image)
        return embed

    @classmethod
    def success(
        cls,
        title: str = "Success",
        description: str = "",
    ) -> discord.Embed:
        """Green success embed."""
        return cls._base(
            title=f"{Emojis.SUCCESS} {title}",
            description=description,
            color=Colors.SUCCESS,
        )

    @classmethod
    def error(
        cls,
        title: str = "Error",
        description: str = "",
    ) -> discord.Embed:
        """Red error embed."""
        return cls._base(
            title=f"{Emojis.ERROR} {title}",
            description=description,
            color=Colors.ERROR,
        )

    @classmethod
    def warning(
        cls,
        title: str = "Warning",
        description: str = "",
    ) -> discord.Embed:
        """Yellow warning embed."""
        return cls._base(
            title=f"{Emojis.WARNING} {title}",
            description=description,
            color=Colors.WARNING,
        )

    @classmethod
    def info(
        cls,
        title: str = "Info",
        description: str = "",
    ) -> discord.Embed:
        """Blue info embed."""
        return cls._base(
            title=f"{Emojis.INFO} {title}",
            description=description,
            color=Colors.INFO,
        )

    @classmethod
    def welcome(
        cls,
        member: discord.Member,
        message: str,
        member_count: int,
    ) -> discord.Embed:
        """Welcome embed with member avatar."""
        formatted_message = message.format(
            user=member.mention,
            server=member.guild.name,
            count=member_count,
        )
        embed = cls._base(
            title=f"{Emojis.MEMBER} Welcome!",
            description=formatted_message,
            color=Colors.PRIMARY,
            thumbnail=member.display_avatar.url,
        )
        embed.set_author(
            name=member.guild.name,
            icon_url=member.guild.icon.url if member.guild.icon else None,
        )
        return embed

    @classmethod
    def ticket_panel(cls) -> discord.Embed:
        """Ticket panel embed."""
        return cls._base(
            title=f"{Emojis.TICKET} {Messages.TICKET_PANEL_TITLE}",
            description=Messages.TICKET_PANEL_DESC,
            color=Colors.TICKET,
        )

    @classmethod
    def ticket_opened(cls, user: discord.Member) -> discord.Embed:
        """Ticket opened embed."""
        embed = cls._base(
            title=f"{Emojis.TICKET} Ticket Opened",
            description=Messages.TICKET_OPENED,
            color=Colors.TICKET,
            thumbnail=user.display_avatar.url,
        )
        embed.add_field(name="Opened by", value=user.mention, inline=True)
        embed.add_field(name="User ID", value=str(user.id), inline=True)
        return embed

    @classmethod
    def ticket_closed(cls, closed_by: discord.Member) -> discord.Embed:
        """Ticket closed embed."""
        embed = cls._base(
            title=f"{Emojis.TICKET} Ticket Closed",
            description=Messages.TICKET_CLOSED,
            color=Colors.ERROR,
        )
        embed.add_field(name="Closed by", value=closed_by.mention, inline=True)
        return embed

    @classmethod
    def giveaway(
        cls,
        prize: str,
        host: discord.Member,
        ends_at: datetime,
        winners_count: int = 1,
        participant_count: int = 0,
    ) -> discord.Embed:
        """Giveaway embed."""
        embed = cls._base(
            title=f"{Emojis.GIVEAWAY} GIVEAWAY",
            description=f"**{prize}**",
            color=Colors.GIVEAWAY,
        )
        embed.add_field(name="Hosted by", value=host.mention, inline=True)
        embed.add_field(name="Winners", value=str(winners_count), inline=True)
        embed.add_field(name="Entries", value=str(participant_count), inline=True)
        embed.add_field(
            name="Ends",
            value=f"<t:{int(ends_at.timestamp())}:R>",
            inline=False,
        )
        return embed

    @classmethod
    def giveaway_ended(
        cls,
        prize: str,
        winners: list[discord.Member],
    ) -> discord.Embed:
        """Giveaway ended embed."""
        if winners:
            winners_text = ", ".join(w.mention for w in winners)
            description = Messages.GIVEAWAY_WIN.format(winners=winners_text, prize=prize)
        else:
            description = Messages.GIVEAWAY_NO_WINNER

        embed = cls._base(
            title=f"{Emojis.GIVEAWAY} {Messages.GIVEAWAY_ENDED}",
            description=description,
            color=Colors.GIVEAWAY if winners else Colors.ERROR,
        )
        embed.add_field(name="Prize", value=prize, inline=True)
        return embed

    @classmethod
    def moderation(
        cls,
        action: str,
        user: discord.Member | discord.User,
        moderator: discord.Member,
        reason: str,
    ) -> discord.Embed:
        """Moderation action embed."""
        embed = cls._base(
            title=f"{Emojis.MODERATOR} {action}",
            description=f"**{user}** has been {action.lower()}.",
            color=Colors.MODERATION,
            thumbnail=user.display_avatar.url,
        )
        embed.add_field(name="User", value=f"{user.mention}\n`{user.id}`", inline=True)
        embed.add_field(name="Moderator", value=moderator.mention, inline=True)
        embed.add_field(name="Reason", value=reason or "No reason provided", inline=False)
        return embed

    @classmethod
    def server_info(cls, guild: discord.Guild) -> discord.Embed:
        """Server information embed."""
        embed = cls._base(
            title=guild.name,
            description=guild.description or "No description",
            color=Colors.PRIMARY,
            thumbnail=guild.icon.url if guild.icon else None,
        )
        embed.add_field(name="Owner", value=guild.owner.mention if guild.owner else "Unknown", inline=True)
        embed.add_field(name="Members", value=str(guild.member_count), inline=True)
        embed.add_field(name="Channels", value=str(len(guild.channels)), inline=True)
        embed.add_field(name="Roles", value=str(len(guild.roles)), inline=True)
        embed.add_field(name="Emojis", value=str(len(guild.emojis)), inline=True)
        embed.add_field(
            name="Created",
            value=f"<t:{int(guild.created_at.timestamp())}:R>",
            inline=True,
        )
        if guild.banner:
            embed.set_image(url=guild.banner.url)
        return embed

    @classmethod
    def user_info(cls, member: discord.Member) -> discord.Embed:
        """User information embed."""
        roles = [r.mention for r in member.roles[1:]]  # Skip @everyone
        embed = cls._base(
            title=str(member),
            description=f"{member.mention}",
            color=member.color if member.color != discord.Color.default() else Colors.PRIMARY,
            thumbnail=member.display_avatar.url,
        )
        embed.add_field(name="ID", value=str(member.id), inline=True)
        embed.add_field(
            name="Joined",
            value=f"<t:{int(member.joined_at.timestamp())}:R>" if member.joined_at else "Unknown",
            inline=True,
        )
        embed.add_field(
            name="Created",
            value=f"<t:{int(member.created_at.timestamp())}:R>",
            inline=True,
        )
        if roles:
            embed.add_field(
                name=f"Roles [{len(roles)}]",
                value=" ".join(roles[:10]) + ("..." if len(roles) > 10 else ""),
                inline=False,
            )
        return embed
