# BriefReady

Turns a rough client request into an editable project brief: **Confirmed / Unclear / Missing**, evidence quotes, conflicts, client questions and a deliverables checklist.

HackTheFuture BuildX, Level 2. Team Abhi: Md Yusuf Ali, N Abhishek, Manjunatha.

## Quick start

Needs Python 3.10 or newer, and internet for the first run.

| System | Do this |
|---|---|
| Windows | Double-click `run.bat` |
| macOS / Linux | `sh run.sh` |

Open <http://localhost:5000>. Without an API key it runs in **offline demo mode** (keyword rules, not AI). For real AI, see [docs/SETUP.md](docs/SETUP.md).

## Folder map

```
BriefReady/
├── app.py                 web server and API routes
├── backend/
│   ├── config.py          settings
│   ├── prompts.py         AI instructions and JSON schema
│   ├── ai_service.py      Gemini API calls
│   ├── validator.py       checks AI output and evidence
│   ├── demo_analyzer.py   offline keyword rules
│   └── database.py        SQLite saving
├── frontend/              HTML, CSS, JavaScript, app icons
├── tests/test_app.py      automated tests
├── docs/                  setup, how it works, methods, demo guide
├── check_ai.py            tests your API key
├── run.bat / run.sh       one-step start
├── render.yaml            cloud deployment
└── requirements.txt       Python packages
```
