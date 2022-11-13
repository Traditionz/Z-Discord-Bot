import asyncio

import async_timeout
import discord
import wavelink
from discord import ClientException, Interaction
from discord.ext import commands
from discord.ui import View, Button
from wavelink import (LavalinkException, LoadTrackError, SoundCloudTrack,
                      YouTubeMusicTrack, YouTubePlaylist, YouTubeTrack)
from wavelink.ext.spotify import SpotifyTrack

from cogs.Audio.Classes import Provider, Loop, Emojis
from cogs.Audio.Checks import voice_channel_player, voice_connected
from cogs.Audio.Errors import (MustBeSameChannel, InvalidLoopMode, NotConnectedToVoice, PlayerNotConnected, \
                               NothingIsPlaying, NotEnoughSong)
from cogs.Audio.Paginator import Paginator
from cogs.Audio.AudioPlayer import AudioPlayer


class Music(commands.Cog):
    """Music commands"""

    def __init__(self, bot):
        self.bot: commands.Bot = bot
        self.bot.loop.create_task(self.start_nodes())

    def get_nodes(self):
        return sorted(wavelink.NodePool._nodes.values(), key=lambda n: len(n.players))

    async def play_track(self, ctx: commands.Context, query: str, provider=None):
        player: AudioPlayer = ctx.voice_client

        if ctx.author.voice.channel.id != player.channel.id:
            raise MustBeSameChannel(
                "You must be in the same voice channel as the player."
            )

        track_providers = {
            "yt": YouTubeTrack,
            "ytpl": YouTubePlaylist,
            "ytmusic": YouTubeMusicTrack,
            "soundcloud": SoundCloudTrack,
            "spotify": SpotifyTrack,
        }

        query = query.strip("<>")
        msg = await ctx.send(f"Searching for `{query}` :mag_right:")

        track_provider = provider if provider else player.track_provider

        if track_provider == "yt" and "playlist" in query:
            provider = "ytpl"

        provider: Provider = (
            track_providers.get(provider)
            if provider
            else track_providers.get(player.track_provider)
        )

        nodes = self.get_nodes()
        tracks = list()

        for node in nodes:
            try:
                with async_timeout.timeout(20):
                    tracks = await provider.search(query, node=node)
                    break
            except asyncio.TimeoutError:
                wavelink.NodePool._nodes.pop(node.identifier)
                continue
            except (LavalinkException, LoadTrackError):
                continue

        if not tracks:
            return await msg.edit("No song/track found with given query.")

        if isinstance(tracks, YouTubePlaylist):
            tracks = tracks.tracks
            for track in tracks:
                await player.queue.put(track)

            await msg.edit(content=f"Added `{len(tracks)}` songs to queue. ")
        else:
            track = tracks[0]

            await msg.edit(content=f"Added `{track.title}` to queue. ")
            await player.queue.put(track)

        if not player.is_playing():
            await player.do_next(self.create_menu(ctx))

    async def start_nodes(self):
        await self.bot.wait_until_ready()
        await wavelink.NodePool.create_node(bot=self.bot,
                                            host='127.0.0.1',
                                            port=2333,
                                            password='youshallnotpass')

    @commands.command(aliases=["con"])
    @voice_connected()
    async def connect(self, ctx: commands.Context):
        """Connect the player"""
        if ctx.voice_client:
            return

        msg = await ctx.send(f"Connecting to **`{ctx.author.voice.channel}`**")

        try:
            player: AudioPlayer = await ctx.author.voice.channel.connect(cls=AudioPlayer)
        except (asyncio.TimeoutError, ClientException):
            return await msg.edit(content="Failed to connect to voice channel.")

        player.bound_channel = ctx.channel
        player.bot = self.bot

        await msg.edit(content=f"Connected to **`{player.channel.name}`**")

    @commands.group(aliases=["p"], invoke_without_command=True)
    @voice_connected()
    async def play(self, ctx: commands.Context, *, query: str):
        """Play or add song to queue (Defaults to YouTube)"""
        await ctx.invoke(self.connect)
        await self.play_track(ctx, query)

    @play.command(aliases=["yt"])
    @voice_connected()
    async def youtube(self, ctx: commands.Context, *, query: str):
        """Play a YouTube track"""
        await ctx.invoke(self.connect)
        await self.play_track(ctx, query, "yt")

    @play.command(aliases=["ytmusic"])
    @voice_connected()
    async def youtubemusic(self, ctx: commands.Context, *, query: str):
        """Play a YouTubeMusic track"""
        await ctx.invoke(self.connect)
        await self.play_track(ctx, query, "ytmusic")

    @play.command(aliases=["sc"])
    @voice_connected()
    async def soundcloud(self, ctx: commands.Context, *, query: str):
        """Play a SoundCloud track"""
        await ctx.invoke(self.connect)
        await self.play_track(ctx, query, "soundcloud")

    @play.command(aliases=["sp"])
    @voice_connected()
    async def spotify(self, ctx: commands.Context, *, query: str):
        """play a spotify track"""
        await ctx.invoke(self.connect)
        await self.play_track(ctx, query, "spotify")

    @commands.command(aliases=["vol"])
    @voice_channel_player()
    async def volume(self, ctx: commands.Context, vol: int, forced=False):
        """Set volume"""
        player: AudioPlayer = ctx.voice_client

        if vol < 0:
            return await ctx.send("Volume can't be less than 0")

        if vol > 100 and not forced:
            return await ctx.send("Volume can't greater than 100")

        await player.set_volume(vol)
        await ctx.send(f"Volume set to {vol} :loud_sound:")

    @commands.command(aliases=["disconnect", "dc"])
    @voice_channel_player()
    async def stop(self, ctx: commands.Context):
        """Stop the player"""
        player: AudioPlayer = ctx.voice_client

        await player.destroy()
        #await ctx.send("Stopped the player :stop_button: ")

    @commands.command(aliases=["resume"])
    @voice_channel_player()
    async def pause(self, ctx: commands.Context):
        """Pause the player"""
        player: AudioPlayer = ctx.voice_client

        if not player.is_playing:
            return await ctx.send('Not playing.')

        if player.is_paused():
            await player.set_pause(False)
            #await ctx.send('⏯ | Resumed')
        else:
            await player.set_pause(True)
            #await ctx.send('⏸ | Paused')

    @commands.command(aliases=["prev"])
    @voice_channel_player()
    async def previous(self, ctx: commands.Context):
        """Goes to previous song in the playlist."""
        player: AudioPlayer = ctx.voice_client

        if player.queue.is_empty_stack():
            return await ctx.send("No previous song.")

        if player.loop == "PLAYLIST":
            player.queue.pop()

        # Store current song.
        current_song = player.source

        # Add current song to the front of the queue.
        player.queue.appendLeft(current_song)

        # Add the previous song to the front of the queue.
        player.queue.appendLeft(player.queue.get_prev())

        await player.stop()

    @commands.command()
    @voice_channel_player()
    async def skip(self, ctx: commands.Context):
        """Skip to next song in the queue."""
        player: AudioPlayer = ctx.voice_client

        if player.loop == "CURRENT":
            player.loop = "NONE"

        await player.stop()

        #await ctx.send("Skipped :track_next:")

    @commands.command()
    @voice_channel_player()
    async def seek(self, ctx: commands.Context, seconds: int):
        """Seek the player backward or forward"""
        player: AudioPlayer = ctx.voice_client

        if player.is_playing():
            old_position = player.position
            position = old_position + seconds
            if position > player.source.length:
                return await ctx.send("Can't seek past the end of the track.")

            if position < 0:
                position = 0

            await player.seek(position * 1000)
            return await ctx.send(f"Seeked {seconds} seconds :fast_forward: ")

        await ctx.send("Player is not playing anything.")

    @commands.command()
    @voice_channel_player()
    async def loop(self, ctx: commands.Context, loop_type: str = None):
        """Set loop to `NONE`, `CURRENT` or `PLAYLIST`"""
        player: AudioPlayer = ctx.voice_client

        result = await player.set_loop(loop_type)
        await ctx.send(f"Loop has been set to {result} :repeat: ")

    @commands.command(aliases=["q"])
    @voice_channel_player()
    async def queue(self, ctx: commands.Context):
        """Player queue"""
        player: AudioPlayer = ctx.voice_client

        if len(player.queue._queue) < 1:
            return await ctx.send("Nothing is in the queue.")

        paginator = Paginator(ctx, player)
        await paginator.start()

    @commands.command(aliases=["np"])
    @voice_channel_player()
    async def now_playing(self, ctx: commands.Context):
        """Currently playing song information"""
        player: AudioPlayer = ctx.voice_client
        await player.invoke_player(ctx)

    """
    Events
    """

    async def handle_end_stuck_exception(self, player: AudioPlayer, track: wavelink.abc.Playable):
        # Check if the looped stock is already in the played stack.
        prev_song = player.queue.show_prev()

        # Don't use track, current_track is a deep copy of a song from the beginning
        if prev_song == 0:
            player.queue.add_to_prev(player.current_track)
        else:
            if prev_song.id != track.id:
                player.queue.add_to_prev(player.current_track)

        if player.loop == Loop.CURRENT:
            return await player.play(track)

        if player.loop == Loop.PLAYLIST:
            await player.queue.put(track)

        player._source = None
        await player.do_next()

    @commands.Cog.listener()
    async def on_wavelink_track_end(self, player: AudioPlayer, track: wavelink.Track, *args, **kwargs):
        await self.handle_end_stuck_exception(player, track)

    @commands.Cog.listener()
    async def on_wavelink_track_exception(self, player: AudioPlayer, track: wavelink.Track, *args, **kwargs):
        await self.handle_end_stuck_exception(player, track)

    @commands.Cog.listener()
    async def on_wavelink_track_stuck(self, player: AudioPlayer, track: wavelink.Track, *args, **kwargs):
        await self.handle_end_stuck_exception(player, track)

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        errors = (
            InvalidLoopMode,
            MustBeSameChannel,
            NotConnectedToVoice,
            PlayerNotConnected,
            NothingIsPlaying,
            NotEnoughSong,
        )

        if isinstance(error, errors):
            await ctx.send(error)
        else:
            pass

    async def reset_menu(self, ctx):
        player: AudioPlayer = ctx.voice_client
        channel = ctx.message.channel
        messages = []
        async for message in channel.history(limit=10):
            if message.id == player.message_menu:
                messages.append(message)
                break

        await channel.delete_messages(messages)

    def create_menu(self, ctx):
        player: AudioPlayer = ctx.voice_client

        # async def previous_call(interaction: discord.Interaction):
        #     await interaction.response.send_message("Hi!")
        #
        # previous = Button(style=discord.ButtonStyle.grey, emoji=Emojis.PREVIOUS)
        # previous.callback = previous_call

        async def resume_call(interaction: discord.Interaction):
            await ctx.invoke(self.pause)
            await self.reset_menu(ctx)
            await player.invoke_player(self.create_menu(ctx))

        resume = Button(style=discord.ButtonStyle.green, emoji=Emojis.PLAY)
        resume.callback = resume_call

        async def pause_call(interaction: discord.Interaction):
            await ctx.invoke(self.pause)
            await self.reset_menu(ctx)
            await player.invoke_player(self.create_menu(ctx))

        pause = Button(style=discord.ButtonStyle.green, emoji=Emojis.PAUSE)
        pause.callback = pause_call

        async def skip_call(interaction: discord.Interaction):
            await self.skip()
            await self.reset_menu(ctx)
            await player.invoke_player(self.create_menu(ctx))

        skip = Button(style=discord.ButtonStyle.green, emoji=Emojis.SKIP)
        skip.callback = skip_call

        async def stop_call(interaction: discord.Interaction):
            await self.stop()
            await self.reset_menu(ctx)
            await player.invoke_player(self.create_menu(ctx))

        stop = Button(style=discord.ButtonStyle.red, emoji=Emojis.STOP)
        stop.callback = stop_call

        view = View()
        # view.add_item(previous)
        view.add_item(resume)
        view.add_item(pause)
        view.add_item(skip)
        view.add_item(stop)
        return view


async def setup(bot):
    await bot.add_cog(Music(bot))
