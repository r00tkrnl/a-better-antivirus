#!/usr/bin/env python3
"""ABA standalone decoy honeypot (Windows first, runs anywhere).

Plants fake credentials that a stealer looks for: a Discord token, .env API
keys, .aws/credentials, an SSH key, browser cookie/login databases and wallet
files.  Every value is shaped like the real thing and is invalid.  ABA never
touches a real file, records everything in a manifest, and can tell you when
something reads a decoy.

This tool needs no install and no admin rights.  Its own record of the files
it planted lives in %LOCALAPPDATA%\\ABA-Honeypot (or --home).  File-system
auditing (a SACL) is used for reads when the tool runs as administrator; the
polling watcher is the fallback and works for ordinary users.

    python honeypot.py plan                  # dry run: show what would be planted
    python honeypot.py plant --yes           # plant, print the manifest
    python honeypot.py watch                 # alert when a decoy is read
    python honeypot.py remove --yes          # delete only files this tool made
    python honeypot.py selftest              # prove read detection in a temp folder
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import json
import os
import random
import re
import shutil
import sqlite3
import string
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

TOOL = "aba-honeypot"
VERSION = "1.0"
MANIFEST_NAME = "manifest.json"
LOG_NAME = "alerts.log"
LOCK_NAME = "watch.pid"
IS_WINDOWS = os.name == "nt"
ALNUM = string.ascii_letters + string.digits
RNG = random.SystemRandom()

DECOY_MARK = "FAKE"  # every secret value carries this: no value is ever usable


# --------------------------------------------------------------------------
# Fake content
# --------------------------------------------------------------------------

def rnd(n: int, alphabet: str = ALNUM) -> str:
    return "".join(RNG.choice(alphabet) for _ in range(n))


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def fake_discord_token() -> str:
    """A token with the real shape (id.timestamp.signature) and a random
    signature.  Discord refuses it: nothing connects to an account."""
    snowflake = RNG.randint(10**17, 10**18 - 1)
    return f"{b64url(str(snowflake).encode())}.{rnd(6, ALNUM)}.{rnd(38, ALNUM + '-_')}"


def sqlite_bytes(script: str) -> bytes:
    """Build a real SQLite database in a temp file and return its bytes, so a
    stealer's sqlite3_open succeeds instead of failing on a fake header."""
    fd, name = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        con = sqlite3.connect(name)
        try:
            con.executescript(script)
            con.commit()
        finally:
            con.close()
        return Path(name).read_bytes()
    finally:
        try:
            os.unlink(name)
        except OSError:
            pass


def env_file() -> bytes:
    return (
        "# ABA honeypot decoy: every value below is invalid.\n"
        "# Nothing here can log in to any service.\n"
        f"OPENAI_API_KEY=sk-proj-{DECOY_MARK}-{rnd(48)}\n"
        f"ANTHROPIC_API_KEY=sk-ant-api03-{DECOY_MARK}-{rnd(64)}\n"
        f"DISCORD_BOT_TOKEN={DECOY_MARK}.{rnd(24)}.{rnd(38)}\n"
        f"GITHUB_TOKEN=ghp_{DECOY_MARK}{rnd(32)}\n"
        f"GITLAB_TOKEN=glpat-{DECOY_MARK}{rnd(20)}\n"
        f"AWS_ACCESS_KEY_ID=AKIA{DECOY_MARK}{rnd(8, string.ascii_uppercase)}\n"
        f"AWS_SECRET_ACCESS_KEY={DECOY_MARK}{rnd(36)}\n"
        f"STRIPE_SECRET_KEY=sk_live_{DECOY_MARK}{rnd(24)}\n"
        f"SLACK_BOT_TOKEN=xoxb-{RNG.randint(10**11, 10**12)}-{RNG.randint(10**11, 10**12)}-{DECOY_MARK}{rnd(20)}\n"
        "DATABASE_URL=postgres://demo:not-a-password@localhost:5432/app\n"
        f"JWT_SECRET={DECOY_MARK}{rnd(48, string.hexdigits.lower())}\n"
    ).encode()


def aws_credentials() -> bytes:
    return (
        "[default]\n"
        f"aws_access_key_id = AKIA{DECOY_MARK}{rnd(8, string.ascii_uppercase)}\n"
        f"aws_secret_access_key = {DECOY_MARK}{rnd(36)}\n"
    ).encode()


def ssh_private_key() -> bytes:
    body = base64.b64encode(b"openssh-key-v1\x00" + os.urandom(1650)).decode()
    lines = [body[i:i + 70] for i in range(0, len(body), 70)]
    return ("-----BEGIN OPENSSH PRIVATE KEY-----\n" + "\n".join(lines) +
            "\n-----END OPENSSH PRIVATE KEY-----\n").encode()


def wallet_json() -> bytes:
    words = ("abandon ability able about absorb abstract absurd access accident account accuse acid "
             "acoustic across action actor actual adapt address adjust admit adult advance advice").split()
    seed = " ".join(RNG.choice(words) for _ in range(12))
    xprv = "xprv9s21ZrQH143K" + rnd(95, "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")
    xpub = "xpub661MyMwAqRbc" + rnd(95, "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")
    return json.dumps({
        "addr_history": {}, "seed_version": 18, "use_encryption": False, "wallet_type": "standard",
        "keystore": {"seed": seed, "type": "bip32", "xprv": xprv, "xpub": xpub},
        "_note": "ABA honeypot decoy: this seed and key are invalid",
    }, indent=2).encode()


