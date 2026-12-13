# Standalone decoy honeypot

A small Python tool for the question "can I put fake tokens where a stealer
looks first, without installing anything?".  It plants invalid but
realistically shaped credentials and tells you when something reads one.

It is separate from `aba`: no service, no admin rights, no persistence.  The
files it writes are recorded in a manifest, and `remove` deletes only the files
it made and that are still unchanged.

## What it plants

| Decoy | Where | Why |
|---|---|---|
| Discord token | `%APPDATA%\discord\Local Storage\leveldb\000005.ldb` | token grabbers read Discord's Local Storage |
| Discord token text files | `Desktop\discord_token.txt`, `%APPDATA%\discord\token.txt` | grabbers sweep for token files |
| `.env` with API keys | your profile root | stealers grep for `.env`, `sk-`, `ghp_`, `AKIA` |
| AWS credentials | `~/.aws/credentials` | grabbers copy `~/.aws` |
| Firefox cookies/logins | a second profile folder | stealers take every profile |
| Wallet JSON and `wallet.dat` | Documents | crypto stealers grep for seed/xprv/wallet |
| `passwords.txt` | Desktop, removable drives | the first folders file grabbers sweep |
| SSH private key | `~/.ssh/id_rsa` | opt-in with `--ssh`; a fake key breaks git/ssh if the real one is gone |
| Chrome/Edge/Brave logins + cookies | a new `Profile N` | opt-in with `--browser-profiles`; a browser can adopt that number |

Every secret contains `FAKE`, or is random in a way the service rejects.
Nothing here can log in to an account.  An existing file is never overwritten:
the decoy is skipped (or gets another name, for `passwords.txt`).  If the real
Discord folder exists, the Discord decoy is not planted at all.

## Use

```bash
python tools/honeypot/honeypot.py plan            # dry run, writes nothing
python tools/honeypot/honeypot.py plant --yes     # plant and print the manifest
python tools/honeypot/honeypot.py watch           # alert when a decoy is read
python tools/honeypot/honeypot.py status          # are the decoys still unchanged?
python tools/honeypot/honeypot.py remove --yes    # delete only what this tool made
python tools/honeypot/honeypot.py selftest        # prove read detection in a temp folder
```

`--root DIR` uses a sandbox instead of your profile, `--home DIR` moves the
manifest and log, `--no-drives` skips removable drives, and `--trigger watch`
turns off the SACL attempt.  `--ssh` and `--browser-profiles` turn on the two
opt-in decoys above.  The default list plants neither.

## How a read is detected

Two triggers, both optional:

1. **SACL (best, Windows, needs admin).** `plant` sets an audit rule on each
   decoy: successful read, write, execute and delete by `Everyone`.  Reads land
   in the Security log as event 4663, but only if the "Audit File System"
   success policy is on as well.  `plant` warns when it is off and prints the
   `auditpol` command to fix it.  `watch` reads that log.  Without admin, the
   rule cannot be set and the tool says so.
2. **Polling watcher (fallback, no admin).**  `watch` compares each decoy's
   last-access and last-write time every 0.5 s.  A newer access time is a read;
   a changed size or write time is a modification.  This needs the file system
   to update access times (NTFS does by default on current Windows).  If it
   does not, use the SACL trigger.

Alerts go to the console and to `%LOCALAPPDATA%\ABA-Honeypot\alerts.log`
(JSON lines).  `watch` takes a pid lock in that folder, so a second copy exits
with code 3 instead of watching twice.  Under `pythonw.exe` there is no console,
so startup text and errors go to `watch.out` in the same folder.

Use a python.org Python, not the Microsoft Store package: the Store version
redirects new folders under `AppData` into its package `LocalCache`, where a
stealer does not look.  `plant` warns when it sees that.  Set `ABA_HONEYPOT_WEBHOOK` to a URL to also POST each alert as
JSON; it is off unless the variable is set.

## Safety limits

- Never deletes or overwrites a real file.
- `remove` deletes a file only if its SHA-256 still matches the manifest; a
  changed file is kept and reported.
- No scheduled task, service, registry key or startup entry of its own.  A
  launcher you add (see `RUNNING.md`) starts `watch` at logon.
- Never writes to `Windows`, `Program Files` or other system folders.
- The default trigger asks for admin only for the SACL; `--trigger watch`
  needs nothing.

Tests: `python -m unittest discover -s tools/honeypot -v`
