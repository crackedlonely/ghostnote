#!/usr/bin/env python3
"""ghostnote - a private, encrypted notebook for your terminal.

Your notes live only on your device, encrypted with your password
(Fernet/AES via PBKDF2). Nothing is uploaded anywhere. Forget the
password and the notes are gone forever - that is the point.

Usage:
  ghostnote            list notes
  ghostnote add        write a new note
  ghostnote read 3     read note number 3
  ghostnote del 3      delete note number 3
"""

import base64
import getpass
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

VAULT = Path.home() / ".ghostnote.vault"
SALT_FILE = Path.home() / ".ghostnote.salt"

PURPLE = "\033[38;5;141m"
CYAN = "\033[38;5;117m"
DIM = "\033[38;5;240m"
BOLD = "\033[1m"
RESET = "\033[0m"


def derive_key(password: str) -> bytes:
    if SALT_FILE.exists():
        salt = SALT_FILE.read_bytes()
    else:
        salt = os.urandom(16)
        SALT_FILE.write_bytes(salt)
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32,
                     salt=salt, iterations=480_000)
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


def load_notes(fernet: Fernet) -> list:
    if not VAULT.exists():
        return []
    try:
        return json.loads(fernet.decrypt(VAULT.read_bytes()))
    except InvalidToken:
        print("Wrong password. The ghost stays silent.")
        sys.exit(1)


def save_notes(fernet: Fernet, notes: list) -> None:
    VAULT.write_bytes(fernet.encrypt(json.dumps(notes).encode()))
    VAULT.chmod(0o600)


def edit_text(initial: str = "") -> str:
    editor = os.getenv("EDITOR", "nano")
    with tempfile.NamedTemporaryFile("w+", suffix=".txt", delete=False) as f:
        f.write(initial)
        path = f.name
    subprocess.call([editor, path])
    text = Path(path).read_text().strip()
    os.unlink(path)
    return text


def main() -> None:
    print(f"{PURPLE}{BOLD}  幽霊ノート ghostnote{RESET} {DIM}// private. encrypted. yours. 雪の街{RESET}")
    password = getpass.getpass("  password: ")
    if not VAULT.exists():
        again = getpass.getpass("  again (new vault): ")
        if password != again:
            print("  Passwords do not match.")
            return
    fernet = Fernet(derive_key(password))
    notes = load_notes(fernet)

    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"

    if cmd == "add":
        text = edit_text()
        if not text:
            print("  Empty note, nothing saved.")
            return
        notes.append({"text": text,
                      "at": datetime.now().strftime("%Y-%m-%d %H:%M")})
        save_notes(fernet, notes)
        print(f"  {CYAN}saved as note {len(notes)}.{RESET}")

    elif cmd == "read" and len(sys.argv) > 2:
        i = int(sys.argv[2]) - 1
        if 0 <= i < len(notes):
            print(f"\n{DIM}  {notes[i]['at']}{RESET}\n  {notes[i]['text']}\n")
        else:
            print("  No such note.")

    elif cmd == "del" and len(sys.argv) > 2:
        i = int(sys.argv[2]) - 1
        if 0 <= i < len(notes):
            notes.pop(i)
            save_notes(fernet, notes)
            print("  Deleted. It never existed.")
        else:
            print("  No such note.")

    else:
        if not notes:
            print(f"  {DIM}no notes yet. run: ghostnote add{RESET}")
        for i, note in enumerate(notes, 1):
            first = note["text"].splitlines()[0][:50]
            print(f"  {CYAN}{i}.{RESET} {first} {DIM}{note['at']}{RESET}")


if __name__ == "__main__":
    main()
