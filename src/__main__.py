#!/usr/bin/python
# -*- coding: utf-8 -*-

# Native libraries
import os
import sys
import asyncio
import datetime
import io
import logging
from logging.handlers import RotatingFileHandler
import subprocess
from typing import Any, Optional, Union

# Discord
import discord
from discord import oggparse
from discord.ext import commands

# Etc.
import wolframalpha

# Custom packages
import utils.usersAudioManager as usersAudioManager
import utils.listAudioManager as listAudioManager
import utils.trashVariables as trashVariables

# Fixes warnings of unsucessfull quit at client.close()
import platform
if platform.system() == 'Windows':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Uncomment to run locally
from dotenv import load_dotenv
load_dotenv(encoding='latin-1')

class BufferedOpusAudio(discord.AudioSource):
    """In-memory Ogg/Opus AudioSource with zero ffmpeg overhead during playback."""

    def __init__(self, buf: io.BytesIO) -> None:
        buf.seek(0)
        self._buf = buf
        self._packet_iter = oggparse.OggStream(buf).iter_packets()

    def is_opus(self) -> bool:
        return True

    def read(self) -> bytes:
        return next(self._packet_iter, b'')

    def cleanup(self) -> None:
        self._buf.close()


# Client class
class MyClient(commands.Bot):
    # Enviroment variables and auxiliary variables
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True

        description = ("This bot does a lot of useless stuff."
                       "And it plays some online games.")

        super().__init__(
            command_prefix=commands.when_mentioned_or('$'),
            description=description,
            case_insensitive=True,
            intents=intents,
            help_command=None,
            allowed_mentions=discord.AllowedMentions(
                everyone=False,
                roles=False,
                users=True,
            ),
        )

        self._audit_logger = logging.getLogger("bot_audit")
        self._audit_logger.setLevel(logging.INFO)
        self._audit_logger.propagate = False
        if not self._audit_logger.handlers:
            audit_handler = RotatingFileHandler(
                filename='log.txt',
                maxBytes=5 * 1024 * 1024,
                backupCount=3,
                encoding='utf-8',
            )
            audit_handler.setFormatter(logging.Formatter('%(message)s'))
            self._audit_logger.addHandler(audit_handler)

        self.dbs = {}

        self.aux_vars = {}

        # Owner id. This person will have admin rights.
        self.aux_vars['currentOwner'] = os.environ.get('currentOwner')
        # Defines admin server. The one which slash admin commands will appear
        self.aux_vars['admin_svr_id'] = int(os.environ.get('admin_svr_id'))
        # Currency converter object.
        self.aux_vars['converter'] = None
        # Game that the bot will be playing.
        self.aux_vars['gameName'] = os.environ.get('gameName')
        # Bot name displayed.
        self.aux_vars['botName'] = os.environ.get('botName')
        # Client for wolfram alpha.
        self.aux_vars['wolfram'] = wolframalpha.Client(
            os.environ.get('wolframKey')
        )

        self.aux_vars['language_list'] = {
            'af': 'afrikaans', 'sq': 'albanian', 'am': 'amharic',
            'ar': 'arabic', 'hy': 'armenian', 'az': 'azerbaijani',
            'eu': 'basque', 'be': 'belarusian', 'bn': 'bengali',
            'bs': 'bosnian', 'bg': 'bulgarian', 'ca': 'catalan',
            'ceb': 'cebuano', 'ny': 'chichewa',
            'zh-cn': 'chinese (simplified)', 'zh-tw': 'chinese (traditional)',
            'co': 'corsican', 'hr': 'croatian', 'cs': 'czech',
            'da': 'danish', 'nl': 'dutch', 'en': 'english',
            'eo': 'esperanto', 'et': 'estonian', 'tl': 'filipino',
            'fi': 'finnish', 'fr': 'french', 'fy': 'frisian',
            'gl': 'galician', 'ka': 'georgian', 'de': 'german',
            'el': 'greek', 'gu': 'gujarati', 'ht': 'haitian creole',
            'ha': 'hausa', 'haw': 'hawaiian', 'iw': 'hebrew',
            'hi': 'hindi', 'hmn': 'hmong', 'hu': 'hungarian',
            'is': 'icelandic', 'ig': 'igbo', 'id': 'indonesian',
            'ga': 'irish', 'it': 'italian', 'ja': 'japanese',
            'jw': 'javanese', 'kn': 'kannada', 'kk': 'kazakh',
            'km': 'khmer', 'ko': 'korean', 'ku': 'kurdish (kurmanji)',
            'ky': 'kyrgyz', 'lo': 'lao', 'la': 'latin', 'lv': 'latvian',
            'lt': 'lithuanian', 'lb': 'luxembourgish', 'mk': 'macedonian',
            'mg': 'malagasy', 'ms': 'malay', 'ml': 'malayalam',
            'mt': 'maltese', 'mi': 'maori', 'mr': 'marathi', 'mn': 'mongolian',
            'my': 'myanmar (burmese)', 'ne': 'nepali', 'no': 'norwegian',
            'ps': 'pashto', 'fa': 'persian', 'pl': 'polish',
            'pt': 'portuguese', 'pa': 'punjabi', 'ro': 'romanian',
            'ru': 'russian', 'sm': 'samoan', 'gd': 'scots gaelic',
            'sr': 'serbian', 'st': 'sesotho', 'sn': 'shona', 'sd': 'sindhi',
            'si': 'sinhala', 'sk': 'slovak', 'sl': 'slovenian',
            'so': 'somali', 'es': 'spanish', 'su': 'sundanese',
            'sw': 'swahili', 'sv': 'swedish', 'tg': 'tajik', 'ta': 'tamil',
            'te': 'telugu', 'th': 'thai', 'tr': 'turkish', 'uk': 'ukrainian',
            'ur': 'urdu', 'uz': 'uzbek', 'vi': 'vietnamese', 'cy': 'welsh',
            'xh': 'xhosa', 'yi': 'yiddish', 'yo': 'yoruba', 'zu': 'zulu',
            'fil': 'Filipino', 'he': 'Hebrew',
        }

        dbUsr = os.environ.get('dbUsr')
        dbPss = os.environ.get('dbPss')
        dbName = os.environ.get('dbName')
        self.dbs['db_users'] = usersAudioManager.connect(dbUsr, dbPss, dbName)
        self.dbs['db_audios'] = listAudioManager.connect(dbUsr, dbPss, dbName)
        self.dbs['db_trash_var'] = trashVariables.connect(dbUsr, dbPss, dbName)

        usersAudioManager.ensureIndexes(self.dbs['db_users'])
        listAudioManager.ensureIndexes(self.dbs['db_audios'])
        trashVariables.ensureIndexes(self.dbs['db_trash_var'])

        self.aux_vars['audioInfos'] = listAudioManager.getAllInfo(
            self.dbs['db_audios']
        )
        self.aux_vars['userAudios']: set[str] = usersAudioManager.getAllNames(
            self.dbs['db_users']
        )

        self.aux_vars['voice_cooldowns'] = {}
        self._voice_locks: dict[int, asyncio.Lock] = {}
        self._voice_pending: dict[int, int] = {}

    async def setup_hook(self) -> None:
        """Loads every cog necessary"""
        self.tree.on_error = self.on_app_command_error
        await self.log(f'Initializing MainCog.')
        await self.load_extension("cogs.mainCog")
        await self.log(f'Initializing AdminCog.')
        await self.load_extension("cogs.adminCog")

    async def on_ready(self) -> None:
        horario = {datetime.datetime.utcnow()}
        stringS = ("\n_________________New session "
                   f"({horario})_________________\n")
        stringS += f"\tUser Name: {str(self.user.name)}\n"
        stringS += f"\tUser ID:{str(self.user.id)}\n"
        stringS += ("_________________________________"
                    "_________________________________")
        await self.log(stringS)

        await self.change_presence(
            activity=discord.Activity(
                name=self.aux_vars['gameName'], url="https://play.barbie.com",
                type=discord.ActivityType.streaming, start=1,
                state='Epic Gamer Moment', details='Being Toxic',
                assets={
                    'large_image': 'ow_6', 'large_text': 'Scooby Dooby Doo',
                    'small_image': 'ow_6', 'small_text': 'Scooby Dooby Doo',
                }
            )
        )
        await self.log("\tGame title set.")

        if (self.user.name != self.aux_vars['botName']):
            await self.user.edit(username=self.aux_vars['botName'])
            await self.log(f"\tBot name updated [{self.aux_vars['botName']}].")

        await self.log('\tDone!')

    async def log(self, message: Any, printMessage: bool = True) -> None:
        sanitized = str(message).replace('\r', '\\r').replace('\n', '\\n')
        timestamp = datetime.datetime.utcnow()
        entry = f"[LOG]({timestamp}): {sanitized}"
        self._audit_logger.info(entry)

        if (printMessage):
            try:
                print(
                    f'[LOG]({timestamp}): [{sanitized}].',
                    file=sys.stderr,
                )
            except Exception as e:
                print(
                    f'[EXCEPTION ON PRINT]({timestamp}): [{e}].',
                    file=sys.stderr,
                )

    async def log_command_call(
        self,
        interaction: Union[discord.Interaction, commands.Context[Any]],
        **kwargs: Any,
    ) -> Union[discord.User, discord.Member]:
        if isinstance(interaction, discord.Interaction):
            author = interaction.user
        elif isinstance(interaction, commands.Context):
            author = interaction.author
        else:
            author = interaction.user

        admin = await self.validate_admin(interaction)
        admin_str = "[ADMIN]" * admin
        await self.log(
            (f"'/{interaction.command.qualified_name}'"
             f" from {admin_str}{author} ({author.id}). [{kwargs}]")
        )

        return author

    @staticmethod
    def _compute_queue_speed(pending: int) -> float:
        if pending <= 1:
            return 1.0
        return min(2.5, 1.0 + 0.25 * (pending - 1))

    @staticmethod
    def _build_atempo_filter(speed: float) -> str:
        speed = max(0.5, min(4.0, float(speed)))
        filters = []
        remaining = speed
        while remaining > 2.0:
            filters.append("atempo=2.0")
            remaining /= 2.0
        filters.append(f"atempo={remaining:.3f}")
        return ",".join(filters)

    def get_voice_lock(self, guild_id: int) -> asyncio.Lock:
        lock = self._voice_locks.get(guild_id)
        if lock is None:
            lock = asyncio.Lock()
            self._voice_locks[guild_id] = lock
        return lock

    async def play_audio_in_channel(
        self,
        channel: Optional[discord.VoiceChannel],
        file_path: str,
        auto_speed: bool = True,
    ) -> Optional[discord.VoiceClient]:
        """Play audio concurrently across guilds, queuing requests per guild."""
        if channel is None:
            await self.log('\tNo channel provided to connect.')
            return None

        guild_id = channel.guild.id
        self._voice_pending[guild_id] = self._voice_pending.get(guild_id, 0) + 1
        decremented = False
        voice_client = None

        try:
            async with self.get_voice_lock(guild_id):
                try:
                    pending = self._voice_pending.get(guild_id, 1)
                    speed = self._compute_queue_speed(pending) if auto_speed else 1.0
                    buf = await self.buffer_audio(file_path, speed=speed)

                    voice_client = channel.guild.voice_client
                    if voice_client is None or not voice_client.is_connected():
                        try:
                            voice_client = await channel.connect(timeout=5)
                        except Exception as e:
                            buf.close()
                            await self.log(f"\tRaised exception connecting to channel. [{e}]")
                            return None
                    elif voice_client.channel is None or voice_client.channel.id != channel.id:
                        await voice_client.move_to(channel)

                    source = BufferedOpusAudio(buf)
                    done = asyncio.Event()
                    loop = asyncio.get_running_loop()
                    play_errors = []

                    def _after_play(err: Optional[Exception]) -> None:
                        if err:
                            play_errors.append(err)
                        loop.call_soon_threadsafe(done.set)

                    if speed > 1.0:
                        await self.log(
                            f'\tPlaying "{file_path}" inside channel [{channel}] '
                            f'at {speed:.2f}x (queue={pending}).'
                        )
                    else:
                        await self.log(f'\tPlaying "{file_path}" inside channel [{channel}].')

                    voice_client.play(source, after=_after_play)
                    await done.wait()

                    if play_errors:
                        await self.log(f"\tPlayback error: [{play_errors[0]}]")
                    return voice_client
                finally:
                    decremented = True
                    remaining = self._voice_pending.get(guild_id, 1) - 1
                    if remaining <= 0:
                        self._voice_pending.pop(guild_id, None)
                        if voice_client is not None and voice_client.is_connected():
                            await self.log('\tAudio playback ended. Disconnecting')
                            await voice_client.disconnect()
                    else:
                        self._voice_pending[guild_id] = remaining
        finally:
            if not decremented:
                remaining = self._voice_pending.get(guild_id, 1) - 1
                if remaining <= 0:
                    self._voice_pending.pop(guild_id, None)
                else:
                    self._voice_pending[guild_id] = remaining

    async def audioDisconnect(self, voiceClient: discord.VoiceClient) -> None:
        # Function to async disconnect from voiceClient
        while voiceClient.is_playing():
            await asyncio.sleep(1)
        await self.log(f'\tAudio playback ended. Disconnecting')

        await voiceClient.disconnect()

    def checkForAudio(
        self,
        audioname: str,
        check_db: Any,
        audioFolder: str = "",
    ) -> bool:
        # Checks if audio is downloaded in bot folder
        if (not os.path.isfile(f'Audio/{audioFolder}' + audioname)):
            audio = usersAudioManager.getAudioFromDb(check_db, audioname)
            if (audio == -1):  # File not downloaded and doesn't exists in db
                return False
            else:  # Found file inside db
                os.makedirs(f'Audio/{audioFolder}', exist_ok=True)
                usersAudioManager.convertStringToAudio(
                    audio, f'Audio/{audioFolder}', audioname
                )
                return True

        return True  # File exists

    async def validate_admin(self, interaction: Any) -> int:
        """Checks if user can use admin commands"""
        if isinstance(interaction, discord.Interaction):
            author = interaction.user
        elif isinstance(interaction, commands.Context):
            author = interaction.author
        else:
            await self.log(
                (f'\tAsked validation of [{interaction}]'
                 f' of type [{type(interaction)}]. Unknown type denied.')
            )
            return 0

        owner = self.aux_vars.get('currentOwner')
        if not owner:
            return 0
        if (str(author.id) == str(owner)):
            return 1
        return 0

    def get_channel(
        self,
        interaction: discord.Interaction,
    ) -> Optional[discord.VoiceChannel]:
        author = interaction.user
        if (isinstance(author, discord.User)):
            for server in self.guilds:
                for channel in server.voice_channels:
                    for member in channel.members:
                        if (member == author):
                            return channel
        elif (isinstance(author, discord.Member)):
            if (author.voice is None):
                return None
            return author.voice.channel

        return None

    async def on_command_error(self, ctx: commands.Context[Any], error: commands.CommandError) -> None:
        """
        Global error handler for commands.
        """
        # Unwrap the original error if it's a CommandInvokeError
        if isinstance(error, commands.CommandInvokeError):
            error = error.original

        if isinstance(error, commands.MissingRequiredArgument):
            await self.log(f"You're missing a required argument: `{error.param.name}`")
        elif isinstance(error, commands.MissingPermissions):
            await self.log("You don't have the necessary permissions to run this command.")
        elif isinstance(error, commands.BadArgument):
            await self.log("Invalid argument provided.")
        elif isinstance(error, commands.CommandNotFound):
            pass
        else:
            await self.log(f"An unexpected error occurred: `{error}`")

    async def on_app_command_error(
        self, interaction: discord.Interaction, error: discord.app_commands.AppCommandError
    ) -> None:
        """Global error handler for application (slash) commands."""
        if isinstance(error, discord.app_commands.CommandInvokeError):
            error = error.original

        if isinstance(error, discord.app_commands.CommandOnCooldown):
            msg = f"Command on cooldown. Try again in {error.retry_after:.1f}s."
        elif isinstance(error, discord.app_commands.MissingPermissions):
            msg = "You don't have permission to use this command."
        else:
            await self.log(f"[APP_CMD_ERROR] {type(error).__name__}: {error}")
            msg = "An unexpected error occurred while executing this command."

        try:
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
        except Exception as send_err:
            await self.log(f"[APP_CMD_ERROR] Failed to send error response: {send_err}")

    def validate_audio_path(self, path: str) -> str:
        audio_root = os.path.realpath("Audio")
        resolved_path = os.path.realpath(path)
        if os.path.commonpath([audio_root, resolved_path]) != audio_root:
            raise ValueError("Audio path is outside the allowed Audio directory.")
        if not os.path.isfile(resolved_path):
            raise ValueError("Audio file does not exist.")
        return resolved_path

    async def buffer_audio(self, path: str, speed: float = 1.0) -> io.BytesIO:
        """Convert audio to opus in memory for fast playback (cross-platform)."""
        resolved_path = self.validate_audio_path(path)

        cmd = [
            "ffmpeg",
            "-i", resolved_path,
            "-map_metadata", "-1",
            "-f", "opus",
            "-c:a", "libopus",
            "-ar", "48000",
            "-ac", "2",
            "-b:a", "128k",
            "-loglevel", "warning",
            "-fec", "true",
            "-packet_loss", "15",
            "-blocksize", str(discord.FFmpegOpusAudio.BLOCKSIZE),
        ]
        if abs(speed - 1.0) > 1e-3:
            cmd.extend(["-filter:a", self._build_atempo_filter(speed)])
        cmd.append("pipe:1")

        def run_ffmpeg() -> bytes:
            return subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                check=True
            ).stdout

        data = await asyncio.to_thread(run_ffmpeg)
        return io.BytesIO(data)

    def _prune_voice_cooldowns(self, now: datetime.datetime) -> None:
        cooldowns = self.aux_vars['voice_cooldowns']
        if len(cooldowns) > 200:
            expired = [k for k, ts in cooldowns.items() if (now - ts).total_seconds() >= 300]
            for k in expired:
                cooldowns.pop(k, None)

    # Event on_voice_state_update
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        authorFile = f'{str(member.id)}.mp3'

        if (after.channel is not None and before.channel is None):
            if member.id == self.user.id:
                await self.log(
                    f'\tI entered {str(after.channel)}.'
                )
                return

            await self.log(
                f'{member.name} ({member.id}) entered {str(after.channel)}.'
            )

            cooldown_key = f'{member.id}_{after.channel.id}_{authorFile}'
            now = datetime.datetime.utcnow()
            self._prune_voice_cooldowns(now)
            if cooldown_key in self.aux_vars['voice_cooldowns']:
                elapsed = (now - self.aux_vars['voice_cooldowns'][cooldown_key]).total_seconds()
                if elapsed < 300:  # 5 minutos de cooldown
                    await self.log(
                        f'\tCooldown active. '
                        f'{int(300 - elapsed)}s remaining.'
                    )
                    return

            if authorFile not in self.aux_vars['userAudios']:
                return

            has_audio = await asyncio.to_thread(
                self.checkForAudio,
                authorFile,
                self.dbs['db_users'],
                'Users/',
            )

            if not has_audio:
                return
            await self.log(f'\tIt triggered a sound.')

            await self.log(f'\tOpening "{authorFile}".')
            await self.play_audio_in_channel(after.channel, f'Audio/Users/{authorFile}')

        elif (after.channel is None and before.channel is not None):
            now = datetime.datetime.utcnow()
            cooldown_key = f'{member.id}_{before.channel.id}_{authorFile}'
            self.aux_vars['voice_cooldowns'][cooldown_key] = now
            self._prune_voice_cooldowns(now)


def main() -> None:
    handler = RotatingFileHandler(
        filename='discord.log',
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding='utf-8',
    )

    client = MyClient()
    client.run(os.environ.get('token'), log_handler=handler, root_logger=True, log_level=logging.INFO)


if __name__ == '__main__':
    main()