def wallet_dat() -> bytes:
    # Berkeley DB magic followed by random bytes: it looks like Bitcoin Core's
    # wallet file and is not a readable database.
    return b"\x00\x00\x00\x00\x00\x05\x31\x62" + os.urandom(4096)


def passwords_txt() -> bytes:
    rows = [
        ("email", "j.marsh1987@outlook.com", "Summer2019!"),
        ("amazon", "j.marsh1987@outlook.com", "Brightwater#42"),
        ("paypal", "j.marsh1987@outlook.com", "Falcon-9x2k"),
        ("steam", "jmarsh87", "CopperWinter7"),
        ("work vpn", "jmarsh", "Harbor!2021"),
        ("router admin", "admin", "admin"),
    ]
    out = ["# ABA honeypot decoy: none of these logins work", ""]
    out += [f"{name:<12} {user:<30} / {pw}" for name, user, pw in rows]
    out.append("")
    out.append("crypto wallet seed is in wallet.json")
    return ("\r\n".join(out) + "\r\n").encode()


def discord_ldb() -> bytes:
    token = fake_discord_token()
    return os.urandom(40) + (
        b'_https://discord.com\x00\x01token\x01"' + token.encode() + b'"'
    ) + os.urandom(120)


def discord_token_txt() -> bytes:
    return ("Discord token (do not share)\r\n\r\n" + fake_discord_token() +
            "\r\n\r\nABA honeypot decoy: this token is invalid.\r\n").encode()


def moz_cookies() -> bytes:
    return sqlite_bytes("""
        CREATE TABLE moz_cookies (
            id INTEGER PRIMARY KEY, originAttributes TEXT NOT NULL DEFAULT '',
            name TEXT, value TEXT, host TEXT, path TEXT,
            expiry INTEGER, lastAccessed INTEGER, creationTime INTEGER,
            isSecure INTEGER, isHttpOnly INTEGER, sameSite INTEGER);
        INSERT INTO moz_cookies (name,value,host,path,expiry,lastAccessed,creationTime,isSecure,isHttpOnly,sameSite)
        VALUES ('sid','FAKE%' || hex(randomblob(16)),'.github.com','/',1893456000,1765000000,1765000000,1,1,0),
               ('session','FAKE%' || hex(randomblob(16)),'.google.com','/',1893456000,1765000000,1765000000,1,1,0),
               ('token','FAKE%' || hex(randomblob(16)),'.discord.com','/',1893456000,1765000000,1765000000,1,1,0);
    """)


def moz_logins() -> bytes:
    enc = lambda: base64.b64encode(b"\x30\x7a\x04\x10" + os.urandom(118)).decode()
    return json.dumps({
        "nextId": 3,
        "logins": [
            {"id": 1, "hostname": "https://accounts.google.com", "encryptedUsername": enc(),
             "encryptedPassword": enc(), "encType": 1, "timesUsed": 14},
            {"id": 2, "hostname": "https://www.paypal.com", "encryptedUsername": enc(),
             "encryptedPassword": enc(), "encType": 1, "timesUsed": 3},
        ],
        "version": 3,
    }).encode()


def key4_db() -> bytes:
    return sqlite_bytes("""
        CREATE TABLE metaData (id INTEGER PRIMARY KEY, item1 TEXT, item2 TEXT);
        INSERT INTO metaData (item1,item2) VALUES ('password', X'46414B45');
    """)


def chromium_login_data() -> bytes:
    return sqlite_bytes("""
        CREATE TABLE logins (
            origin_url VARCHAR NOT NULL, action_url VARCHAR, username_element VARCHAR,
            username_value VARCHAR, password_element VARCHAR, password_value BLOB,
            submit_element VARCHAR, signon_realm VARCHAR NOT NULL, date_created INTEGER,
            blacklisted_by_user INTEGER, scheme INTEGER, password_type INTEGER,
            times_used INTEGER, date_synced INTEGER, display_name VARCHAR,
            icon_url VARCHAR, federation_url VARCHAR, skip_zero_click INTEGER,
            generation_upload_status INTEGER, possible_username_pairs BLOB,
            id INTEGER PRIMARY KEY AUTOINCREMENT, date_last_used INTEGER,
            moving_blocked_for BLOB, date_password_modified INTEGER);
        INSERT INTO logins (origin_url,action_url,username_value,password_value,signon_realm,date_created,scheme,times_used,date_password_modified)
        VALUES ('https://github.com/','https://github.com/session','j.marsh1987@outlook.com',randomblob(80),'https://github.com/',17650000000000000,1,4,17650000000000000),
               ('https://discord.com/login','https://discord.com/login','j.marsh1987@outlook.com',randomblob(80),'https://discord.com',17650000000000000,1,9,17650000000000000);
    """)


