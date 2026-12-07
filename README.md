# ⚡ InboxAI — Multi-Inbox AI Executive Assistant & Opportunity Engine

> **"One place, all inboxes, zero noise, pure clarity."**

An automated AI executive assistant designed to unify 4–6 email inboxes (College, Personal, Projects, Career, Freelance), automatically drop OTPs, newsletters, and promotional spam, scout student scholarships and hackathons, and generate a daily morning & evening executive briefing delivered to a Flutter-aesthetic web dashboard and Telegram.

---

## 🚀 Key Features

1. **Zero-Friction Email Onboarding (< 60s per account)**
   - No Google Cloud Console OAuth setup required.
   - Uses secure Google App Passwords over IMAP SSL (`imap.gmail.com:993`).
   - App Passwords are encrypted at rest with Fernet (AES-128-CBC) symmetric encryption.

2. **Smart Noise Filtration & Inbox Triage**
   - Automatically detects and drops OTPs, 2FA codes, promotional marketing flyers, sale newsletters, and automated bot digests.
   - Highlights only high-signal messages: professors, team members, interview invites, recruiters, and deadlines.

3. **Opportunity & Tech Radar**
   - Tracks verified student opportunities:
     - **Scholarships**: FFE India Trust, Tata Capital Pankh, Reliance Foundation, IDFC FIRST Bank.
     - **Hackathons**: Smart India Hackathon (SIH), Devfolio bounties, Unstop challenges.
     - **Builder Tech Updates**: Breaking releases in FastAPI, Groq, Voice AI, Reasoning LLMs.

4. **Structured Daily Briefings**
   - Morning Briefing (8:00 AM) & Night Briefing (8:00 PM) scheduled automatically via APScheduler.
   - Powered by Groq (`llama-3.3-70b-versatile`) with graceful heuristic fallback.
   - Formatted into:
     - 🔴 High-priority Action Items by Account
     - 🎯 Opportunity Radar with deadlines and links
     - 💡 Daily Technical Drill (interview DSA / system design)
     - 🎯 Target #1 Priority for Tomorrow

5. **Multi-Channel Delivery**
   - **Modern Web Dashboard**: Mobile-responsive dark glassmorphism dashboard.
   - **Telegram Phone Delivery**: Formatted notifications sent directly to your phone.
   - **Flutter-Compatible REST API**: Serves `/briefing/latest` compatible with your existing Flutter app (`briefing_screen.dart`).

---

## 🛠️ Quickstart (Running in 1 Minute)

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Start the Application
```powershell
python run.py
```
Open **[http://localhost:8000](http://localhost:8000)** in your browser!

---

## 📋 Connecting Your Inboxes & Keys

### 1. Google App Password (Takes 60 seconds)
1. Ensure **2-Step Verification** is enabled on your Google account.
2. Go to: [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. App name: enter `InboxAgent` and click **Create**.
4. Copy the generated 16-letter password (e.g. `abcd efgh ijkl mnop`).
5. In the dashboard, click **"+ Add Inbox Account"**, select your category (College, Personal, Projects), paste the code, and click **"Test & Connect Inbox"**.

### 2. Groq AI Key (Free, Instant)
1. Go to [console.groq.com/keys](https://console.groq.com/keys)
2. Create a free key in 30 seconds.
3. In the dashboard, click **"Settings & Keys"** and paste your key.

### 3. Telegram Phone Delivery (Optional)
1. Open Telegram and search for `@BotFather`. Send `/newbot` to create your bot and copy your **Bot Token**.
2. Start a chat with your bot by sending it `/start`.
3. Find your numeric Chat ID by messaging `@userinfobot`.
4. In the dashboard, paste them into **"Settings & Keys"** and click **"Send Test Notification"**.

---

## 📱 Connecting to Your Existing Flutter App
Your existing Flutter app (`briefing_screen.dart`) can fetch directly from this backend:
```dart
const String kBackendUrl = 'http://localhost:8000'; // or your deployed URL
// Fetches /briefing/latest seamlessly!
```

---

## 📁 Architecture Overview

```
multi-inbox-agent/
├── backend/
│   └── app/
│       ├── api/          # inboxes.py, briefings.py, profile.py
│       ├── core/         # config.py, crypto.py, database.py
│       ├── models/       # db_models.py, schemas.py
│       ├── services/     # imap_service.py, research_service.py, ai_service.py, telegram_service.py
│       └── main.py       # FastAPI app & static mount
├── frontend/
│   ├── index.html        # Modern dark dashboard
│   ├── app.js            # State, async scan trigger, modals
│   └── style.css         # Flutter-inspired styling
├── run.py                # Server entrypoint
├── requirements.txt
└── README.md
```
