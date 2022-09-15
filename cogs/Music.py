import math

import discord
from discord.ext import commands

from cogs.Audio.YTDLSource import YTDLSource
from cogs.Audio.AudioPlayer import AudioPlayer
from cogs.Audio.Song import Song


class Music(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.audio_players = {}

    def _get_audio_player(self, ctx: commands.Context):
        audio_player = self.audio_players.get(ctx.guild.id)
        if not audio_player:
            audio_player = AudioPlayer(self.bot, ctx)
            self.audio_players[ctx.guild.id] = audio_player

        return audio_player

    async def cog_before_invoke(self, ctx: commands.Context):
        ctx.audio_player = self._get_audio_player(ctx)

    async def cog_command_error(self, ctx: commands.Context, error: commands.CommandError):
        await ctx.send("An error occurred: {}".format(str(error)))

    @commands.command(name='join', invoke_without_subcommand=True)
    async def _join(self, ctx: commands.Context):
        """Joins the user's channel."""
        destination = ctx.author.voice.channel
        if ctx.voice_client:
            await ctx.audio_player.voice.move_to(destination)
            return

        ctx.audio_player.voice = await destination.connect()

    @commands.command(name='leave', aliases=["disconnect", "l"])
    @commands.has_permissions(manage_guild=True)
    async def _leave(self, ctx: commands.Context):
        """Clears the queue and leaves the voice channel."""
        if not ctx.audio_player.voice:
            return await ctx.send('Not connected to any voice channel.')

        await ctx.audio_player.stop()
        del self.audio_players[ctx.guild.id]

    @commands.command(name='play', aliases=["p"])
    async def _play(self, ctx: commands.Context, *, search: str = None):
        """Plays a song.
        If there are songs in the queue, this will be queued until the
        other songs finished playing.

        This command automatically searches from various sites if no URL is provided.
        A list of these sites can be found here: https://rg3.github.io/youtube-dl/supportedsites.html
        """

        if not ctx.audio_player.voice:
            await ctx.invoke(self._join)

        # _play can also resume songs
        if ctx.audio_player.voice.is_paused():
            ctx.audio_player.voice.resume()
            await ctx.message.add_reaction('▶')
            return

        # If there are no arguments and if there are songs in the queue, play songs in the queue
        if search is None:
            if len(ctx.audio_player.songs) == 0:
                await ctx.send('Empty queue.')
            ctx.audio_player.play()
        else:
            async with ctx.typing():
                try:
                    source = await YTDLSource.create_source(ctx, None, search, loop=self.bot.loop)
                    if not ctx.audio_player.started_playing:
                        ctx.audio_player.begin()
                except Exception as e:
                    await ctx.send("An error occurred while processing this request: {}".format(str(e)))
                else:
                    song = Song(source)
                    await ctx.audio_player.songs.put(song)
                    await ctx.send('Enqueued {}'.format(str(source)))

    @commands.command(name='add')
    async def _add(self, ctx: commands.Context, *, search: str):
        """Add a song to the queue."""
        if not ctx.audio_player.voice:
            await ctx.invoke(self._join)

        async with ctx.typing():
            try:
                source = await YTDLSource.create_source(ctx, None, search, loop=self.bot.loop)
            except Exception as e:
                await ctx.send("An error occurred while processing this request: {}".format(str(e)))
            else:
                song = Song(source)
                await ctx.audio_player.songs.put(song)
                await ctx.send('Enqueued {}'.format(str(source)))

    @commands.command(name='pause')
    async def _pause(self, ctx: commands.Context):
        """Pauses the current song."""
        if ctx.audio_player.voice.is_playing():
            ctx.audio_player.voice.pause()
            await ctx.message.add_reaction('⏸')

    @commands.command(name='resume')
    async def _resume(self, ctx: commands.Context):
        """Resumes the current paused song."""
        if ctx.audio_player.voice.is_paused():
            ctx.audio_player.voice.resume()
            await ctx.message.add_reaction('▶')

    @commands.command(name='stop')
    async def _stop(self, ctx: commands.Context):
        """Stops playing song and clears the queue."""
        if ctx.audio_player.is_playing:
            ctx.audio_player.voice.stop()
            ctx.audio_player.reset()
            await ctx.audio_player.voice.disconnect()
            await ctx.message.add_reaction('⏹')

    @commands.command(name='queue', aliases=["q"])
    async def _queue(self, ctx: commands.Context, page: int = 1):
        """Shows the music queue.
        You can optionally specify the page to show. Each page contains 10 elements.
        """
        if len(ctx.audio_player.songs) == 0:
            return await ctx.send('Empty queue.')

        items_per_page = 10
        pages = math.ceil(len(ctx.audio_player.songs) / items_per_page)

        start = (page - 1) * items_per_page
        end = start + items_per_page

        queue = ''
        for i, song in enumerate(ctx.audio_player.songs[start:end], start=start):
            queue += '`{0}.` [**{1.source.title}**]({1.source.url})\n'.format(i + 1, song)

        embed = (discord.Embed(description='**{} tracks:**\n\n{}'.format(len(ctx.audio_player.songs), queue))
                 .set_footer(text='Viewing page {}/{}'.format(page, pages)))
        await ctx.send(embed=embed)

    @commands.command(name='skip', aliases=["s"])
    async def _skip(self, ctx: commands.Context, index: int = 1):
        """Vote to skip a song or skip to a song in the queue. The requester can automatically skip.
        3 skip votes are needed for the song to be skipped.
        """

        if index <= 0 or index > len(ctx.audio_player.songs):
            return await ctx.send("Queue number is not within playlist's size.")

        if not ctx.audio_player.is_playing:
            return await ctx.send("Not playing any music right now...")

        voter = ctx.message.author
        if voter == ctx.audio_player.current.requester:
            await ctx.message.add_reaction('⏭')
            ctx.audio_player.skip(index)

        elif voter.id not in ctx.audio_player.skip_votes:
            ctx.audio_player.skip_votes.add(voter.id)
            total_votes = len(ctx.audio_player.skip_votes)

            if total_votes >= 3:
                await ctx.message.add_reaction('⏭')
                ctx.audio_player.skip(index)
            else:
                await ctx.send("Skip vote added, currently at **{}/3**".format(total_votes))

        else:
            await ctx.send("You have already voted to skip this song.")

    @commands.command(name='loop')
    async def _loop(self, ctx: commands.Context):
        """Loops the currently playing song. Invoke this command again to un-loop the song.
        """

        if not ctx.audio_player.is_playing:
            return await ctx.send("Nothing being played at the moment.")

        # Inverse boolean value to loop and un-loop.
        ctx.audio_player.loop = not ctx.audio_player.loop

        await ctx.audio_player.songs.put(ctx.audio_player.current)
        await ctx.message.add_reaction('✅')

    @commands.command(name='shuffle')
    async def _shuffle(self, ctx: commands.Context):
        """Shuffles the queue."""

        if len(ctx.audio_player.songs) == 0:
            return await ctx.send("Empty queue.")

        ctx.audio_player.songs.shuffle()
        await ctx.message.add_reaction('✅')

    @commands.command(name='fast-forward', aliases=["ff"])
    async def _fastForward(self, ctx: commands.Context, *, seconds: int):
        """Fast-forwards the song."""

        if not ctx.audio_player.is_playing:
            await ctx.send("Nothing being played at the moment.")
            return
        try:
            time = int(seconds)
        except ValueError:
            await ctx.send("You did not enter a whole number")
        else:
            current_audio_duration = ctx.audio_player.current.total_seconds
            if time > current_audio_duration:
                await ctx.invoke(self._skip())
            else:
                fast_forward_duration = time + current_audio_duration
                # TODO: Put looped song in the front of the queue
                async with ctx.typing():
                    try:
                        source = await YTDLSource.create_source(ctx,
                                                                fast_forward_duration,
                                                                ctx.audio_player.current.title,
                                                                loop=self.bot.loop)
                    except Exception as e:
                        await ctx.send("An error occurred while processing this request: {}".format(str(e)))
                    else:
                        song = Song(source)
                        await ctx.audio_player.songs.insertLeft(song)
                        await ctx.send('Enqueued {}'.format(str(source)))

    @commands.command(name='getActive', hidden=True)
    @commands.guild_only()
    async def _getActive(self, ctx: commands.Context):
        """Get the number of audio players being used."""
        await ctx.send("Active audio players: " + str(len(self.audio_players)))


def setup(bot):
    bot.add_cog(Music(bot))