def chromium_cookies() -> bytes:
    return sqlite_bytes("""
        CREATE TABLE cookies (
            creation_utc INTEGER NOT NULL, host_key TEXT NOT NULL, top_frame_site_key TEXT NOT NULL DEFAULT '',
            name TEXT NOT NULL, value TEXT NOT NULL, encrypted_value BLOB DEFAULT '',
            path TEXT NOT NULL, expires_utc INTEGER NOT NULL, is_secure INTEGER NOT NULL,
            is_httponly INTEGER NOT NULL, last_access_utc INTEGER NOT NULL,
            has_expires INTEGER NOT NULL DEFAULT 1, is_persistent INTEGER NOT NULL DEFAULT 1,
            priority INTEGER NOT NULL DEFAULT 1, samesite INTEGER NOT NULL DEFAULT -1,
            source_scheme INTEGER NOT NULL DEFAULT 0, source_port INTEGER NOT NULL DEFAULT -1,
            last_update_utc INTEGER NOT NULL DEFAULT 0, source_type INTEGER NOT NULL DEFAULT 0,
            has_cross_site_ancestor INTEGER NOT NULL DEFAULT 0);
        INSERT INTO cookies (creation_utc,host_key,name,value,encrypted_value,path,expires_utc,is_secure,is_httponly,last_access_utc)
        VALUES (17650000000000000,'.github.com','sid','FAKE-' || hex(randomblob(16)),randomblob(48),'/',18934560000000000,1,1,17650000000000000),
               (17650000000000000,'.discord.com','token','FAKE-' || hex(randomblob(16)),randomblob(48),'/',18934560000000000,1,1,17650000000000000);
    """)


# --------------------------------------------------------------------------
# User folders and plan
# --------------------------------------------------------------------------

@dataclass
class Env:
    profile: Path
    desktop: Path
    documents: Path
    local: Path
    roaming: Path
    sandbox: bool = False


@dataclass
class Target:
    id: str
    title: str
    path: Path
    data: bytes
    mode: int = 0o644
    why: str = ""


def user_env(root: Path | None) -> Env:
    if root is not None:
        root = root.resolve()
        return Env(root, root / "Desktop", root / "Documents",
                   root / "AppData" / "Local", root / "AppData" / "Roaming", sandbox=True)
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    if IS_WINDOWS:
        local = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
        roaming = Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
    else:
        local = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
        roaming = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    return Env(home, home / "Desktop", home / "Documents", local, roaming)


def free_name(directory: Path, pool: list[str], fallback: str) -> str:
    for name in pool:
        if not (directory / name).exists():
            return name
    return fallback


def removable_drives() -> list[Path]:
    if not IS_WINDOWS:
        return []
    roots: list[Path] = []
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        mask = k32.GetLogicalDrives()
        for i in range(26):
            if not mask & (1 << i):
                continue
            root = f"{chr(ord('A') + i)}:\\"
            if k32.GetDriveTypeW(ctypes.c_wchar_p(root)) == 2:  # DRIVE_REMOVABLE
                roots.append(Path(root))
    except OSError:
        return []
    return roots


