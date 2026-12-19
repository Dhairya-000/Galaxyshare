'''import os
import re
import secrets
import string
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", secrets.token_hex(32))
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading",
                    ping_interval=25, ping_timeout=60)

# In-memory room registry. Rooms disappear when the server restarts or the last
# participant leaves. This is signaling only; file/text payloads use WebRTC.
rooms = {}  # code -> {sid: {"name": str, "joined": float}}
MAX_DEVICES_PER_ROOM = 8
CODE_LENGTH = 6


def clean_name(value):
    value = re.sub(r"[\x00-\x1f\x7f]", "", str(value or "Device"))
    return value.strip()[:24] or "Device"


def new_code():
    alphabet = string.digits
    for _ in range(100):
        code = "".join(secrets.choice(alphabet) for _ in range(CODE_LENGTH))
        if code not in rooms:
            return code
    raise RuntimeError("Could not allocate a room code")


def room_snapshot(code):
    return [
        {"id": sid, "name": info["name"]}
        for sid, info in rooms.get(code, {}).items()
    ]


@app.get("/")
def index():
    return render_template("index.html")


@socketio.on("create_room")
def handle_create(data):
    name = clean_name((data or {}).get("name"))
    code = new_code()
    rooms[code] = {request.sid: {"name": name}}
    join_room(code)
    emit("room_created", {"code": code, "self_id": request.sid,
                          "peers": []})


@socketio.on("join_room")
def handle_join(data):
    data = data or {}
    code = re.sub(r"\D", "", str(data.get("code", "")))[:CODE_LENGTH]
    name = clean_name(data.get("name"))

    if len(code) != CODE_LENGTH or code not in rooms:
        emit("join_error", {"message": "Room not found. Check the 6-digit code."})
        return

    if request.sid in rooms[code]:
        emit("join_error", {"message": "You are already in this room."})
        return

    if len(rooms[code]) >= MAX_DEVICES_PER_ROOM:
        emit("join_error", {"message": f"This room is full (maximum {MAX_DEVICES_PER_ROOM} devices)."})
        return

    existing = room_snapshot(code)
    rooms[code][request.sid] = {"name": name}
    join_room(code)

    emit("room_joined", {"code": code, "self_id": request.sid,
                         "peers": existing})
    emit("peer_joined", {"id": request.sid, "name": name},
         to=code, include_self=False)


@socketio.on("signal")
def handle_signal(data):
    data = data or {}
    code = str(data.get("code", ""))
    target = str(data.get("target", ""))
    if code not in rooms or request.sid not in rooms[code]:
        return
    if target not in rooms[code]:
        return
    emit("signal", {"from": request.sid, "payload": data.get("payload")},
         to=target)


@socketio.on("leave_room")
def handle_leave(data):
    code = str((data or {}).get("code", ""))
    remove_participant(request.sid, code)


def remove_participant(sid, code):
    if not code or code not in rooms or sid not in rooms[code]:
        return
    info = rooms[code].pop(sid)
    leave_room(code, sid=sid)
    emit("peer_left", {"id": sid, "name": info["name"]}, to=code)
    if not rooms[code]:
        rooms.pop(code, None)


@socketio.on("disconnect")
def handle_disconnect(reason=None):
    for code in list(rooms.keys()):
        remove_participant(request.sid, code)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    socketio.run(app, host="0.0.0.0", port=port, allow_unsafe_werkzeug=True)
