import asyncio
import copy

import aiohttp
import async_timeout
import discord
import wavelink
from discord.ext import commands
from discord.ui import View, Button
from wavelink import Player

from cogs.Audio.Classes import Loop, Emojis
from cogs.Audio.Errors import InvalidLoopMode, NotEnoughSong, NothingIsPlaying, NoLyricsFound
from cogs.Audio.MusicQueue import MusicQueue
from cogs.Audio.MusicStack import MusicStack

LYRICS_URL = "https://some-random-api.ml/lyrics?title="


async def reset_menu(ctx):
    player: AudioPlayer = ctx.voice_client
    channel = ctx.message.channel
    messages = []
    async for message in channel.history(limit=10):
        if message.id == player.message_menu:
            messages.append(message)
            break

    await channel.delete_messages(messages)


class AudioPlayer(Player):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Contains played or skipped songs.
        self.music_stack = MusicStack()

        # Contains song in the queue.
        self.music_queue = MusicQueue()

        self.loop = Loop.NONE  # CURRENT, PLAYLIST
        self.pause_status = False
        self.bound_channel = None
        self.track_provider = "yt"

        # Stores id of current menu
        self.message_menu = None

        self.current_track = None

        # Stores the ctx of the bot
        self.ctx = None
        self.normal_next = True

    async def destroy(self) -> None:
        self.music_stack = None
        self.music_queue = None

        await super().stop()
        await super().disconnect()

    async def initialize_player(self, view=None):
        track = await self.get_next_track()

        if track is not None:
            self._source = track
            self.current_track = copy.deepcopy(track)
            await self.play(track)

        if self.normal_next:
            await self.display_player(view)

    async def update_history(self):
        # Check if the looped song is already in the played stack.
        prev_song = self.music_stack.show_prev()

        # Don't use track, current_track is a deep copy of a song from the beginning
        if self.current_track and prev_song == 0:
            self.music_stack.add_to_prev(self.current_track)
        else:
            # When hitting previous, current song is set to None, we don't add None types to the stack
            if self.current_track is not None:
                # Don't add duplicated songs to the stack
                if prev_song.id != self.current_track.id:
                    self.music_stack.add_to_prev(self.current_track)

    async def jump_to_track(self, num):
        for i in range(num - 1):
            track = await self.get_next_track()
            if track is not None:
                self._source = track
                self.current_track = copy.deepcopy(track)
            await self.update_history()

    async def remove_track(self, num):
        title = None
        for count, song in enumerate(self.music_queue.get_queue(), start=1):
            if count == num:
                title = song.title
                self.music_queue.remove(count-1)
                break
        return title

    async def get_next_track(self):
        timeout = 300
        try:
            with async_timeout.timeout(timeout):
                track = await self.music_queue.get()
        except asyncio.TimeoutError:
            if not self.current_track:
                await self.destroy()
            return

        return track

    async def set_loop(self, loop_type: str):
        if not self.is_playing():
            raise NothingIsPlaying("Player is not playing any track. Can't loop")

        if not loop_type:
            if Loop.TYPES.index(self.loop) >= 2:
                loop_type = "NONE"
            else:
                loop_type = Loop.TYPES[Loop.TYPES.index(self.loop) + 1]

            if loop_type == "PLAYLIST" and len(self.music_queue.get_queue()) < 1:
                loop_type = "NONE"

        if loop_type.upper() == "PLAYLIST" and len(self.music_queue.get_queue()) < 1:
            raise NotEnoughSong(
                "There must be 2 songs in the queue in order to use the PLAYLIST loop"
            )

        if loop_type.upper() not in Loop.TYPES:
            raise InvalidLoopMode("Loop type must be `NONE`, `CURRENT` or `PLAYLIST`.")

        self.loop = loop_type.upper()

        return self.loop

    async def create_embed(self):
        track = self.source

        if not track:
            raise NothingIsPlaying("Player is not playing anything.")

        embed = discord.Embed(
            title=track.title, url=track.uri, color=discord.Color(0x2F3136)
        )
        embed.set_author(
            name=track.author,
            url=track.uri,
            icon_url=self.client.user.display_avatar.url,
        )
        try:
            embed.set_thumbnail(url=track.thumb)
        except AttributeError:
            embed.set_thumbnail(
                url="https://cdn.discordapp.com/attachments/776345413132877854/940540758442795028/unknown.png"
            )
        embed.add_field(
            name="Length",
            value=f"{int(track.length // 60)}:{int(track.length % 60)}",
        )
        embed.add_field(name="Looping", value=self.loop)
        embed.add_field(name="Status", value="Paused" if self._paused else "Playing")

        next_song = ""

        if self.loop == "CURRENT":
            next_song = self.source.title
        else:
            if len(self.music_queue.get_queue()) > 0:
                next_song = self.music_queue.get_queue()[0].title

        if next_song:
            embed.add_field(name="Next Song", value=next_song, inline=False)

        return embed

    def create_menu(self, ctx):
        # Used to update handle stuck exception's context
        self.ctx = ctx
        player: AudioPlayer = ctx.voice_client

        async def previous_call(interaction: discord.Interaction):
            self.normal_next = False
            await ctx.invoke(ctx.bot.get_command("previous"))
            await reset_menu(ctx)
            await player.display_player(self.create_menu(ctx))

        previous = Button(style=discord.ButtonStyle.grey, emoji=Emojis.PREVIOUS)
        previous.callback = previous_call

        async def play_pause_call(interaction: discord.Interaction):
            await ctx.invoke(ctx.bot.get_command("pause"))
            await reset_menu(ctx)
            await player.display_player(self.create_menu(ctx))

        play_pause = Button(style=discord.ButtonStyle.green, emoji=Emojis.PLAY_PAUSE)
        play_pause.callback = play_pause_call

        async def skip_call(interaction: discord.Interaction):
            self.normal_next = False
            await ctx.invoke(ctx.bot.get_command("skip"))
            await reset_menu(ctx)
            await player.display_player(self.create_menu(ctx))

        skip = Button(style=discord.ButtonStyle.grey, emoji=Emojis.SKIP)
        skip.callback = skip_call

        async def stop_call(interaction: discord.Interaction):
            await ctx.invoke(ctx.bot.get_command("stop"))
            await reset_menu(ctx)
            await player.display_player(self.create_menu(ctx))

        stop = Button(style=discord.ButtonStyle.red, emoji=Emojis.STOP)
        stop.callback = stop_call

        view = View()
        view.add_item(previous)
        view.add_item(play_pause)
        view.add_item(skip)
        view.add_item(stop)
        return view

    async def handle_end_stuck_exception(self, track: wavelink.abc.Playable):
        await self.update_history()
        if self.loop == Loop.CURRENT:
            return await self.play(track)

        if self.loop == Loop.PLAYLIST:
            await self.music_queue.put(track)

        self._source = None
        await self.initialize_player(self.create_menu(self.ctx))

    async def display_player(self, view=None, ctx: commands.Context = None) -> None:

        embed = await self.create_embed()

        # If play next is triggered by skip or prev
        if not self.normal_next:
            if not view:
                await self.bound_channel.send(embed=embed)
            else:
                message = await self.bound_channel.send(embed=embed, view=view)
                self.message_menu = message.id
                return

        # If play next is triggered normally
        if view:
            message = await self.bound_channel.send(embed=embed, view=view)
            self.message_menu = message.id
            return

    async def get_lyrics(self, ctx):
        async with ctx.typing():
            async with aiohttp.request("GET", LYRICS_URL + self.current_track.title, headers={}) as r:
                if not 200 <= r.status <= 299:
                    raise NoLyricsFound

                data = await r.json()

                if len(data["lyrics"]) > 5000:
                    return await ctx.send(f"<{data['links']['genius']}>")

                embed = discord.Embed(
                    title=data["title"],
                    description=data["lyrics"],
                    colour=ctx.author.colour,
                )
                embed.set_thumbnail(url=data["thumbnail"]["genius"])
                embed.set_author(name=data["author"])
                await ctx.send(embed=embed)