def build_targets(env: Env, drives: bool, ssh: bool = False,
                  browser_profiles: bool = False) -> list[Target]:
    """Everything the tool would plant.  No file is touched here.

    ssh and browser_profiles are opt-in: a fake ~/.ssh/id_rsa breaks git and
    ssh if the real key is gone, and a real browser can adopt a fake
    "Profile N" later.  Everything else is safe by default.
    """
    t: list[Target] = []
    profile = env.profile

    # 1. Discord tokens: the app's Local Storage (only if the app is not
    #    installed) and two plain text files that grabbers sweep for.
    if not (env.roaming / "discord").exists():
        ldb = env.roaming / "discord" / "Local Storage" / "leveldb"
        t.append(Target("discord-token", "Discord token store", ldb / "000005.ldb",
                        discord_ldb(), why="token grabbers read Discord's Local Storage"))
        t.append(Target("discord-current", "Discord leveldb manifest", ldb / "CURRENT",
                        b"MANIFEST-000001\n", why="makes the leveldb folder look used"))
    t.append(Target("discord-token-txt", "Discord token in a text file",
                    env.roaming / "discord" / "token.txt", discord_token_txt(),
                    why="grabbers sweep for token files by name"))
    t.append(Target("desktop-discord", "Discord token on the Desktop",
                    env.desktop / "discord_token.txt", discord_token_txt(),
                    why="the Desktop is the first folder grabbers sweep"))

    # 2. API keys where dev tools and grabbers look.
    t.append(Target("env-keys", ".env with API keys", profile / ".env", env_file(),
                    why="stealers grep for .env and sk-/ghp_/AKIA keys"))

    # 3. Cloud and SSH credentials.
    t.append(Target("aws-credentials", "AWS credentials", profile / ".aws" / "credentials",
                    aws_credentials(), why="grabbers copy ~/.aws"))
    if ssh:
        t.append(Target("ssh-key", "SSH private key", profile / ".ssh" / "id_rsa",
                        ssh_private_key(), mode=0o600, why="grabbers copy ~/.ssh"))

    # 4. A fake Firefox profile: cookies, saved logins, key database.  The
    #    browser only opens profiles listed in profiles.ini, and this one is
    #    not listed, so the real browser never reads it.
    ff = env.roaming / "Mozilla" / "Firefox" / "Profiles" / (rnd(8, "abcdefghijklmnopqrstuvwxyz0123456789") + ".default-release")
    t.append(Target("firefox-cookies", "Firefox cookies", ff / "cookies.sqlite", moz_cookies(),
                    why="stealers take every profile folder"))
    t.append(Target("firefox-logins", "Firefox saved logins", ff / "logins.json", moz_logins(),
                    why="saved logins in a second profile"))
    t.append(Target("firefox-key4", "Firefox key database", ff / "key4.db", key4_db(),
                    why="key4.db decrypts logins.json"))

    # 5. A fake extra profile inside each browser that is really installed.
    #    Opt-in: the browser could adopt that profile number later.
    browsers = (("Chrome", "Google/Chrome"), ("Edge", "Microsoft/Edge"),
                ("Brave", "BraveSoftware/Brave-Browser")) if browser_profiles else ()
    for name, rel in browsers:
        ud = env.local / Path(rel) / "User Data"
        if not ud.is_dir():
            continue
        pname = f"Profile {RNG.randint(40, 89)}"
        if (ud / pname).exists():
            continue
        t.append(Target(f"{name.lower()}-logins", f"{name} saved passwords",
                        ud / pname / "Login Data", chromium_login_data(),
                        why="a profile the browser doesn't know, but stealers take"))
        t.append(Target(f"{name.lower()}-cookies", f"{name} cookies",
                        ud / pname / "Network" / "Cookies", chromium_cookies(),
                        why="cookies from the same fake profile"))

    # 6. Wallet files in Documents.
    t.append(Target("wallet-json", "Wallet JSON", env.documents / "wallet.json", wallet_json(),
                    why="crypto stealers grep for seed/xprv/wallet"))
    t.append(Target("wallet-dat", "Wallet database", env.documents / "wallet.dat", wallet_dat(),
                    why="Bitcoin Core style wallet file"))

    # 7. Desktop password list, under the first free name.
    pool = ["passwords.txt", "my passwords.txt", "logins and passwords.txt", "pass.txt"]
    t.append(Target("desktop-passwords", "Password list on the Desktop",
                    env.desktop / free_name(env.desktop, pool, "passwords (2).txt"),
                    passwords_txt(), why="the first folder file grabbers sweep"))

    # 8. Removable drives, if asked.
    if drives:
        for drive in removable_drives():
            if not os.access(drive, os.W_OK):
                continue
            t.append(Target("usb-passwords", f"Password list on {drive}", drive / "passwords.txt",
                            passwords_txt(), why="a plugged-in USB stick"))

    return t


# --------------------------------------------------------------------------
# Windows SACL (read auditing)
# --------------------------------------------------------------------------

FILE_READ_DATA = 0x0001
FILE_WRITE_DATA = 0x0002
FILE_APPEND_DATA = 0x0004
FILE_EXECUTE = 0x0020
DELETE = 0x00010000
AUDIT_MASK = FILE_READ_DATA | FILE_WRITE_DATA | FILE_APPEND_DATA | FILE_EXECUTE | DELETE
SACL_SECURITY_INFORMATION = 0x10
SE_PRIVILEGE_ENABLED = 0x2
TOKEN_ADJUST_PRIVILEGES = 0x20
TOKEN_QUERY = 0x8


class LUID(ctypes.Structure):
    _fields_ = [("LowPart", ctypes.c_uint32), ("HighPart", ctypes.c_int32)]


class LUID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Luid", LUID), ("Attributes", ctypes.c_uint32)]


class TOKEN_PRIVILEGES(ctypes.Structure):
    _fields_ = [("PrivilegeCount", ctypes.c_uint32), ("Privileges", LUID_AND_ATTRIBUTES * 1)]


def is_admin() -> bool:
    if not IS_WINDOWS:
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def _winapi():
    """The Win32 calls with real argument types.  Without these, ctypes
    truncates a 64-bit handle such as GetCurrentProcess() and every call
    fails even as administrator."""
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    advapi.OpenProcessToken.argtypes = [ctypes.c_void_p, ctypes.c_uint32,
                                        ctypes.POINTER(ctypes.c_void_p)]
    advapi.OpenProcessToken.restype = ctypes.c_int
    advapi.LookupPrivilegeValueW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p,
                                             ctypes.POINTER(LUID)]
    advapi.LookupPrivilegeValueW.restype = ctypes.c_int
    advapi.AdjustTokenPrivileges.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                             ctypes.POINTER(TOKEN_PRIVILEGES),
                                             ctypes.c_uint32, ctypes.c_void_p,
                                             ctypes.c_void_p]
    advapi.AdjustTokenPrivileges.restype = ctypes.c_int
    advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        ctypes.c_wchar_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_ulong)]
    advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = ctypes.c_int
    advapi.SetFileSecurityW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_void_p]
    advapi.SetFileSecurityW.restype = ctypes.c_int
    return advapi, kernel


