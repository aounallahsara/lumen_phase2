"""Local authentication: salted PBKDF2 hashes in data/users.json (never plaintext passwords)."""
import hashlib
import hmac
import json
import os

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "users.json")
ITER = 120_000
NAME_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-")


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITER).hex()


def _make(password, role, email=""):
    salt = os.urandom(16)
    return {"salt": salt.hex(), "hash": _hash(password, salt), "role": role, "email": email}


def _save(users):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)
    os.replace(tmp, PATH)


def _load():
    if not os.path.exists(PATH):
        users = {"admin": _make("admin123", "admin")}
        _save(users)
        return users
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def login(username, password):
    """Return the role ('admin' or 'user') on success, else None."""
    user = _load().get(username.strip())
    if not user:
        _hash(password, b"\x00" * 16)       # keep timing similar
        return None
    ok = hmac.compare_digest(_hash(password, bytes.fromhex(user["salt"])), user["hash"])
    return user["role"] if ok else None


def valid_username(name):
    return 3 <= len(name) <= 32 and all(c in NAME_CHARS for c in name)


def register(username, email, password, confirm):
    """Create a 'user' account. Returns (ok, message)."""
    username, email = username.strip(), email.strip()
    if not valid_username(username):
        return False, "Username: 3-32 characters, letters, digits, '_', '.' or '-'."
    if "@" not in email or "." not in email.split("@")[-1] or " " in email:
        return False, "Enter a valid email address."
    if len(password) < 8:
        return False, "The password needs at least 8 characters."
    if password != confirm:
        return False, "The two passwords do not match."
    users = _load()
    if username.lower() in (u.lower() for u in users):
        return False, "This username is already taken."
    users[username] = _make(password, "user", email)
    _save(users)
    return True, "Account created."
