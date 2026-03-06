import discord
from discord.ext import commands
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import threading
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()  # ignoré sur Railway (vars injectées directement)

# ──────────────────────────────────────────
#  Shared state between bot & web API
# ──────────────────────────────────────────
logs = []
MAX_LOGS = 200

def add_log(entry: dict):
    entry["timestamp"] = datetime.utcnow().isoformat()
    logs.insert(0, entry)
    if len(logs) > MAX_LOGS:
        logs.pop()

# ──────────────────────────────────────────
#  Discord Bot
# ──────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅  Connecté en tant que {bot.user} (ID: {bot.user.id})")
    add_log({"type": "system", "content": f"Bot connecté : {bot.user}"})

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    add_log({
        "type":    "message",
        "guild":   message.guild.name if message.guild else "DM",
        "channel": str(message.channel),
        "author":  str(message.author),
        "content": message.content,
    })
    await bot.process_commands(message)

# ── Commandes ──────────────────────────────

@bot.command(name="ping")
async def ping(ctx):
    latency = round(bot.latency * 1000)
    await ctx.send(f"🏓 Pong ! `{latency} ms`")
    add_log({"type": "command", "cmd": "ping", "author": str(ctx.author)})

@bot.command(name="say")
@commands.has_permissions(manage_messages=True)
async def say(ctx, *, text: str):
    await ctx.message.delete()
    await ctx.send(text)
    add_log({"type": "command", "cmd": "say", "author": str(ctx.author), "content": text})

@bot.command(name="clear")
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int = 5):
    deleted = await ctx.channel.purge(limit=amount)
    await ctx.send(f"🧹 {len(deleted)} messages supprimés.", delete_after=4)
    add_log({"type": "command", "cmd": "clear", "author": str(ctx.author), "count": len(deleted)})

@bot.command(name="kick")
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="Aucune raison fournie"):
    await member.kick(reason=reason)
    await ctx.send(f"👢 {member} a été expulsé. Raison : {reason}")
    add_log({"type": "command", "cmd": "kick", "author": str(ctx.author), "target": str(member)})

@bot.command(name="ban")
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="Aucune raison fournie"):
    await member.ban(reason=reason)
    await ctx.send(f"🔨 {member} a été banni. Raison : {reason}")
    add_log({"type": "command", "cmd": "ban", "author": str(ctx.author), "target": str(member)})

@bot.command(name="info")
async def info(ctx):
    embed = discord.Embed(title="📊 Info Serveur", color=0x5865F2)
    embed.add_field(name="Serveur",  value=ctx.guild.name,                            inline=True)
    embed.add_field(name="Membres",  value=ctx.guild.member_count,                    inline=True)
    embed.add_field(name="Création", value=ctx.guild.created_at.strftime("%d/%m/%Y"), inline=True)
    await ctx.send(embed=embed)

@bot.command(name="embed")
@commands.has_permissions(manage_messages=True)
async def embed_cmd(ctx, title: str, *, description: str):
    embed = discord.Embed(title=title, description=description, color=0x5865F2)
    embed.set_footer(text=f"Envoyé par {ctx.author}")
    await ctx.send(embed=embed)
    add_log({"type": "command", "cmd": "embed", "author": str(ctx.author)})

# ──────────────────────────────────────────
#  Flask Web API
# ──────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
CORS(app)

@app.route("/")
def dashboard():
    return send_from_directory(BASE_DIR, "dashboard.html")

def get_guild_data():
    guilds = []
    for g in bot.guilds:
        guilds.append({
            "id":      str(g.id),
            "name":    g.name,
            "members": g.member_count,
            "channels": [
                {"id": str(c.id), "name": c.name}
                for c in g.channels if isinstance(c, discord.TextChannel)
            ],
        })
    return guilds

@app.route("/api/status")
def api_status():
    if not bot.is_ready():
        return jsonify({"online": False})
    return jsonify({
        "online":   True,
        "username": str(bot.user),
        "latency":  round(bot.latency * 1000),
        "guilds":   len(bot.guilds),
        "users":    sum(g.member_count for g in bot.guilds),
    })

@app.route("/api/guilds")
def api_guilds():
    return jsonify(get_guild_data())

@app.route("/api/logs")
def api_logs():
    return jsonify(logs)

@app.route("/api/send", methods=["POST"])
def api_send():
    data       = request.json or {}
    channel_id = data.get("channel_id")
    message    = data.get("message", "").strip()
    if not channel_id or not message:
        return jsonify({"error": "channel_id et message requis"}), 400
    channel = bot.get_channel(int(channel_id))
    if not channel:
        return jsonify({"error": "Salon introuvable"}), 404
    import asyncio
    future = asyncio.run_coroutine_threadsafe(channel.send(message), bot.loop)
    try:
        future.result(timeout=5)
        add_log({"type": "web_send", "channel": channel.name, "content": message})
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/clear", methods=["POST"])
def api_clear():
    data       = request.json or {}
    channel_id = data.get("channel_id")
    amount     = int(data.get("amount", 5))
    channel    = bot.get_channel(int(channel_id)) if channel_id else None
    if not channel:
        return jsonify({"error": "Salon introuvable"}), 404
    import asyncio
    async def do_purge():
        deleted = await channel.purge(limit=amount)
        return len(deleted)
    future = asyncio.run_coroutine_threadsafe(do_purge(), bot.loop)
    try:
        count = future.result(timeout=10)
        add_log({"type": "web_clear", "channel": channel.name, "count": count})
        return jsonify({"ok": True, "deleted": count})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ──────────────────────────────────────────
#  Démarrage
# ──────────────────────────────────────────
def run_flask():
    # Railway injecte PORT automatiquement
    port = int(os.environ.get("PORT", 5000))
    print(f"🌐 Dashboard sur le port {port}")
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)

if __name__ == "__main__":
    TOKEN = os.getenv("DISCORD_TOKEN")
    if not TOKEN:
        raise ValueError("❌  DISCORD_TOKEN manquant ! Ajoute-le dans Railway → Variables")

    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    bot.run(TOKEN)