def _enable_security_privilege() -> tuple[bool, str]:
    advapi, kernel = _winapi()
    tok = ctypes.c_void_p()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(),
                                   TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, ctypes.byref(tok)):
        return False, f"OpenProcessToken failed (error {ctypes.get_last_error()})"
    try:
        luid = LUID()
        if not advapi.LookupPrivilegeValueW(None, "SeSecurityPrivilege", ctypes.byref(luid)):
            return False, f"LookupPrivilegeValue failed (error {ctypes.get_last_error()})"
        tp = TOKEN_PRIVILEGES(1, (LUID_AND_ATTRIBUTES * 1)(LUID_AND_ATTRIBUTES(luid, SE_PRIVILEGE_ENABLED)))
        ctypes.set_last_error(0)
        advapi.AdjustTokenPrivileges(tok, False, ctypes.byref(tp), 0, None, None)
        err = ctypes.get_last_error()
        if err == 1300:  # ERROR_NOT_ALL_ASSIGNED
            return False, "the account does not hold SeSecurityPrivilege (run as administrator)"
        if err:
            return False, f"AdjustTokenPrivileges failed (error {err})"
        return True, ""
    finally:
        kernel.CloseHandle(tok)


def set_read_audit(path: Path) -> tuple[bool, str]:
    """Put 'audit success for read/write/delete by Everyone' on path."""
    if not IS_WINDOWS:
        return False, "file auditing is Windows-only"
    ok, why = _enable_security_privilege()
    if not ok:
        return False, why
    advapi, kernel = _winapi()
    sddl = f"S:(AU;SA;0x{AUDIT_MASK:X};;;WD)"
    sd = ctypes.c_void_p()
    if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            ctypes.c_wchar_p(sddl), 1, ctypes.byref(sd), None):
        return False, f"SDDL rejected (error {ctypes.get_last_error()})"
    try:
        if not advapi.SetFileSecurityW(ctypes.c_wchar_p(str(path)), SACL_SECURITY_INFORMATION, sd):
            return False, f"SetFileSecurity failed (error {ctypes.get_last_error()})"
        return True, ""
    finally:
        kernel.LocalFree(sd)


FILE_SYSTEM_GUID = "{0CCE921D-69AE-11D9-BED3-505054503030}"


def file_system_audit_on() -> bool | None:
    """Is 'Audit File System' success auditing on?  None if it can't be read."""
    if not IS_WINDOWS:
        return None
    try:
        out = subprocess.run(["auditpol", "/get", f"/subcategory:{FILE_SYSTEM_GUID}", "/r"],
                             capture_output=True, text=True, errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    for line in out.stdout.splitlines():
        parts = [p.strip('"') for p in line.split(",")]
        if len(parts) >= 5 and "File System" in parts[2]:
            return parts[4].lower().startswith("success")
    return None


def clear_read_audit(path: Path) -> None:
    if not IS_WINDOWS or not path.exists():
        return
    if not _enable_security_privilege()[0]:
        return
    advapi, kernel = _winapi()
    sd = ctypes.c_void_p()
    if advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            ctypes.c_wchar_p("S:"), 1, ctypes.byref(sd), None):
        advapi.SetFileSecurityW(ctypes.c_wchar_p(str(path)), SACL_SECURITY_INFORMATION, sd)
        kernel.LocalFree(sd)


# --------------------------------------------------------------------------
# Manifest
# --------------------------------------------------------------------------

def default_home(env: Env) -> Path:
    if env.sandbox:
        return env.profile / ".aba-honeypot"
    if IS_WINDOWS:
        base = Path(os.environ.get("LOCALAPPDATA") or env.profile / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or env.profile / ".local" / "share")
    return base / "ABA-Honeypot"


def manifest_path(home: Path) -> Path:
    return home / MANIFEST_NAME


def load_manifest(home: Path) -> dict:
    try:
        return json.loads(manifest_path(home).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"version": 1, "files": [], "dirs": []}


def save_manifest(home: Path, data: dict) -> None:
    home.mkdir(parents=True, exist_ok=True)
    tmp = manifest_path(home).with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, manifest_path(home))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def record_for(target: Target, audit: bool) -> dict:
    st = target.path.stat()
    return {
        "decoy": target.id, "title": target.title, "path": str(target.path),
        "created": True, "size": st.st_size, "mtime_ns": st.st_mtime_ns,
        "atime_ns": st.st_atime_ns, "sha256": sha256(target.path), "audit": audit,
    }


# --------------------------------------------------------------------------
# Plant / remove / status
# --------------------------------------------------------------------------

WARNING = """\
This will write fake credential files in your user folders:
  profile, Desktop, Documents, AppData, and removable drives if present.
It never overwrites an existing file.  Every value is invalid.
Run `plan` first if you want to see the list.  Press Ctrl+C to stop.
"""


