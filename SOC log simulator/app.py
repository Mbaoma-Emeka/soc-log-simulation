from flask import Flask, render_template, jsonify
import random
import time
from datetime import datetime, timedelta
import threading
from collections import defaultdict

app = Flask(__name__)

# ---------------- CONFIG ---------------- #

users = ["admin", "user1", "guest", "manager"]
normal_ips = ["192.168.1.1", "192.168.1.5", "192.168.1.10"]
attacker_ip = "45.33.12.90"

events = ["LOGIN_SUCCESS", "LOGIN_FAILED", "FILE_ACCESS", "PASSWORD_CHANGE"]

locations = {
    "192.168.1.1": "Lagos",
    "192.168.1.5": "Abuja",
    "192.168.1.10": "PortHarcourt",
    "45.33.12.90": "Foreign"
}

logs = []

# 🔥 Detection tracking
failed_logins = defaultdict(list)
spray_attempts = defaultdict(list)
port_scan_attempts = defaultdict(list)  # ✅ FIXED
last_login = {}

# ---------------- LOG GENERATORS ---------------- #

def generate_normal_log():
    timestamp = datetime.now()
    time_str = timestamp.strftime("%H:%M:%S")

    event = random.choice(events)
    user = random.choice(users)
    ip = random.choice(normal_ips)
    location = locations[ip]

    current_hour = timestamp.hour

    if event == "LOGIN_SUCCESS":
        if user in last_login and last_login[user] != location:
            event = "IMPOSSIBLE TRAVEL DETECTED"
            alert = "CRITICAL"
        elif 2 <= current_hour <= 5:
            event = "SUSPICIOUS LOGIN TIME"
            alert = "MEDIUM"
        else:
            alert = "LOW"

        last_login[user] = location
    else:
        alert = "LOW"

    return {
        "time": time_str,
        "event": event,
        "user": user,
        "ip": ip,
        "location": location,
        "alert": alert
    }


def generate_attack_log():
    timestamp = datetime.now()
    time_str = timestamp.strftime("%H:%M:%S")

    user = random.choice(users)

    # ---------------- PASSWORD SPRAY ---------------- #
    spray_attempts[attacker_ip].append((user, timestamp))

    spray_attempts[attacker_ip] = [
        (u, t) for u, t in spray_attempts[attacker_ip]
        if timestamp - t < timedelta(seconds=10)
    ]

    unique_users = set(u for u, _ in spray_attempts[attacker_ip])

    if len(unique_users) >= 3:
        return {
            "time": time_str,
            "event": "PASSWORD SPRAY DETECTED",
            "user": user,
            "ip": attacker_ip,
            "location": locations[attacker_ip],
            "alert": "CRITICAL"
        }

    # ---------------- BRUTE FORCE ---------------- #
    failed_logins[user].append(timestamp)

    failed_logins[user] = [
        t for t in failed_logins[user]
        if timestamp - t < timedelta(seconds=10)
    ]

    if len(failed_logins[user]) >= 3:
        return {
            "time": time_str,
            "event": "BRUTE FORCE DETECTED",
            "user": user,
            "ip": attacker_ip,
            "location": locations[attacker_ip],
            "alert": "CRITICAL"
        }

    # fallback
    return {
        "time": time_str,
        "event": "LOGIN_FAILED",
        "user": user,
        "ip": attacker_ip,
        "location": locations[attacker_ip],
        "alert": "HIGH"
    }


def generate_successful_attack():
    timestamp = datetime.now()
    time_str = timestamp.strftime("%H:%M:%S")

    user = "admin"
    location = locations[attacker_ip]

    # account compromise
    if len(failed_logins[user]) >= 3:
        return {
            "time": time_str,
            "event": "ACCOUNT COMPROMISED",
            "user": user,
            "ip": attacker_ip,
            "location": location,
            "alert": "CRITICAL"
        }

    # impossible travel
    if user in last_login and last_login[user] != location:
        event = "IMPOSSIBLE TRAVEL DETECTED"
        alert = "CRITICAL"
    else:
        event = "LOGIN_SUCCESS"
        alert = "LOW"

    last_login[user] = location

    return {
        "time": time_str,
        "event": event,
        "user": user,
        "ip": attacker_ip,
        "location": location,
        "alert": alert
    }


def generate_port_scan():
    timestamp = datetime.now()
    time_str = timestamp.strftime("%H:%M:%S")

    port = random.randint(20, 1024)

    port_scan_attempts[attacker_ip].append((port, timestamp))

    port_scan_attempts[attacker_ip] = [
        (p, t) for p, t in port_scan_attempts[attacker_ip]
        if timestamp - t < timedelta(seconds=5)
    ]

    unique_ports = set(p for p, _ in port_scan_attempts[attacker_ip])

    if len(unique_ports) >= 5:
        return {
            "time": time_str,
            "event": "PORT SCAN DETECTED",
            "user": "N/A",
            "ip": attacker_ip,
            "location": locations[attacker_ip],
            "alert": "CRITICAL"
        }

    return {
        "time": time_str,
        "event": f"PORT PROBE ({port})",
        "user": "N/A",
        "ip": attacker_ip,
        "location": locations[attacker_ip],
        "alert": "MEDIUM"
    }


# ---------------- BACKGROUND LOG ENGINE ---------------- #

def log_generator():
    while True:
        time.sleep(2)

        rand = random.random()

        # 🔥 Attack burst
        if rand < 0.25:
            burst = random.randint(3, 5)
            for _ in range(burst):
                logs.append(generate_attack_log())

            if random.random() < 0.5:
                logs.append(generate_successful_attack())

        # 🔥 Port scan
        elif rand < 0.4:
            logs.append(generate_port_scan())

        # ✅ Normal activity
        else:
            logs.append(generate_normal_log())

        if len(logs) > 50:
            logs.pop(0)


# ---------------- ROUTES ---------------- #

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/logs")
def get_logs():
    return jsonify(logs)


# ---------------- START THREAD ---------------- #

threading.Thread(target=log_generator, daemon=True).start()

if __name__ == "__main__":
    app.run(debug=True)