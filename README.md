# Bot Telegram - Annonces Shein automatiques

Envoie un lien Shein (affilié) au bot → il publie automatiquement une annonce
avec photo, titre et prix.

## 1. Configuration locale (test avant déploiement)

```bash
python -m venv venv
source venv/bin/activate      # sous Windows : venv\Scripts\activate
pip install -r requirements.txt

export BOT_TOKEN="ton_token_botfather"
export CHANNEL_ID="-100xxxxxxxxxx"   # optionnel

python bot.py
```

## 2. Mise sur GitHub

```bash
git init
git add .
git commit -m "Bot Telegram Shein - version initiale"
git branch -M main
git remote add origin https://github.com/TON_PSEUDO/NOM_DU_REPO.git
git push -u origin main
```

⚠️ Ne jamais committer le token dans le code. Il ne doit exister que comme
variable d'environnement (voir `.gitignore` qui exclut déjà `.env`).

## 3. Déploiement sur Railway

1. Va sur https://railway.app et connecte-toi (via GitHub).
2. **New Project** → **Deploy from GitHub repo** → sélectionne ton repo.
3. Railway détecte automatiquement Python (`requirements.txt` + `runtime.txt`).
4. Va dans l'onglet **Variables** du service et ajoute :
   - `BOT_TOKEN` = ton token BotFather
   - `CHANNEL_ID` = ID du channel (optionnel)
   - `ALLOWED_USER_IDS` = les 2 ID Telegram autorisés, séparés par une virgule
     (ex: `123456789,987654321`). Pour connaître ton ID, envoie un message à
     [@userinfobot](https://t.me/userinfobot) sur Telegram. Sans cette
     variable, le bot répond à n'importe qui.
5. Dans **Settings**, vérifie que la commande de démarrage utilise bien le
   `Procfile` (`worker: python bot.py`). Railway lance ça comme un processus
   de fond en continu — pas besoin de port HTTP puisque le bot fonctionne en
   polling.
6. Déploie. Dans les **Logs**, tu dois voir : `Bot démarré, en attente de liens Shein...`

C'est tout : le bot tourne 24/7 sur Railway, redémarre automatiquement en cas
de crash, et se redéploie à chaque `git push`.

## Alternatives à Railway

- **Render** (service "Background Worker", même principe de variables d'env)
- **Fly.io**
- Un petit VPS (Hetzner, OVH...) avec `systemd` ou `screen`/`tmux`

## Bonnes pratiques

- Régénère le token via @BotFather (`/revoke`) si jamais il a été exposé
  (commit accidentel, capture d'écran, etc.).
- Railway a un plan gratuit limité en heures ; surveille ta conso ou passe
  sur un plan payant si le bot doit tourner en continu tout le mois.