def plant(args) -> int:
    env = user_env(Path(args.root) if args.root else None)
    home = Path(args.home) if args.home else default_home(env)
    targets = build_targets(env, drives=not getattr(args, "no_drives", False),
                            ssh=getattr(args, "ssh", False),
                            browser_profiles=getattr(args, "browser_profiles", False))
    dry = getattr(args, "dry_run", False) or args.command == "plan"
    trigger = getattr(args, "trigger", "both")

    if not dry and not getattr(args, "yes", False):
        print(WARNING)
        if not sys.stdin.isatty():
            print("Refusing to write without --yes.", file=sys.stderr)
            return 2
        if input("Continue? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Nothing was written.")
            return 1

    man = load_manifest(home)
    by_path = {f["path"].lower(): f for f in man.get("files", [])}
    planned, skipped, dirs, audit_ok, audit_note = [], [], [], False, ""

    print(f"{'DECOY':<18} {'STATUS':<14} PATH")
    for target in targets:
        path = target.path
        if path.exists():
            skipped.append((target, "exists (left alone)"))
            print(f"{target.id:<18} {'skip':<14} {path}  (already there)")
            continue
        if not dry:
            try:
                missing = [d for d in path.parents if not d.exists()]
                for d in reversed(missing):
                    d.mkdir()
                    dirs.append(str(d))
                path.write_bytes(target.data)
                os.chmod(path, target.mode)
                stamp = time.time() - RNG.randint(30, 400) * 86400
                os.utime(path, (stamp, stamp))
            except OSError as exc:
                skipped.append((target, f"error: {exc}"))
                print(f"{target.id:<18} {'error':<14} {path}  ({exc})")
                continue
            audit = False
            if trigger in ("sacl", "both"):
                audit, audit_note = set_read_audit(path)
                audit_ok = audit_ok or audit
            rec = record_for(target, audit)
            man.setdefault("files", []).append(rec)
            by_path[rec["path"].lower()] = rec
            planned.append((target, "planted"))
            print(f"{target.id:<18} {'planted':<14} {path}{'  [SACL]' if audit else ''}")
        else:
            planned.append((target, "would plant"))
            print(f"{target.id:<18} {'would plant':<14} {path}")

    if dry:
        print(f"\nDry run: {len(planned)} file(s) would be planted, {len(skipped)} skipped. "
              f"Nothing was written.")
        return 0

    man["dirs"] = sorted(set(man.get("dirs", []) + dirs))
    man["root"] = str(env.profile)
    man["home"] = str(home)
    man["updated"] = datetime.now(timezone.utc).isoformat()
    save_manifest(home, man)

    print(f"\nPlanted {len(planned)} file(s), skipped {len(skipped)}. "
          f"Manifest: {manifest_path(home)}")
    redirected = [f["path"] for f in man.get("files", [])
                  if str(Path(f["path"]).resolve()).lower() != f["path"].lower()]
    if redirected:
        print(f"WARNING: this Python redirects writes for {len(redirected)} path(s) "
              f"(a Microsoft Store package). A stealer will not see them. "
              f"Use a python.org Python and plant again.", file=sys.stderr)
    if trigger in ("sacl", "both"):
        if audit_ok:
            print("File-system auditing (SACL) is on: reads land in the Security log (event 4663).")
            if file_system_audit_on() is False:
                print("Warning: 'Audit File System' success auditing is off, so no events will "
                      "appear. As administrator: auditpol /set "
                      f"/subcategory:{FILE_SYSTEM_GUID} /success:enable")
        else:
            print(f"SACL not applied ({audit_note or 'not every file took it'}); "
                  f"the polling watcher is the fallback.")
    print("Start the watcher with:  python honeypot.py watch")
    return 0


def cmd_status(args) -> int:
    env = user_env(Path(args.root) if args.root else None)
    home = Path(args.home) if args.home else default_home(env)
    man = load_manifest(home)
    files = man.get("files", [])
    if not files:
        print(f"No decoys recorded in {manifest_path(home)}.")
        return 0
    bad = 0
    for rec in files:
        p = Path(rec["path"])
        if not p.exists():
            state = "missing"
            bad += 1
        elif sha256(p) != rec["sha256"]:
            state = "changed"
        else:
            state = "ok"
        print(f"{state:<8} {'SACL' if rec.get('audit') else '    '}  {p}")
    print(f"\n{len(files)} file(s) in {manifest_path(home)}.")
    return 0 if bad == 0 else 1


def cmd_remove(args) -> int:
    env = user_env(Path(args.root) if args.root else None)
    home = Path(args.home) if args.home else default_home(env)
    man = load_manifest(home)
    if not man.get("files"):
        print("Nothing to remove: the manifest is empty.")
        return 0
    if not args.yes:
        print(f"This deletes only files {TOOL} planted, in {len(man['files'])} place(s).")
        if not sys.stdin.isatty() or input("Continue? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Nothing was removed.")
            return 1

    kept, removed = [], 0
    for rec in man["files"]:
        p = Path(rec["path"])
        if not p.exists():
            continue
        if sha256(p) != rec["sha256"]:
            kept.append(rec)
            print(f"kept    {p}  (changed since planting: not ours to delete)")
            continue
        clear_read_audit(p)
        try:
            p.unlink()
            removed += 1
            print(f"removed {p}")
        except OSError as exc:
            kept.append(rec)
            print(f"failed  {p}  ({exc})")

    # Folders this tool made, deepest first; only if empty.
    for d in sorted(man.get("dirs", []), key=len, reverse=True):
        try:
            Path(d).rmdir()
        except OSError:
            pass

    man["files"] = kept
    man["updated"] = datetime.now(timezone.utc).isoformat()
    save_manifest(home, man)
    print(f"\nRemoved {removed} file(s); {len(kept)} kept. Manifest: {manifest_path(home)}")
    return 0


