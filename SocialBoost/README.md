# SocialBoost

A starter application for genuine social-media audience growth. Includes:
- Expo React Native app (Android + web-capable)
- FastAPI backend
- PostgreSQL-ready configuration (SQLite default for local testing)
- EAS Android APK build profile

## Important
This is a functional starter/prototype, not a live growth service. Social metrics shown in the app are demo data until a user connects an eligible account through official platform OAuth/API approval. It does not buy followers, generate artificial views, or automate likes.

## Requirements
- Node.js 20+ (Node 22 recommended)
- Python 3.11+
- Expo Go for quick phone preview, or an Expo/EAS account for APK build
- PostgreSQL optional for local backend; SQLite is used by default

## 1. Start backend (Windows PowerShell)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
API docs: http://127.0.0.1:8000/docs

For PostgreSQL, set DATABASE_URL in backend/.env:
`postgresql+psycopg://socialboost_app:YOUR_PASSWORD@localhost:5432/socialboost`

## 2. Start mobile app
In a second terminal:
```powershell
cd mobile
npm install
npx expo start
```
- Press `w` to open web preview.
- Scan QR code with Expo Go on Android.
- For a physical phone, set `EXPO_PUBLIC_API_URL` in `mobile/.env` to your computer's LAN IP, e.g. `http://192.168.1.10:8000`. Do not use localhost on the phone.

## 3. Build Android APK
An Android SDK/Gradle toolchain and Android signing/build environment are not present in this generated workspace, so an APK could not be compiled here. The project includes EAS configuration for a cloud APK build.

Install/login:
```powershell
npm install -g eas-cli
eas login
cd mobile
npm install
eas build:configure
eas build --platform android --profile preview
```
The `preview` profile is configured to produce an installable APK. EAS will provide a build page and APK link after the cloud build completes. You must use your own Expo account and review any build charges/limits.

## 4. API base URL
- Android emulator: `http://10.0.2.2:8000`
- Android physical device: `http://YOUR_PC_LAN_IP:8000`
- Web/local browser: `http://127.0.0.1:8000`

Set `EXPO_PUBLIC_API_URL` in `mobile/.env` to override the default.

## 5. Social integrations
The Connect buttons currently explain the integration status and are intentionally not wired to platform credentials. To activate real integrations, register developer apps and implement official OAuth flows, approved scopes, token encryption, and platform app review:
- YouTube Data API / YouTube Analytics API
- Meta Graph API / Instagram Graph API
- Meta Marketing API for Facebook/Instagram ad campaign management
- Google Ads API for YouTube promotion campaign management

Never ask users to share social-media passwords. Do not commit OAuth secrets or `.env` files.
