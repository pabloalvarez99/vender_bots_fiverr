"""
Fun Commands - Engagement boosters.
"""
import discord
from discord import app_commands
from discord.ext import commands
import random

from config import Colors, Emojis


class Fun(commands.Cog):
    """Fun commands for entertainment."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="8ball", description="Ask the magic 8ball a question")
    @app_commands.describe(question="Your question for the 8ball")
    async def eightball(
        self,
        interaction: discord.Interaction,
        question: str,
    ) -> None:
        """Ask the magic 8ball."""
        responses = [
            # Positive
            "It is certain.",
            "It is decidedly so.",
            "Without a doubt.",
            "Yes, definitely.",
            "You may rely on it.",
            "As I see it, yes.",
            "Most likely.",
            "Outlook good.",
            "Yes.",
            "Signs point to yes.",
            # Neutral
            "Reply hazy, try again.",
            "Ask again later.",
            "Better not tell you now.",
            "Cannot predict now.",
            "Concentrate and ask again.",
            # Negative
            "Don't count on it.",
            "My reply is no.",
            "My sources say no.",
            "Outlook not so good.",
            "Very doubtful.",
        ]

        response = random.choice(responses)

        # Color based on response type
        if response in responses[:10]:
            color = Colors.SUCCESS
        elif response in responses[10:15]:
            color = Colors.WARNING
        else:
            color = Colors.ERROR

        embed = discord.Embed(
            title="Magic 8Ball",
            color=color,
        )
        embed.add_field(name="Question", value=question, inline=False)
        embed.add_field(name="Answer", value=f"**{response}**", inline=False)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="coinflip", description="Flip a coin")
    async def coinflip(self, interaction: discord.Interaction) -> None:
        """Flip a coin."""
        result = random.choice(["Heads", "Tails"])
        emoji = "" if result == "Heads" else ""

        embed = discord.Embed(
            title=f"{emoji} Coin Flip",
            description=f"The coin landed on **{result}**!",
            color=Colors.PRIMARY,
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="roll", description="Roll dice")
    @app_commands.describe(dice="Dice notation (e.g., 2d6, 1d20, 3d8)")
    async def roll(
        self,
        interaction: discord.Interaction,
        dice: str = "1d6",
    ) -> None:
        """Roll dice."""
        try:
            # Parse dice notation
            parts = dice.lower().split("d")
            if len(parts) != 2:
                raise ValueError("Invalid format")

            count = int(parts[0]) if parts[0] else 1
            sides = int(parts[1])

            if count < 1 or count > 100:
                raise ValueError("Count must be 1-100")
            if sides < 2 or sides > 1000:
                raise ValueError("Sides must be 2-1000")

        except (ValueError, IndexError):
            await interaction.response.send_message(
                embed=discord.Embed(
                    title=f"{Emojis.ERROR} Invalid Dice",
                    description="Use format like `2d6`, `1d20`, `3d8`",
                    color=Colors.ERROR,
                ),
                ephemeral=True,
            )
            return

        rolls = [random.randint(1, sides) for _ in range(count)]
        total = sum(rolls)

        embed = discord.Embed(
            title="Dice Roll",
            color=Colors.PRIMARY,
        )
        embed.add_field(name="Dice", value=f"{count}d{sides}", inline=True)
        embed.add_field(name="Total", value=f"**{total}**", inline=True)

        if count <= 20:
            embed.add_field(
                name="Rolls",
                value=", ".join(str(r) for r in rolls),
                inline=False,
            )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="choose", description="Choose between options")
    @app_commands.describe(options="Options separated by commas")
    async def choose(
        self,
        interaction: discord.Interaction,
        options: str,
    ) -> None:
        """Choose between multiple options."""
        choices = [c.strip() for c in options.split(",") if c.strip()]

        if len(choices) < 2:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title=f"{Emojis.ERROR} Need More Options",
                    description="Provide at least 2 options separated by commas.",
                    color=Colors.ERROR,
                ),
                ephemeral=True,
            )
            return

        choice = random.choice(choices)

        embed = discord.Embed(
            title="I Choose...",
            description=f"**{choice}**",
            color=Colors.PRIMARY,
        )
        embed.add_field(
            name="Options",
            value=", ".join(choices),
            inline=False,
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rps", description="Play Rock Paper Scissors")
    @app_commands.describe(choice="Your choice")
    @app_commands.choices(choice=[
        app_commands.Choice(name="Rock", value="rock"),
        app_commands.Choice(name="Paper", value="paper"),
        app_commands.Choice(name="Scissors", value="scissors"),
    ])
    async def rps(
        self,
        interaction: discord.Interaction,
        choice: app_commands.Choice[str],
    ) -> None:
        """Play Rock Paper Scissors."""
        choices = ["rock", "paper", "scissors"]
        emojis = {"rock": "", "paper": "", "scissors": ""}

        bot_choice = random.choice(choices)
        user_choice = choice.value

        # Determine winner
        if user_choice == bot_choice:
            result = "It's a tie!"
            color = Colors.WARNING
        elif (
            (user_choice == "rock" and bot_choice == "scissors") or
            (user_choice == "paper" and bot_choice == "rock") or
            (user_choice == "scissors" and bot_choice == "paper")
        ):
            result = "You win!"
            color = Colors.SUCCESS
        else:
            result = "You lose!"
            color = Colors.ERROR

        embed = discord.Embed(
            title="Rock Paper Scissors",
            description=f"**{result}**",
            color=color,
        )
        embed.add_field(
            name="You",
            value=f"{emojis[user_choice]} {user_choice.capitalize()}",
            inline=True,
        )
        embed.add_field(
            name="Bot",
            value=f"{emojis[bot_choice]} {bot_choice.capitalize()}",
            inline=True,
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rate", description="Rate something")
    @app_commands.describe(thing="What to rate")
    async def rate(
        self,
        interaction: discord.Interaction,
        thing: str,
    ) -> None:
        """Rate something out of 10."""
        # Use hash for consistent ratings
        rating = (hash(thing.lower()) % 11)

        if rating >= 8:
            emoji = ""
            color = Colors.SUCCESS
        elif rating >= 5:
            emoji = ""
            color = Colors.WARNING
        else:
            emoji = ""
            color = Colors.ERROR

        embed = discord.Embed(
            title=f"{emoji} Rating",
            description=f"I rate **{thing}** a **{rating}/10**",
            color=color,
        )

        # Progress bar
        filled = "" * rating
        empty = "" * (10 - rating)
        embed.add_field(name="Score", value=f"{filled}{empty}", inline=False)

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