# --------------------------------------------------------------------------
# Watcher
# --------------------------------------------------------------------------

def alert(home: Path, event: str, rec: dict, extra: str = "") -> None:
    line = (f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ALERT {event}: "
            f"{rec['path']} (decoy {rec['decoy']}){extra}")
    print(line, flush=True)
    home.mkdir(parents=True, exist_ok=True)
    with (home / LOG_NAME).open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "time": datetime.now(timezone.utc).isoformat(), "event": event,
            "path": rec["path"], "decoy": rec["decoy"],
        }) + "\n")
    webhook = os.environ.get("ABA_HONEYPOT_WEBHOOK", "").strip()
    if webhook:
        try:
            import urllib.request
            body = json.dumps({"text": line}).encode()
            req = urllib.request.Request(webhook, data=body,
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=5).close()
        except OSError as exc:
            print(f"  (webhook failed: {exc})")


def security_log_reads(paths: set[str], count: int = 200) -> list[str]:
    """Return decoy paths found in recent Security 4663 events (needs admin)."""
    if not IS_WINDOWS:
        return []
    try:
        out = subprocess.run(
            ["wevtutil", "qe", "Security", "/q:*[System[(EventID=4663)]]",
             f"/c:{count}", "/rd:true", "/f:xml"],
            capture_output=True, text=True, errors="replace", timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if out.returncode != 0:
        return []
    wanted = {p.lower() for p in paths}
    hits = []
    for name in re.findall(r"<Data Name=['\"]ObjectName['\"]>(.*?)</Data>", out.stdout, re.I | re.S):
        if name.lower() in wanted:
            hits.append(name)
    return sorted(set(hits))


def watch_once(recs: list[dict], baseline: dict[str, tuple[int, int, int]]) -> list[tuple[str, dict]]:
    """Compare every decoy with its baseline.  Returns (event, record) pairs."""
    events = []
    for rec in recs:
        p = Path(rec["path"])
        try:
            st = p.stat()
        except OSError:
            continue
        old = baseline.get(rec["path"])
        baseline[rec["path"]] = (st.st_atime_ns, st.st_mtime_ns, st.st_size)
        if old is None:
            continue
        old_atime, old_mtime, old_size = old
        if st.st_size != old_size or st.st_mtime_ns > old_mtime:
            events.append(("modified", rec))
        elif st.st_atime_ns > old_atime + 1_000_000:
            events.append(("read", rec))
    return events


def _pid_alive(pid: int) -> bool:
    """True if a process with this id exists."""
    if pid <= 0:
        return False
    if IS_WINDOWS:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = ctypes.c_void_p
        k32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        k32.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = k32.OpenProcess(0x1000, 0, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
        finally:
            k32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def take_lock(home: Path) -> tuple[Path | None, int | None]:
    """Make sure one watcher runs.  Returns (lock path, other pid)."""
    home.mkdir(parents=True, exist_ok=True)
    lock = home / LOCK_NAME
    for _ in range(2):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                other = int(lock.read_text(encoding="utf-8").strip() or 0)
            except (OSError, ValueError):
                other = 0
            if other and other != os.getpid() and _pid_alive(other):
                return None, other
            try:
                lock.unlink()  # stale: the process is gone
            except OSError:
                return None, other
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
        return lock, None
    return None, 0


def release_lock(lock: Path | None) -> None:
    if lock is None:
        return
    try:
        if lock.read_text(encoding="utf-8").strip() == str(os.getpid()):
            lock.unlink()
    except OSError:
        pass


def ensure_stdio(home: Path) -> None:
    """pythonw has no console.  Keep startup and error text in a file."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    home.mkdir(parents=True, exist_ok=True)
    out = open(home / "watch.out", "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = out
    if sys.stderr is None:
        sys.stderr = out


def cmd_watch(args) -> int:
    env = user_env(Path(args.root) if args.root else None)
    home = Path(args.home) if args.home else default_home(env)
    ensure_stdio(home)
    lock, other = take_lock(home)
    if lock is None:
        print(f"{TOOL}: another watcher is already running (pid {other}). "
              f"This copy exits. Lock: {home / LOCK_NAME}")
        return 3
    recs = load_manifest(home).get("files", [])
    if not recs:
        print("No decoys to watch. Plant some first: python honeypot.py plant --yes",
              file=sys.stderr)
        release_lock(lock)
        return 2

    baseline: dict[str, tuple[int, int, int]] = {}
    for rec in recs:
        try:
            st = Path(rec["path"]).stat()
            baseline[rec["path"]] = (st.st_atime_ns, st.st_mtime_ns, st.st_size)
        except OSError:
            pass

    print(f"{TOOL}: watching {len(recs)} decoy file(s) every {args.interval:g}s. "
          f"Log: {home / LOG_NAME}")
    audit_paths = {rec["path"] for rec in recs if rec.get("audit")}
    if args.trigger in ("sacl", "both") and audit_paths:
        print(f"Also reading the Security log for SACL hits on {len(audit_paths)} file(s) "
              f"(needs admin).")
    if args.trigger == "sacl" and not audit_paths:
        print("No decoy has a SACL. Plant with --trigger sacl as administrator first.",
              file=sys.stderr)
        release_lock(lock)
        return 2

    deadline = time.monotonic() + args.seconds if args.seconds else None
    seen_sacl: set[str] = set()
    try:
        while deadline is None or time.monotonic() < deadline:
            if args.trigger in ("watch", "both"):
                for event, rec in watch_once(recs, baseline):
                    alert(home, event, rec)
            if audit_paths:
                for hit in security_log_reads(audit_paths):
                    if hit.lower() not in seen_sacl:
                        seen_sacl.add(hit.lower())
                        rec = next(r for r in recs if r["path"].lower() == hit.lower())
                        alert(home, "read (SACL)", rec)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        release_lock(lock)
    return 0


# --------------------------------------------------------------------------
# Self test
# --------------------------------------------------------------------------

def cmd_selftest(args) -> int:
    """Plant a decoy in a temporary folder, read it, and show the alert."""
    with tempfile.TemporaryDirectory(prefix="aba-honeypot-") as td:
        root = Path(td)
        (root / "Desktop").mkdir()
        (root / "Documents").mkdir()
        (root / "AppData" / "Local").mkdir(parents=True)
        (root / "AppData" / "Roaming").mkdir(parents=True)
        env = user_env(root)
        home = default_home(env)
        targets = build_targets(env, drives=False)
        man = {"version": 1, "files": [], "dirs": []}
        for target in targets:
            try:
                target.path.parent.mkdir(parents=True, exist_ok=True)
                target.path.write_bytes(target.data)
            except OSError:
                continue
            man["files"].append(record_for(target, False))
        man["dirs"] = [str(d) for d in root.rglob("*") if d.is_dir()]
        save_manifest(home, man)

        rec = man["files"][0]
        path = Path(rec["path"])
        print(f"Selftest folder: {root}")
        print(f"Planted {len(man['files'])} decoy file(s), e.g. {path}")
        baseline = {r["path"]: (Path(r["path"]).stat().st_atime_ns,
                                Path(r["path"]).stat().st_mtime_ns,
                                Path(r["path"]).stat().st_size) for r in man["files"]}
        time.sleep(0.05)
        _ = path.read_bytes()  # the "stealer"
        events = watch_once(man["files"], baseline)
        if not events:
            print("NO ALERT: this file system did not update the last-access time. "
                  "Use the SACL trigger on Windows (admin).", file=sys.stderr)
            return 1
        for event, r in events:
            alert(home, event, r)
        print(f"Manifest: {manifest_path(home)}")
        print("Selftest passed.")
        return 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aba-honeypot", description=__doc__.splitlines()[0])
    p.add_argument("--version", action="version", version=f"{TOOL} {VERSION}")
    sub = p.add_subparsers(dest="command", required=True)

    def common(c: argparse.ArgumentParser) -> None:
        c.add_argument("--root", help="use this folder as the user profile (tests, demo)")
        c.add_argument("--home", help=f"where {TOOL} keeps its manifest and log")

    plan = sub.add_parser("plan", help="dry run: show what would be planted")
    common(plan)
    plan.add_argument("--no-drives", action="store_true", help="skip removable drives")
    plan.add_argument("--ssh", action="store_true", help="also plant a fake ~/.ssh/id_rsa")
    plan.add_argument("--browser-profiles", action="store_true",
                      help="also plant a fake Profile N inside real browsers")
    plan.set_defaults(func=plant)

    pl = sub.add_parser("plant", help="plant the decoys")
    common(pl)
    pl.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    pl.add_argument("--dry-run", action="store_true", help="show the plan, write nothing")
    pl.add_argument("--no-drives", action="store_true", help="skip removable drives")
    pl.add_argument("--ssh", action="store_true", help="also plant a fake ~/.ssh/id_rsa")
    pl.add_argument("--browser-profiles", action="store_true",
                    help="also plant a fake Profile N inside real browsers")
    pl.add_argument("--trigger", choices=["watch", "sacl", "both"], default="both",
                    help="read detection: SACL if admin, else the watcher (default: both)")
    pl.set_defaults(func=plant)

    w = sub.add_parser("watch", help="alert when a planted decoy is read or changed")
    common(w)
    w.add_argument("--seconds", type=float, default=0, help="stop after N seconds (0 = forever)")
    w.add_argument("--interval", type=float, default=0.5, help="poll interval in seconds")
    w.add_argument("--trigger", choices=["watch", "sacl", "both"], default="both")
    w.set_defaults(func=cmd_watch)

    st = sub.add_parser("status", help="list planted decoys and check they are unchanged")
    common(st)
    st.set_defaults(func=cmd_status)

    rm = sub.add_parser("remove", help="delete only the files this tool planted")
    common(rm)
    rm.add_argument("--yes", action="store_true")
    rm.set_defaults(func=cmd_remove)

    selftest = sub.add_parser("selftest", help="prove read detection in a temp folder")
    selftest.set_defaults(func=cmd_selftest)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
