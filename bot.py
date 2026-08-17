"""
Bot Telegram - Publication automatique d'annonces Shein
=========================================================

Fonctionnement :
1. Tu envoies un lien Shein (affilié) au bot, en message privé ou dans un groupe.
2. Le bot va chercher la page produit et extrait le titre, la photo et le prix
   (via les balises Open Graph / métadonnées présentes dans la page).
3. Il publie une annonce formatée (photo + prix + lien) :
   - soit en réponse directe dans le chat où tu as envoyé le lien,
   - soit automatiquement sur un channel/groupe si CHANNEL_ID est configuré.

Installation :
    pip install -r requirements.txt

Configuration (variables d'environnement, ou modifie directement les valeurs ci-dessous) :
    BOT_TOKEN   -> token donné par @BotFather
    CHANNEL_ID  -> (optionnel) id du channel/groupe où publier, ex: -1001234567890
                   Si non défini, le bot répond dans le chat où le lien a été envoyé.

Lancement :
    python bot.py
"""

import os
import re
import logging
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BOT_TOKEN = os.environ.get("BOT_TOKEN", "TON_TOKEN_ICI")
CHANNEL_ID = os.environ.get("CHANNEL_ID")  # ex: "-1001234567890", ou None

# IDs Telegram des 2 seules personnes autorisées à utiliser le bot.
# Variable d'environnement ALLOWED_USER_IDS = "123456789,987654321"
# Pour connaître ton ID : envoie un message à @userinfobot sur Telegram.
ALLOWED_USER_IDS = {
    int(uid.strip())
    for uid in os.environ.get("ALLOWED_USER_IDS", "").split(",")
    if uid.strip().isdigit()
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}

URL_REGEX = re.compile(r"https?://\S+")


def extraire_infos_produit(url: str) -> dict | None:
    """Va chercher la page produit et extrait titre / image / prix."""
    try:
        # On suit les redirections (les liens affiliés/raccourcis redirigent vers la vraie page produit)
        resp = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.error(f"Erreur de récupération de la page : {e}")
        return None

    soup = BeautifulSoup(resp.text, "html.parser")

    def meta(*names):
        for name in names:
            tag = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
            if tag and tag.get("content"):
                return tag["content"].strip()
        return None

    titre = meta("og:title", "twitter:title")
    image = meta("og:image", "twitter:image")
    prix = meta("product:price:amount", "og:price:amount", "twitter:data1")
    devise = meta("product:price:currency", "og:price:currency") or "EUR"

    # Fallback : certains sites planquent le prix dans le JSON-LD (schema.org)
    if not prix:
        for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
            if script.string and '"price"' in script.string:
                match = re.search(r'"price"\s*:\s*"?([\d.,]+)"?', script.string)
                if match:
                    prix = match.group(1)
                    break

    if not titre and not image and not prix:
        return None

    return {
        "titre": titre or "Article Shein",
        "image": image,
        "prix": prix,
        "devise": devise,
        "url": url,
    }


async def gerer_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if not message or not message.text:
        return

    user_id = message.from_user.id if message.from_user else None
    if ALLOWED_USER_IDS and user_id not in ALLOWED_USER_IDS:
        logger.warning(f"Accès refusé pour l'utilisateur {user_id}")
        await message.reply_text("⛔ Tu n'es pas autorisé à utiliser ce bot.")
        return

    urls = URL_REGEX.findall(message.text)
    urls = [u for u in urls if "shein" in urlparse(u).netloc.lower() or "shein" in u.lower()]

    if not urls:
        return  # on ignore les messages sans lien Shein

    for url in urls:
        await message.reply_text("🔎 Récupération des infos produit...")
        infos = extraire_infos_produit(url)

        if not infos:
            await message.reply_text(
                "❌ Impossible de récupérer automatiquement les infos de cet article "
                "(la page a peut-être bloqué la requête). Tu peux les renseigner à la main."
            )
            continue

        prix_txt = f"{infos['prix']} {infos['devise']}" if infos["prix"] else "Prix non trouvé"
        legende = (
            f"🛍️ <b>{infos['titre']}</b>\n\n"
            f"💰 Prix : <b>{prix_txt}</b>\n\n"
            f"🔗 <a href=\"{infos['url']}\">Voir l'article</a>"
        )

        cible = CHANNEL_ID if CHANNEL_ID else message.chat_id

        try:
            if infos["image"]:
                await context.bot.send_photo(
                    chat_id=cible,
                    photo=infos["image"],
                    caption=legende,
                    parse_mode=ParseMode.HTML,
                )
            else:
                await context.bot.send_message(
                    chat_id=cible,
                    text=legende,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=False,
                )
        except Exception as e:
            logger.error(f"Erreur d'envoi : {e}")
            await message.reply_text(f"❌ Erreur lors de la publication : {e}")


def main() -> None:
    if BOT_TOKEN == "TON_TOKEN_ICI":
        raise SystemExit(
            "⚠️  Configure ton BOT_TOKEN (variable d'environnement ou directement dans le script)."
        )
    if not ALLOWED_USER_IDS:
        logger.warning(
            "⚠️  ALLOWED_USER_IDS n'est pas configuré : le bot répondra à TOUT LE MONDE."
        )
    else:
        logger.info(f"Utilisateurs autorisés : {ALLOWED_USER_IDS}")

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, gerer_message))

    logger.info("Bot démarré, en attente de liens Shein...")
    app.run_polling()


if __name__ == "__main__":
    main()
