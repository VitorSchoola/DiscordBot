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

## Deploy e Auto-Update (VM Linux / Google Cloud)

A VM utiliza `systemd` para manter o bot rodando continuamente e um `systemd timer` para checar a branch `main` no GitHub a cada 1 minuto (custo zero, funciona com IP dinâmico e não precisa de chave SSH no GitHub).

### Primeira configuração na VM

1. Acesse a VM via SSH e **pare qualquer instância antiga** do bot rodando em `screen`/`tmux`/terminal (para não ficarem duas instâncias ao mesmo tempo).
2. Entre na pasta do repositório, atualize o código e as dependências e rode o instalador (como usuário normal, **sem** `sudo` na frente):

```bash
cd /caminho/do/seu/DiscordBot
git pull origin main
python3 -m pip install -r requirements.txt --upgrade
bash deploy/install_systemd.sh
```

> Se o Python global (Debian/Ubuntu) reclamar de *externally-managed-environment* no passo do `pip`, adicione `--break-system-packages`.

O script `deploy/install_systemd.sh` instala e ativa:
- `discordbot.service` — mantém o bot rodando e reinicia automaticamente se cair ou a VM reiniciar.
- `discordbot-updater.service` — executa `deploy/update_bot.sh` (faz `git pull --ff-only`, atualiza o `pip` se `requirements.txt` mudou e reinicia o bot).
- `discordbot-updater.timer` — dispara a checagem a cada 1 minuto.
- `/etc/sudoers.d/discordbot-updater` — permissão `NOPASSWD` restrita apenas para `systemctl restart discordbot.service`.

Após o bot subir pela primeira vez com novos slash commands/parâmetros, rode `/admin sync` no Discord.

### Como atualizar o bot no dia a dia

1. Edite o código localmente (e teste, se quiser).
2. Envie para a branch `main`:

```bash
git add .
git commit -m "sua mensagem"
git push origin main
```

3. Aguarde cerca de 1 minuto. A VM sozinha faz `git pull --ff-only`, atualiza dependências se `requirements.txt` mudou e reinicia o `discordbot.service`.
4. Rode `/admin sync` no Discord **apenas** se você adicionar ou alterar nomes/parâmetros de slash commands.

### Verificar logs e status

Use o script `deploy/logs.sh` na VM:

```bash
bash deploy/logs.sh              # Logs do bot ao vivo (Ctrl+C para sair)
bash deploy/logs.sh bot 100      # Últimas 100 linhas do bot, ao vivo
bash deploy/logs.sh updater      # Histórico das checagens/atualizações automáticas
bash deploy/logs.sh status       # Status do serviço do bot e do timer
bash deploy/logs.sh errors       # Apenas avisos e erros recentes
bash deploy/logs.sh file         # Acompanha o arquivo log.txt ao vivo
```

### Parar, reiniciar ou desativar o bot

```bash
sudo systemctl stop discordbot                 # Para o bot agora
sudo systemctl start discordbot                # Inicia o bot novamente
sudo systemctl restart discordbot              # Reinicia manualmente
sudo systemctl disable --now discordbot        # Para agora e não sobe no boot
```

> **Importante:** se você parar o bot e fizer um push novo na `main`, o updater pode religá-lo ao rodar `restart`. Para evitar isso enquanto o bot estiver parado, pause também o timer:
>
> ```bash
> sudo systemctl stop discordbot-updater.timer           # Pausa o auto-updater
> sudo systemctl disable --now discordbot-updater.timer  # Pausa e desativa no boot
> ```
>
> Para reativar depois:
>
> ```bash
> sudo systemctl enable --now discordbot-updater.timer
> sudo systemctl enable --now discordbot
> ```
