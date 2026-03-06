# ⚡ Discord Bot + Dashboard Web

Bot Discord avec interface web de gestion, déployable en 1 clic sur **Railway**.

---

## 📁 Structure

```
discord-bot/
├── bot.py            ← Bot Discord + API Flask (sert aussi le dashboard)
├── dashboard.html    ← Interface web (servie par Flask à la racine /)
├── requirements.txt
├── Procfile          ← Point d'entrée Railway
├── railway.toml      ← Config Railway (healthcheck, restart policy)
├── nixpacks.toml     ← Python 3.11 via Nixpacks
├── .gitignore
├── .env.example      ← Modèle pour les variables d'environnement
└── README.md
```

---

## 🚀 Déploiement sur Railway

### 1. Préparer le repo Git
```bash
git init
git add .
git commit -m "init discord bot"
```

### 2. Créer un projet sur Railway
1. Aller sur **https://railway.app** → **New Project**
2. Choisir **Deploy from GitHub repo** (ou **Empty Project** + push manuel)
3. Connecter ton repo GitHub

### 3. Ajouter la variable d'environnement
Dans Railway → ton service → **Variables** → **New Variable** :

| Nom             | Valeur                  |
|-----------------|-------------------------|
| `DISCORD_TOKEN` | `ton_token_discord_ici` |

> Railway injecte automatiquement la variable `PORT` — pas besoin de la définir.

### 4. Générer un domaine public
Railway → ton service → **Settings** → **Networking** → **Generate Domain**

Ton dashboard sera accessible à l'URL générée (ex: `https://monbot.up.railway.app`).

### 5. C'est tout ! 🎉
Railway détecte automatiquement Python, installe les dépendances et lance le bot.

---

## 🔑 Obtenir un token Discord

1. Aller sur **https://discord.com/developers/applications**
2. **New Application** → donner un nom
3. Onglet **Bot** → **Reset Token** → copier le token
4. Activer **Message Content Intent** et **Server Members Intent**
5. **OAuth2 → URL Generator** → cocher `bot` → permissions :
   - Send Messages, Read Messages/View Channels
   - Manage Messages, Kick Members, Ban Members
6. Copier l'URL générée → l'ouvrir pour inviter le bot sur ton serveur

---

## 💬 Commandes Discord

| Commande                  | Description                    | Permission       |
|---------------------------|--------------------------------|------------------|
| `!ping`                   | Latence du bot                 | —                |
| `!info`                   | Infos du serveur               | —                |
| `!say <message>`          | Faire parler le bot            | Manage Messages  |
| `!clear [n]`              | Supprimer n messages (défaut 5)| Manage Messages  |
| `!embed <titre> <desc>`   | Envoyer un embed stylisé       | Manage Messages  |
| `!kick @user [raison]`    | Expulser un membre             | Kick Members     |
| `!ban @user [raison]`     | Bannir un membre               | Ban Members      |

---

## 🌐 API REST

Toutes les routes sont relatives — accessibles depuis l'URL Railway.

| Méthode | Route          | Description                      |
|---------|----------------|----------------------------------|
| GET     | `/`            | Dashboard web                    |
| GET     | `/api/status`  | Statut du bot                    |
| GET     | `/api/guilds`  | Liste des serveurs et salons     |
| GET     | `/api/logs`    | 200 derniers événements          |
| POST    | `/api/send`    | Envoyer un message dans un salon |
| POST    | `/api/clear`   | Purger des messages              |

---

## 🛠️ Développement local

```bash
# 1. Copier et remplir le token
cp .env.example .env

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Lancer
python bot.py

# 4. Ouvrir http://localhost:5000
```
