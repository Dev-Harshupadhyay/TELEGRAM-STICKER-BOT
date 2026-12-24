<div align="center">
  <img src="logo.png" alt="Harsh Sticker Logo" width="200" height="200"/>
  <h1>🌟 Harsh Sticker Bot 🌟</h1>
  <p><b>Ultimate Telegram to WhatsApp Sticker Converter for Termux</b></p>
  
  <a href="https://github.com/Dev-Harshupadhyay/TELEGRAM-STICKER-BOT/actions">
    <img src="https://img.shields.io/github/actions/workflow/status/Dev-Harshupadhyay/TELEGRAM-STICKER-BOT/android.yml?style=for-the-badge&logo=github&label=APK%20Build" alt="APK Build Status">
  </a>
</div>

---

## 📲 Download Android App

**Harsh Sticker** app is automatically built in the cloud by GitHub. 

👉 **[⬇️ Download HarshSticker APK (Latest Build)](https://github.com/Dev-Harshupadhyay/TELEGRAM-STICKER-BOT/actions/workflows/android.yml)**

**How to download your APK:**
1. Click the link above.
2. Click on the most recent workflow run (the one with the green checkmark ✅).
3. Scroll down to the **Artifacts** section at the bottom of the page.
4. Click on **`HarshSticker_APK`** to download the zip file containing your app!

---

## ✨ Advanced Features

- **👑 Personalized Branding:** Built specially for **Harshu** with custom logos, UI, and default sticker pack names set to "Harshu" (Changeable via settings).
- **🚀 Highest Sticker Limits:** 
  - **Static Stickers:** Extracts up to **120 stickers** per pack (Maximum allowed by Telegram API).
  - **Animated / Video Stickers:** Extracts up to **50 stickers** per pack (Maximum allowed by Telegram API).
- **💻 Termux Optimized:** Written in Python, perfectly tailored to run 24/7 on your Android Termux app without crashes.
- **🔤 Font Customization:** Choose from 12 stylish fonts to customize your WhatsApp pack titles.
- **✂️ Smart Split:** Automatically chunks massive Telegram sticker packs so they can easily sync within WhatsApp's strict size limits.
- **⚡ Direct WhatsApp Import:** Seamlessly converts Telegram `.webm`/`.tgs`/`.webp` into a `.zip` file that is imported in one click via the Android app.

---

## 🛠️ How to Run the Bot on Termux

Run these exact commands one by one in your Termux application to start your bot:

```bash
# 1. Update Termux and install git
pkg update -y && pkg upgrade -y
pkg install git -y

# 2. Clone your repository
git clone https://github.com/Dev-Harshupadhyay/TELEGRAM-STICKER-BOT.git

# 3. Open the bot folder
cd TELEGRAM-STICKER-BOT/Termux_Bot

# 4. Run the auto-installer (Installs Python, FFmpeg, and dependencies automatically)
bash install_termux.sh

# 5. Start your Bot!
python bot.py
```

> **Note:** On your very first run, the bot will ask for your `BOT_TOKEN`, `API_ID`, and `API_HASH`. Just paste them in, and you are good to go!

---

## ⚙️ How to Use (Bot + App Workflow)

1. Send any **Telegram Sticker Pack Link** to your bot in Telegram.
2. The bot will download, convert (Static, Animated, Video), and reply with a clean `.zip` file.
3. Open the **Harsh Sticker App** on your phone.
4. Select the `.zip` file you just downloaded from Telegram.
5. Tap **"Add to WhatsApp"** and enjoy your custom stickers!

---
<div align="center">
  <i>Designed, Developed, and Branded exclusively for <b>Harshu</b>.</i>
</div>
