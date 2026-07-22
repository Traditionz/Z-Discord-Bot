import logging
from datetime import datetime
from pathlib import Path

import aiohttp
import discord
from discord.ext import commands

from helpers.embeds import Colors, EmbedBuilder

logger = logging.getLogger(__name__)


class Utils(commands.Cog):
    """Owner utilities and maintenance commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="owner-load", hidden=True)
    @commands.is_owner()
    async def owner_load_cog(self, ctx: commands.Context, *, cog: str) -> None:
        """Load an extension. Example: cogs.fun"""
        try:
            await self.bot.load_extension(cog)
        except Exception as exc:
            await ctx.send(embed=self._status_embed("Load failed", str(exc), success=False))
        else:
            await ctx.send(embed=self._status_embed("Extension loaded", cog))

    @commands.command(name="owner-unload", hidden=True)
    @commands.is_owner()
    async def owner_unload_cog(self, ctx: commands.Context, *, cog: str) -> None:
        """Unload an extension. Example: cogs.fun"""
        try:
            await self.bot.unload_extension(cog)
        except Exception as exc:
            await ctx.send(embed=self._status_embed("Unload failed", str(exc), success=False))
        else:
            await ctx.send(embed=self._status_embed("Extension unloaded", cog))

    @commands.command(name="owner-reload", hidden=True)
    @commands.is_owner()
    async def owner_reload_cog(self, ctx: commands.Context, *, cog: str) -> None:
        """Reload an extension. Example: cogs.fun"""
        try:
            await self.bot.reload_extension(cog)
        except Exception as exc:
            await ctx.send(embed=self._status_embed("Reload failed", str(exc), success=False))
        else:
            await ctx.send(embed=self._status_embed("Extension reloaded", cog))

    @commands.command(name="owner-delete-msg", hidden=True)
    @commands.is_owner()
    async def owner_delete_message(self, ctx: commands.Context, delete_count: int = 1) -> None:
        """Bulk delete recent messages in the current channel."""
        messages = [message async for message in ctx.channel.history(limit=delete_count)]
        await ctx.channel.delete_messages(messages)

    @commands.command(name="ping", hidden=True)
    @commands.is_owner()
    async def ping(self, ctx: commands.Context) -> None:
        """Return bot latency."""
        latency_ms = round(self.bot.latency * 1000)
        embed = EmbedBuilder(title="Pong", color=Colors.INFO).add_field(
            name="Latency",
            value=f"{latency_ms} ms",
        ).build()
        await ctx.send(embed=embed)

    @commands.command(name="download-files", aliases=["dl-files", "download"])
    @commands.is_owner()
    async def download_files(self, ctx: commands.Context, *, amount: str) -> None:
        """Download attachments from the current channel history."""
        if amount.lower() == "all":
            limit = None
        else:
            try:
                limit = int(amount)
                if limit <= 0:
                    await ctx.send("Please provide a positive number or `all`.")
                    return
            except ValueError:
                await ctx.send("Invalid input. Use a number or `all`.")
                return

        downloads_path = Path.home() / "Downloads" / "discord_files"
        downloads_path.mkdir(parents=True, exist_ok=True)

        await ctx.send(f"Searching for files in {ctx.channel.name}...")

        attachments_found: list[tuple[discord.Attachment, datetime]] = []
        message_count = 0

        try:
            async for message in ctx.channel.history(limit=limit):
                message_count += 1
                attachments_found.extend((attachment, message.created_at) for attachment in message.attachments)
        except discord.Forbidden:
            await ctx.send("I do not have permission to read the channel history.")
            return

        if not attachments_found:
            await ctx.send(f"No files found in the past {message_count if limit else 'all'} messages.")
            return

        total_files = len(attachments_found)
        progress_message = await ctx.send(f"Found {total_files} file(s). Downloading...")

        successful = 0
        failed = 0
        channel_folder = downloads_path / ctx.channel.name

        async with aiohttp.ClientSession() as session:
            for index, (attachment, timestamp) in enumerate(attachments_found, start=1):
                try:
                    channel_folder.mkdir(parents=True, exist_ok=True)
                    filename = f"{timestamp.strftime('%Y%m%d_%H%M%S')}__{attachment.filename}"
                    filepath = channel_folder / filename

                    async with session.get(attachment.url) as response:
                        if response.status == 200:
                            filepath.write_bytes(await response.read())
                            successful += 1
                        else:
                            failed += 1
                except Exception:
                    logger.exception("Failed to download %s", attachment.filename)
                    failed += 1

                if index % 5 == 0 or index == total_files:
                    percentage = (index / total_files) * 100
                    filled = int((index / total_files) * 20)
                    bar = "█" * filled + "░" * (20 - filled)
                    progress_bar = (
                        f"Downloading files...\n"
                        f"Progress: [{bar}] {index}/{total_files} ({percentage:.1f}%)\n"
                        f"Successful: {successful} | Failed: {failed}"
                    )
                    try:
                        await progress_message.edit(content=progress_bar)
                    except discord.HTTPException:
                        pass

        summary = (
            f"Download complete.\n"
            f"Successful: {successful}\n"
            f"Failed: {failed}\n"
            f"Saved to: `{channel_folder}`"
        )
        await progress_message.edit(content=summary)

    @staticmethod
    def _status_embed(title: str, detail: str, *, success: bool = True) -> discord.Embed:
        return (
            EmbedBuilder(title=title, description=detail, color=Colors.SUCCESS if success else Colors.ERROR)
            .build()
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Utils(bot))
