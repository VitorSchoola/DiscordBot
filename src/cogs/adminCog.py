import io
import os
import discord
from discord.ext import commands

from typing import Any, Optional


class AdminCog(commands.Cog, name='AdminCog', command_attrs=dict(hidden=True)):
    def __init__(self, client: Any, admin_guild: discord.Guild) -> None:
        super().__init__()
        self.client = client
        self.admin_guild = admin_guild


    @commands.Cog.listener()
    async def on_command_error(self, ctx: commands.Context[Any], error: Exception) -> None:
        """A cog Error Handler for our commands."""

        # We don't need to track if the command was not found
        # The person could be typing currency amount ($10)
        if (isinstance(error, discord.ext.commands.errors.CommandNotFound)):
            return

        if (isinstance(error, commands.errors.BadArgument)
                or isinstance(error, commands.errors.MissingRequiredArgument)
                or isinstance(error, commands.errors.DisabledCommand)
                or isinstance(error, commands.errors.NoPrivateMessage)):
            err_msg = (
                f'```{error}```'
                f'**Usage**:```${ctx.command.name} {ctx.command.help}```'
            )
            log_msg = (
                f'{ctx.author} ({ctx.author.id}) on command '
                f'{ctx.command.name}: {error}'
            )

        if isinstance(error, commands.errors.BadArgument):
            await ctx.message.reply(
                f'Sorry! I got the following error: {err_msg}'
            )
            await self.client.log(
                f'[ERROR] I got the following error for user {log_msg}'
            )

        elif isinstance(error, commands.errors.MissingRequiredArgument):
            await ctx.message.reply(
                f'Sorry! There was a missing argument: {err_msg}'
            )
            await self.client.log(
                f'[ERROR] There was a missing argument for user {log_msg}'
            )

        elif isinstance(error, commands.errors.DisabledCommand):
            await ctx.message.reply(
                f'Sorry! This command is disabled.'
            )
            await self.client.log(
                f'[ERROR] Disabled command by {log_msg}'
            )

        elif isinstance(error, commands.errors.NoPrivateMessage):
            await ctx.author.send(
                f'Sorry! {ctx.command} can not be used in Private Messages.'
            )
            await self.client.log(
                f'[ERROR] Command not usable in PMs by {log_msg}'
            )

        else:
            await self.client.log(
                (f'\tIgnoring exception on command {ctx.command}. '
                 f'The type of the error is {type(error)}. '
                 f'Error message: {error}')
            )

    admin_group = discord.app_commands.Group(
        name='admin',
        description=('Admin group commands. Send /help admin for help.'),
        default_permissions=discord.Permissions(administrator=True),
    )


    # ADMIN COMMANDS #
    @admin_group.command(
        name='getlog',
        description='Sends log txt',
    )
    @discord.app_commands.describe(
    )
    async def getlog_func(self, interaction: discord.Interaction) -> None:
        await self.client.log_command_call(interaction)

        if not (await self.client.validate_admin(interaction)):
            await self.client.log('\tAccess denied.')
            await interaction.response.send_message('Access denied.', ephemeral=True)
            return

        if not os.path.isfile('log.txt'):
            await interaction.response.send_message('Log file not found.', ephemeral=True)
            return

        max_bytes = 2 * 1024 * 1024
        file_size = os.path.getsize('log.txt')
        if file_size > max_bytes:
            with open('log.txt', 'rb') as fp:
                fp.seek(-max_bytes, os.SEEK_END)
                data = fp.read()
            file = discord.File(io.BytesIO(data), filename='Log_virus.txt')
            await interaction.response.send_message(
                file=file, ephemeral=True,
            )
        else:
            with open('log.txt', 'rb') as fp:
                file = discord.File(fp, filename='Log_virus.txt')
                await interaction.response.send_message(
                    file=file, ephemeral=True,
                )
        await self.client.log(f'\tDone!')


    @admin_group.command(
        name='updatelinks',
        description='Update links in servers',
    )
    @discord.app_commands.describe(
    )
    async def update_links_func(self, interaction: discord.Interaction) -> None:
        await self.client.log_command_call(interaction)

        if not (await self.client.validate_admin(interaction)):
            await self.client.log('\tAccess denied.')
            await interaction.response.send_message('Access denied.', ephemeral=True)
            return

        try:
            await self.client.log('\tSyncing tree [GLOBAL].')
            await self.client.tree.sync()
        except discord.HTTPException as e:
            await self.client.log(f'\tCouldn\'t sync tree [GLOBAL]. {e}')
        except discord.CommandSyncFailure as e:
            await self.client.log(f'\tCouldn\'t sync tree [GLOBAL]. {e}')
        except discord.Forbidden as e:
            await self.client.log(f'Invalid permissions for tree [GLOBAL]. {e}')

        # Tries to sync tree commands for all guilds on startup
        for guild in self.client.guilds:
            try:
                await self.client.log(f'\tSyncing tree {guild.name} [{guild.id}].')
                await self.client.tree.sync(guild=guild)
            except discord.HTTPException:
                await self.client.log(
                    f'\tCouldn\'t sync tree {guild.name} [{guild.id}]'
                )
            except discord.Forbidden:
                await self.client.log(
                    f'Invalid permissions for tree {guild.name} [{guild.id}]'
                )

        await interaction.response.send_message(
            f'Done!', ephemeral=True,
        )


    @admin_group.command(
        name='close',
        description='Closes bot',
    )
    @discord.app_commands.describe(
    )
    async def close_func(self, interaction: discord.Interaction) -> None:
        await self.client.log_command_call(interaction)

        if not (await self.client.validate_admin(interaction)):
            await self.client.log('\tAccess denied.')
            await interaction.response.send_message('Access denied.', ephemeral=True)
            return

        await self.client.log('\tGoodbye!')
        await interaction.response.send_message(
            f'Goodbye!.', ephemeral=True,
        )
        await self.client.close()

    @admin_group.command(
        name="sync",
        description='Syncs all cogs'
    )
    @discord.app_commands.describe(
    )
    async def sync(self, interaction: discord.Interaction) -> None:
        if not (await self.client.validate_admin(interaction)):
            await self.client.log('\tAccess denied.')
            await interaction.response.send_message('Access denied.', ephemeral=True)
            return

        try:
            await self.client.log('\tSyncing tree [GLOBAL].')
            synced = await self.client.tree.sync()
            await self.client.log(f"\tSynced {len(synced)} command(s).")
        except discord.HTTPException as e:
            await self.client.log(f'\tCouldn\'t sync tree [GLOBAL]. {e}')
        except discord.CommandSyncFailure as e:
            await self.client.log(f'\tCouldn\'t sync tree [GLOBAL]. {e}')
        except discord.Forbidden as e:
            await self.client.log(f'Invalid permissions for tree [GLOBAL]. {e}')

        # Tries to sync tree commands for all guilds
        for guild in self.client.guilds:
            try:
                await self.client.log(f'\tSyncing tree {guild.name} [{guild.id}].')
                synced = await self.client.tree.sync(guild=guild)
                await self.client.log(f"\tSynced {len(synced)} command(s).")
            except discord.HTTPException:
                await self.client.log(
                    f'\tCouldn\'t sync tree {guild.name} [{guild.id}]'
                )
            except discord.Forbidden:
                await self.client.log(
                    f'Invalid permissions for tree {guild.name} [{guild.id}]'
                )

        await self.client.log(f"\tDone.")
        await interaction.response.send_message(
            'Done', ephemeral=True,
        )


    @admin_group.command(
        name='fix',
        description='Tries to set presence again',
    )
    @discord.app_commands.describe(
        gamename='Name of the game'
    )
    async def fixpresence_func(
        self, interaction: discord.Interaction,
        gamename: Optional[str] = None,
    ) -> None:
        await self.client.log_command_call(interaction)

        if not (await self.client.validate_admin(interaction)):
            await self.client.log('\tAccess denied.')
            await interaction.response.send_message('Access denied.', ephemeral=True)
            return

        if not gamename:
            gamename = self.client.aux_vars['gameName']

        self.client.clear()
        try:
            await self.client.change_presence(
                activity=discord.Activity(
                    name=gamename,
                    url="https://play.barbie.com",
                    type=discord.ActivityType.streaming,
                    start=1, state='Epic Gamer Moment', details='Being Toxic',
                    assets={
                        'large_image': 'ow_6', 'large_text': 'Scooby Dooby',
                        'small_image': 'ow_6', 'small_text': 'Scooby Dooby Doo'
                    }
                )
            )
            await self.client.log("\tGame title set again.")
            await interaction.response.send_message(
                '\tDone.', ephemeral=True,
            )
        except discord.InvalidArgument:
            await self.client.log("\tInvalid game.")
            await interaction.response.send_message(
                '\tInvalid game', ephemeral=True,
            )
        except Exception as e:
            await self.client.log(f"\tUnexpected error on /admin fix. [{e}]")
            await interaction.response.send_message(
                'An unexpected error occurred while updating presence.', ephemeral=True,
            )


    @admin_group.command(
        name='profile',
        description='Changes bot nickname',
    )
    @discord.app_commands.describe(
        nickname='New nickname',
    )
    async def profile_func(
        self, interaction: discord.Interaction,
        nickname: str,
    ) -> None:
        await self.client.log_command_call(interaction)

        if not (await self.client.validate_admin(interaction)):
            await self.client.log('\tAccess denied.')
            await interaction.response.send_message('Access denied.', ephemeral=True)
            return

        try:
            await self.client.user.edit(username=nickname)
            await self.client.log(f"\tNew nickname: {nickname}")
            await self.client.log("\tProfile updated.")
            await interaction.response.send_message(
                'Done', ephemeral=True,
            )
        except Exception as e:
            await self.client.log(f"\tCouldn't update profile. [{e}]")
            await interaction.response.send_message(
                'An unexpected error occurred while updating profile.', ephemeral=True,
            )


    @admin_group.command(
        name='cmon',
        description='Calls bot to current channel'
    )
    @discord.app_commands.describe(
    )
    async def cmon_func(self, interaction: discord.Interaction) -> None:
        await self.client.log_command_call(interaction)

        if not (await self.client.validate_admin(interaction)):
            await self.client.log('\tAccess denied.')
            await interaction.response.send_message('Access denied.', ephemeral=True)
            return

        channel = self.client.get_channel(interaction)
        if (channel is None):
            await self.client.log(f"\tNo voice channel.")
            await interaction.response.send_message('No voice channel found.', ephemeral=True)
            return

        await channel.connect()
        await self.client.log(f"\tDone.")
        await interaction.response.send_message(
            'Done', ephemeral=True,
        )


    @admin_group.command(
        name='gtfo',
        description='Makes bot disconnect from every voice client it sees'
    )
    @discord.app_commands.describe(
    )
    async def gtfo_func(self, interaction: discord.Interaction) -> None:
        await self.client.log_command_call(interaction)

        if not (await self.client.validate_admin(interaction)):
            await self.client.log('\tAccess denied.')
            await interaction.response.send_message('Access denied.', ephemeral=True)
            return

        voice_clients = self.client.voice_clients

        for voice_client in voice_clients:
            await voice_client.disconnect()

        await self.client.log(f"\tDone.")
        await interaction.response.send_message(
            'Done', ephemeral=True,
        )


async def setup(client: Any) -> None:
    server_id = client.aux_vars['admin_svr_id']
    guild = await client.fetch_guild(int(server_id))
    await client.log(f'Selected Guild ID for admin {server_id} [{guild.name}].')
    await client.add_cog(
        AdminCog(client, admin_guild=guild),
        guild=guild,
    )

    # await client.log(f'\tSyncing tree {guild.name} [{guild.id}].')
    # synced = await client.tree.sync(guild=guild)
    # await client.log(f"\tSynced {len(synced)} command(s).")
