# Galaxy Share

A multi-device room-based text and file sharing prototype.

## Files
- `app.py` — Flask + Socket.IO signaling server
- `templates/index.html` — single-file frontend
- `requirements.txt` — Python dependencies
- `Procfile` — Render/Gunicorn start command

## Run locally
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 on the first device. For a second device on the same Wi-Fi, use your computer's LAN IP and port 5000.

## Deploy on Render
1. Push this folder to a GitHub repository.
2. Create a Render **Web Service** from that repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn --worker-class gthread --threads 100 --bind 0.0.0.0:$PORT app:app`
5. Deploy and open the generated HTTPS URL.

## How it works
Socket.IO is used only for room creation, device discovery, and WebRTC signaling.
Text and file data are sent over WebRTC data channels between browsers. Public STUN servers are configured for initial connectivity.

## Important limitations
- This first version uses an in-memory room registry. Rooms disappear if the server restarts, and it is not suitable for multiple server instances without shared state.
- WebRTC mesh connections use more bandwidth and browser resources as devices are added. The room limit is 8.
- Direct WebRTC connections may fail on restrictive networks. A TURN relay is recommended for dependable cross-network connectivity; configure a TURN service before relying on it.
- File transfers are chunked, but this prototype has no resumable transfers, end-to-end file verification, or persistent transfer history.
- Anyone with the room code can join while the room exists. Treat the code like a temporary password.
