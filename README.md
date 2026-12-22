# Discord Bot  

Created for personal use

## Setup the bot  
  
- Add your token to the environment variable token.
- Add your MongoDB database user to the environment variable dbUsr.
- Add your MongoDB database password to the environment variable dbPss.
- Add your MongoDB database name + server to the environment variable dbName. (e.g."cooldatabase-duxcf")

Optional environment variables:
- Change currentOwner to your Discord id to enable admin commands
- Change wolframKey variable to your wolfram key to enable wolfram queries.  
- Change botName to select which name the bot will have
- Change gameName to select which game the bot will play
- Change TZ to your timezone code. This is usually used for loggers.

## Documentation  
  
Use the slash command /help in any text chat with the bot

## Deployment & Auto-Update (Linux VM / Google Cloud)

The VM uses `systemd` to keep the bot running continuously and a `systemd timer` to poll the GitHub `main` branch every minute (zero cost, works with dynamic IPs, and requires no SSH keys stored on GitHub).

### First-time VM setup

1. SSH into the VM and **stop any old bot instance** running inside `screen`/`tmux`/terminal (so two instances do not run at the same time).
2. Navigate to the repository directory, pull the latest code, upgrade dependencies, and run the installer (as your regular user, **without** `sudo`):

```bash
cd /path/to/your/DiscordBot
git pull origin main
python3 -m pip install -r requirements.txt --upgrade
bash deploy/install_systemd.sh
```

> If your system Python (Debian/Ubuntu) complains about *externally-managed-environment* during `pip install`, add `--break-system-packages`.

`deploy/install_systemd.sh` installs and enables:
- `discordbot.service` — keeps the bot running and automatically restarts it on crash or VM reboot.
- `discordbot-updater.service` — runs `deploy/update_bot.sh` (`git pull --ff-only`, upgrades Python packages if `requirements.txt` changed, and restarts the bot).
- `discordbot-updater.timer` — triggers the update check every minute.
- `/etc/sudoers.d/discordbot-updater` — least-privilege `NOPASSWD` rule allowing only `systemctl restart discordbot.service`.

After the bot starts with new slash commands or changed parameters, run `/admin sync` in Discord.

### Day-to-day updates

1. Edit the code locally (and test it if needed).
2. Push to the `main` branch:

```bash
git add .
git commit -m "your commit message"
git push origin main
```

3. Wait about 1 minute. The VM automatically runs `git pull --ff-only`, updates Python packages if `requirements.txt` changed, and restarts `discordbot.service`.
4. Run `/admin sync` in Discord **only** if you added or changed slash command names or parameters.

### Checking logs and status

Use `deploy/logs.sh` on the VM:

```bash
bash deploy/logs.sh              # Live bot logs (Ctrl+C to exit)
bash deploy/logs.sh bot 100      # Last 100 bot log lines, live
bash deploy/logs.sh updater      # History of update checks and deploys
bash deploy/logs.sh status       # Status of the bot service and updater timer
bash deploy/logs.sh errors       # Recent warnings and errors only
bash deploy/logs.sh file         # Tail log.txt live
```

### Stopping, restarting, or disabling the bot

```bash
sudo systemctl stop discordbot                 # Stop the bot now
sudo systemctl start discordbot                # Start the bot again
sudo systemctl restart discordbot              # Restart manually
sudo systemctl disable --now discordbot        # Stop now and disable on boot
```

> **Note:** if the bot is stopped and a new commit is pushed to `main`, the auto-updater may bring it back up when it runs `restart`. To keep it stopped across pushes, pause the timer as well:
>
> ```bash
> sudo systemctl stop discordbot-updater.timer           # Pause the auto-updater
> sudo systemctl disable --now discordbot-updater.timer  # Pause and disable on boot
> ```
>
> To re-enable everything later:
>
> ```bash
> sudo systemctl enable --now discordbot-updater.timer
> sudo systemctl enable --now discordbot
> ```
