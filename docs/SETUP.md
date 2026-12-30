# Setup and running

## 1. Run on a laptop
1. Install Python 3.10+ from python.org. On Windows tick **Add Python to PATH**.
2. Unzip the project. Do not run it from inside the zip.
3. Windows: double-click `run.bat`. macOS/Linux: open a terminal in the folder and type `sh run.sh`.
4. Open http://localhost:5000. Keep the terminal window open. `Ctrl+C` stops the app.

Ubuntu may first need `sudo apt install python3-venv`.

## 2. Turn on real AI
1. Create a key at https://aistudio.google.com/apikey
2. Open the `.env` file (created on first run) and set `GEMINI_API_KEY=your_key`
3. Stop the app and start it again.
4. Test the key: `.venv\Scripts\python check_ai.py` (Windows) or `.venv/bin/python check_ai.py`

Never put the key in JavaScript, screenshots or GitHub. `.env` is already in `.gitignore`.

## 3. Phone or tablet on the same Wi-Fi
The terminal prints an address such as `http://192.168.1.5:5000`. Open it on the phone.
- If Windows asks about the firewall, allow access on private networks.
- College Wi-Fi often blocks device-to-device traffic. Use a phone hotspot, or deploy (step 4).
- Anyone on the same network can open it and use your AI quota. Set `HOST=127.0.0.1` to prevent this.

## 4. Put it online (works on any device, anywhere)
1. Create a GitHub repository and upload the project (not `.env`, `.venv` or `data`).
2. On render.com choose **New > Blueprint** and select the repository. It reads `render.yaml`.
3. Enter `GEMINI_API_KEY` when asked.
4. Open the `https://...onrender.com` address.

On Render's free plan the app sleeps when idle, so open it a few minutes before your demo. Its disk is temporary, so saved briefs disappear after a restart. The public link can be used by anyone, which spends your AI quota.

## 5. Install like an app
This needs the HTTPS address from step 4 (or localhost).
- Android Chrome: menu > **Add to Home screen** / **Install app**
- iPhone / iPad Safari: Share > **Add to Home Screen**
- Laptop Chrome / Edge: install icon in the address bar

The installed app still needs the server and internet to analyse requests.

## 6. Run the tests
`.venv\Scripts\python -m pytest` (Windows) or `.venv/bin/python -m pytest`

## Problems
| Message | Fix |
|---|---|
| Python was not found | Reinstall Python with "Add to PATH" |
| AI service rejected the request | Check the key in `.env`, then restart |
| AI usage limit was reached | Wait, or use the offline draft |
| Could not reach the AI service | Check internet |
| Port already in use | Set `PORT=5001` in `.env` (on macOS, AirPlay uses 5000) |
