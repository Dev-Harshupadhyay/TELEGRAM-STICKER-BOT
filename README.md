<div align="center">
  <img src="logo.png" alt="Harsh Sticker Logo" width="200" height="200"/>
  <h1>🌟 Harsh Sticker Bot 🌟</h1>
  <p><b>Advanced Telegram to WhatsApp Sticker Converter</b></p>
  <p><i>Your ultimate tool for downloading and converting Telegram Stickers directly into WhatsApp, customized for Termux and Android.</i></p>
</div>

---

## ✨ Features

- **Personalized by Default:** Built specially for **Harshu**. WhatsApp sticker packs are created with "Harshu" as the default name. (Changeable in settings!).
- **Custom Brand:** **Harsh Sticker** Android application tailored with custom branding and logos.
- **Convert & Download:** Extracts animated & static stickers from Telegram and converts them to WhatsApp format cleanly.
- **Multiple Fonts & Titles:** Customize pack names with up to 12 different cool fonts and custom pack titles.
- **Fully Termux Ready:** Python bot optimized to run flawlessly in your Android Termux app.
- **Smart Split:** Automatically splits large packs so they safely sync with WhatsApp limits (up to 30 animated, 50 static).

## 📥 Components

This project has two parts:
1. **Termux Bot (`Termux_Bot/`)** – The Telegram bot that extracts stickers and bundles them into WhatsApp-friendly `.zip` files.
2. **Harsh Sticker App (`HarshSticker.apk`)** – The Android app to import those downloaded sticker ZIPs straight into your WhatsApp!

---

## 🚀 How to Run the Bot on Termux

1. **Clone the Repo:**
   ```bash
   git clone https://github.com/Dev-Harshupadhyay/TELEGRAM-STICKER-BOT.git
   cd TELEGRAM-STICKER-BOT/Termux_Bot
   ```

2. **Run the Installer:**
   This sets up Python, FFmpeg, and installs all the required modules.
   ```bash
   bash install_termux.sh
   ```

3. **Start the Bot:**
   ```bash
   python bot.py
   ```
   *Note: On first run, it will prompt you for your `BOT_TOKEN`, `API_ID`, and `API_HASH`.*

---

## 📱 How to Use the Android App

1. Download the `HarshSticker.apk` from the latest release or from the repo.
2. Install it on your Android device.
3. Once your Termux bot gives you a `.zip` file from a Telegram link, open the ZIP file using the **Harsh Sticker** app.
4. Click **"Add to WhatsApp"** to save it!

---

<div align="center">
  <i>Developed and personalized for Harshu.</i>
</div>
