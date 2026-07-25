# PowerTrace Upgrade & Security Migration Guide (v1.0.0 -> v1.1.0)

This guide walks you through upgrading an existing PowerTrace installation to version 1.1.0, configuring `.env` environment variables, revoking exposed Telegram credentials, and updating ESP32 firmware.

---

## Step 1: Revoke & Regenerate Telegram Bot Token (CRITICAL)

Because the Telegram Bot Token was exposed in previous git commits, you **must revoke it immediately**:

1. Open Telegram and message `@BotFather`.
2. Send command `/revoke` and select your bot.
3. BotFather will issue a **new bot token**.
4. Copy the new token to your clipboard.

---

## Step 2: Configure Local `.env` File

1. In your project root, create a `.env` file from the provided template:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and set your credentials:
   ```ini
   APP_ENV=development
   HOST=0.0.0.0
   PORT=8000
   CORS_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
   TELEGRAM_BOT_TOKEN=123456789:YOUR_NEW_REGENERATED_TOKEN_HERE
   TELEGRAM_CHAT_ID=7756604805
   ```
3. Verify `.env` is ignored by Git:
   ```bash
   git check-ignore -v .env
   ```
   *Expected output: `.gitignore:21:*.env .env`*

---

## Step 3: Install Updated Dependencies

Install the updated Python requirements including `python-dotenv`, `fastapi`, `uvicorn`, `httpx`, and `pydantic`:
```bash
pip install -r requirements.txt
```

---

## Step 4: Update ESP32 Firmware (`powertrace.ino`)

1. Open `powertrace.ino` in Arduino IDE or VS Code PlatformIO.
2. Update the `SERVER_URL` definition to point to your API server IP or ngrok domain:
   ```cpp
   #define SERVER_URL "http://192.168.1.100:8000/predict"
   ```
3. Re-flash the ESP32 node via USB.

---

## Step 5: Test System Startup

1. Run the API server:
   ```bash
   python api.py
   ```
2. Verify startup output indicates clean configuration loading:
   ```
   [INFO] [PowerTrace]: Settings loaded successfully. Host: 0.0.0.0 Port: 8000 Telegram Configured: True
   [INFO] [PowerTrace]: Starting PowerTrace API on 0.0.0.0:8000...
   ```
3. Test health endpoint:
   ```bash
   curl http://localhost:8000/health
   ```
