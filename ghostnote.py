#!/usr/bin/env python3
"""ghostnote - a private, encrypted notebook for your terminal.

Your notes live only on your device, encrypted with your password
(PBKDF2 + encrypt-then-MAC, Python stdlib only - no installs needed).
Nothing is uploaded anywhere. Forget the password and the notes are
gone forever - that is the point.

Usage:
  ghostnote            list notes
  ghostnote add        write a new note
  ghostnote read 3     read note number 3
  ghostnote edit 3     edit note number 3
  ghostnote search x   find notes containing x
  ghostnote del 3      delete note number 3 (asks first)
"""

import getpass
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import hashlib
import hmac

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
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 480_000)


class Vault:
    """Encrypt-then-MAC with a SHA-256 keystream. Stdlib only, so it
    installs anywhere - including Termux, where cryptography needs Rust."""

    def __init__(self, key: bytes):
        self.key = key

    def _keystream(self, nonce: bytes, length: int) -> bytes:
        out, counter = b"", 0
        while len(out) < length:
            out += hmac.new(self.key, nonce + counter.to_bytes(4, "big"),
                            hashlib.sha256).digest()
            counter += 1
        return out[:length]

    def encrypt(self, data: bytes) -> bytes:
        nonce = os.urandom(16)
        cipher = bytes(a ^ b for a, b in zip(data, self._keystream(nonce, len(data))))
        tag = hmac.new(self.key, nonce + cipher, hashlib.sha256).digest()
        return nonce + tag + cipher

    def decrypt(self, blob: bytes) -> bytes:
        nonce, tag, cipher = blob[:16], blob[16:48], blob[48:]
        expected = hmac.new(self.key, nonce + cipher, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected):
            raise ValueError("bad password")
        return bytes(a ^ b for a, b in zip(cipher, self._keystream(nonce, len(cipher))))


def load_notes(vault: Vault) -> list:
    if not VAULT.exists():
        return []
    try:
        return json.loads(vault.decrypt(VAULT.read_bytes()))
    except ValueError:
        print("Wrong password. The ghost stays silent.")
        sys.exit(1)


def save_notes(vault: Vault, notes: list) -> None:
    VAULT.write_bytes(vault.encrypt(json.dumps(notes).encode()))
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


def note_index() -> int:
    try:
        return int(sys.argv[2]) - 1
    except ValueError:
        print("  Give me a note number, like: ghostnote read 3")
        sys.exit(1)


def main() -> None:
    print(f"{PURPLE}{BOLD}  幽霊ノート ghostnote{RESET} {DIM}// private. encrypted. yours. 雪の街{RESET}")
    password = getpass.getpass("  password: ")
    if not VAULT.exists():
        again = getpass.getpass("  again (new vault): ")
        if password != again:
            print("  Passwords do not match.")
            return
    vault = Vault(derive_key(password))
    notes = load_notes(vault)

    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"

    if cmd == "add":
        text = edit_text()
        if not text:
            print("  Empty note, nothing saved.")
            return
        notes.append({"text": text,
                      "at": datetime.now().strftime("%Y-%m-%d %H:%M")})
        save_notes(vault, notes)
        print(f"  {CYAN}saved as note {len(notes)}.{RESET}")

    elif cmd == "read" and len(sys.argv) > 2:
        i = note_index()
        if 0 <= i < len(notes):
            print(f"\n{DIM}  {notes[i]['at']}{RESET}\n  {notes[i]['text']}\n")
        else:
            print("  No such note.")

    elif cmd == "edit" and len(sys.argv) > 2:
        i = note_index()
        if 0 <= i < len(notes):
            text = edit_text(notes[i]["text"])
            if not text:
                print("  Empty note, kept the old one.")
                return
            notes[i]["text"] = text
            notes[i]["at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            save_notes(vault, notes)
            print(f"  {CYAN}note {i + 1} updated.{RESET}")
        else:
            print("  No such note.")

    elif cmd == "search" and len(sys.argv) > 2:
        query = " ".join(sys.argv[2:]).lower()
        hits = [(i, n) for i, n in enumerate(notes, 1)
                if query in n["text"].lower()]
        if not hits:
            print(f"  {DIM}nothing matches. the ghost found no trace.{RESET}")
        for i, note in hits:
            first = note["text"].splitlines()[0][:50]
            print(f"  {CYAN}{i}.{RESET} {first} {DIM}{note['at']}{RESET}")

    elif cmd == "del" and len(sys.argv) > 2:
        i = note_index()
        if 0 <= i < len(notes):
            first = notes[i]["text"].splitlines()[0][:50]
            answer = input(f'  Delete note {i + 1} ("{first}")? '
                           "This cannot be undone. [y/N] ")
            if answer.strip().lower() != "y":
                print("  Kept. The ghost holds on to it.")
                return
            notes.pop(i)
            save_notes(vault, notes)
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
