class AbstractEmbed:

    """
        embed = discord.Embed(
                        title=title,
                        description=des,
                        colour=discord.Colour(color)
                    )

        embed.set_image(url=pfp)
    """

    """
        def create_embed(self):
            embed = (discord.Embed(title='Now playing',
                                   description='```css\n{0.source.title}\n```'.format(self),
                                   color=discord.Color.blurple())
                     .add_field(name='Duration', value=self.source.duration)
                     .add_field(name='Requested by', value=self.requester.mention)
                     .add_field(name='Uploader', value='[{0.source.uploader}]({0.source.uploader_url})'.format(self))
                     .add_field(name='URL', value='[Click]({0.source.url})'.format(self))
                     .set_thumbnail(url=self.source.thumbnail))
    
            return embed
    """

    """
        embed = discord.Embed(title='Example Embed',
                              description='Showcasing the use of Embeds...\nSee the visualizer for more info.',
                              colour=0x98FB98)
        embed.set_author(name='MysterialPy',
                         url='https://gist.github.com/MysterialPy/public',
                         icon_url='http://i.imgur.com/ko5A30P.png')
        embed.set_image(url='http://i.imgur.com/ko5A30P.png')

        embed.add_field(name='Embed Visualizer', value='[Click Here!](https://leovoel.github.io/embed-visualizer/)')
        embed.add_field(name='Command Invoker', value=ctx.author.mention)
        embed.set_footer(text='Made in Python', icon_url='http://i.imgur.com/5BFecvA.png')
    """

    def __init__(self):
        self.title = None
        self.description = None
        self.color = None

