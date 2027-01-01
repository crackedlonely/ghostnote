# ghostnote

A private, encrypted notebook for your terminal.

Your notes live **only on your device**, encrypted with your password (Fernet/AES, key derived with PBKDF2). Nothing is uploaded anywhere, there is no account and no server. Forget the password and the notes are gone forever — that is the point.

## Install

```bash
git clone https://github.com/crackedlonely/ghostnote.git
cd ghostnote
pip install -r requirements.txt
echo "alias ghostnote='python ~/ghostnote/ghostnote.py'" >> ~/.bashrc
source ~/.bashrc
```

## Use

```bash
ghostnote          # list your notes
ghostnote add      # write a new note (opens your editor)
ghostnote read 3   # read note 3
ghostnote del 3    # delete note 3
```

The first run creates your vault and asks you to set a password. The encrypted vault is `~/.ghostnote.vault`.

## License

MIT — see [LICENSE](LICENSE).
