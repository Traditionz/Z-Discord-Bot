from pathlib import Path

import aiohttp
import discord
from discord.ext import commands

from cogs.repository.currency_repository import CurrencyRepository


class Utils(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.currency_db = CurrencyRepository()

    # Hidden means it won't show up on the default help.
    @commands.command(name='owner-load', hidden=True)
    @commands.is_owner()
    async def owner_load_cog(self, ctx: commands.Context, *, cog: str):
        """Command which Loads a Module.
        Remember to use dot path. e.g: cogs.owner"""

        try:
            self.bot.load_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='owner-unload', hidden=True)
    @commands.is_owner()
    async def owner_unload_cog(self, ctx: commands.Context, *, cog: str):
        """Command which Unloads a Module.
        Remember to use dot path. e.g: cogs.owner"""

        try:
            self.bot.unload_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='owner-reload', hidden=True)
    @commands.is_owner()
    async def owner_reload_cog(self, ctx: commands.Context, *, cog: str):
        """Command which Reloads a Module.
        Remember to use dot path. e.g: cogs.owner"""
        try:
            await self.bot.reload_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='owner-delete-msg', hidden=True)
    @commands.is_owner()
    async def owner_delete_message(self, ctx: commands.Context, delete_count=1):
        channel = ctx.message.channel
        messages = []
        async for message in channel.history(limit=delete_count):
            messages.append(message)

        await channel.delete_messages(messages)

    @commands.command(name='ping', hidden=True)
    @commands.is_owner()
    async def ping(self, ctx: commands.Context):
        await ctx.send(f"Bot's ping is: {round(self.bot.latency * 1000)} ms")

    @commands.command(name='download-files', aliases=['dl-files', 'download'])
    @commands.is_owner()
    async def download_files(self, ctx, *, amount: str):
        """Downloads files from the channel.

        Usage:
            .download-files 5      - Downloads the past 5 files
            .download-files all    - Downloads all files in the channel
        """

        # Validate input
        if amount.lower() == 'all':
            limit = None  # No limit
        else:
            try:
                limit = int(amount)
                if limit <= 0:
                    await ctx.send('❌ Please provide a positive number or "all"')
                    return
            except ValueError:
                await ctx.send('❌ Invalid input. Use a number or "all"')
                return

        # Get the downloads folder
        downloads_path = Path.home() / "Downloads" / "discord_files"
        downloads_path.mkdir(parents=True, exist_ok=True)

        await ctx.send(f'📥 Searching for files in {ctx.channel.name}...')

        # Collect all attachments from messages
        attachments_found = []
        message_count = 0

        try:
            async for message in ctx.channel.history(limit=limit):
                if message.attachments:
                    for attachment in message.attachments:
                        attachments_found.append((attachment, message.created_at))
                message_count += 1
        except discord.Forbidden:
            await ctx.send('❌ I do not have permission to read the channel history.')
            return

        if not attachments_found:
            await ctx.send(f'📭 No files found in the past {message_count if limit else "all"} messages.')
            return

        # Download the files
        total_files = len(attachments_found)
        progress_message = await ctx.send(f'💾 Found {total_files} file(s). Downloading...\n⏳ Starting download...')

        successful = 0
        failed = 0
        channel_folder = downloads_path / ctx.channel.name

        async with aiohttp.ClientSession() as session:
            for idx, (attachment, timestamp) in enumerate(attachments_found, 1):
                try:
                    # Create a folder for the channel if it doesn't exist
                    channel_folder.mkdir(parents=True, exist_ok=True)

                    # Create filename with timestamp to avoid conflicts
                    filename = f"{timestamp.strftime('%Y%m%d_%H%M%S')}__{attachment.filename}"
                    filepath = channel_folder / filename

                    # Download the file
                    async with session.get(attachment.url) as resp:
                        if resp.status == 200:
                            with open(filepath, 'wb') as f:
                                f.write(await resp.read())
                            successful += 1
                        else:
                            failed += 1

                except Exception as e:
                    print(f'Error downloading {attachment.filename}: {e}')
                    failed += 1

                # Update progress every 5 files or on the last file
                if idx % 5 == 0 or idx == total_files:
                    percentage = (idx / total_files) * 100
                    filled = int((idx / total_files) * 20)
                    bar = '█' * filled + '░' * (20 - filled)

                    progress_bar = (f'💾 Downloading files...\n'
                                    f'📊 Progress: [{bar}] {idx}/{total_files} ({percentage:.1f}%)\n'
                                    f'✅ Successful: {successful} | ❌ Failed: {failed}')
                    try:
                        await progress_message.edit(content=progress_bar)
                    except discord.HTTPException:
                        pass

        # Send final summary
        summary = f'✅ Download complete!\n'
        summary += f'📊 Successful: {successful}\n'
        summary += f'📋 Failed: {failed}\n'
        summary += f'📁 Saved to: `{channel_folder}`'

        await progress_message.edit(content=summary)


async def setup(bot):
    await bot.add_cog(Utils(bot))
