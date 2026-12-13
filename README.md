**Note:** ABA's GitHub page was suspended for a while. It's back now, but it will take a few days to bring everything here up to date. The latest version is always at [abetterantivirus.com](https://abetterantivirus.com).

<div align="center">

# A Better Antivirus

ABA is a free infostealer detector for Windows, macOS and Linux. It plants fake passwords, crypto wallets, Discord tokens and browser logins where stealers look, and freezes any program that opens one. Use it alongside Windows Defender.

**It's not an antivirus. It's a better one.**

**[abetterantivirus.com](https://abetterantivirus.com)**

[![Download](https://img.shields.io/badge/download-abetterantivirus.com-30d158?style=flat-square)](https://abetterantivirus.com/download/)
[![Windows | macOS | Linux](https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-0078D6?style=flat-square)](#install)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-lightgrey?style=flat-square)](LICENSE)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20community-5865F2?style=flat-square&logo=discord&logoColor=white)](https://discord.gg/9SBt5BvGjh)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support%20ABA-FF5E5B?style=flat-square&logo=kofi&logoColor=white)](https://ko-fi.com/vulnix)

<a href="docs/demo.mp4"><img src="docs/demo.gif" alt="A real Discord token stealer, Windows Defender off: ABA freezes it the moment it opens a bait" width="800"></a>

<sub>A real Discord token stealer with Windows Defender off. It went for a fake Discord token and was frozen 158 ms later.<br><a href="docs/demo.mp4">Watch the full video with sound (46 s)</a></sub>

</div>

Despite the name, **keep Windows Defender on.** Antivirus tries to stop malware from running; ABA is the tripwire for when something gets past it, and that's the part antivirus is bad at. ([How ABA compares](https://abetterantivirus.com/aba-vs-antivirus/))

**Come say hi on [Discord](https://discord.gg/9SBt5BvGjh)**: talk to the developer, suggest what ABA should catch next, or learn about malware and reverse engineering with a fun community. ABA is free and built in spare time; if it's useful to you, you can [support it](#support-aba) on [Ko-fi](https://ko-fi.com/vulnix).

**Found a bug?** Tell us on [Discord](https://discord.gg/9SBt5BvGjh) or by email at [hello@abetterantivirus.com](mailto:hello@abetterantivirus.com). Security problems: [security@abetterantivirus.com](mailto:security@abetterantivirus.com) (see [SECURITY.md](SECURITY.md)).

<p align="center"><img src="docs/app-frozen.webp" alt="The ABA app after a catch: a big “Frozen.” headline, and the program that opened a fake Discord login shown as a red virus inside a block of ice, with Kill it, Unfreeze once and It's mine" width="800"></p>

ABA comes with a desktop app on Windows, macOS and Linux: it shows your baits, shows each catch as it happens, and lets you kill the program, let it go once or trust it. [Try it in your browser](https://abetterantivirus.com/#demo) on made-up data.

<p align="center"><img src="docs/app-home.webp" alt="The app's home screen: Protected, 14 baits armed, shown as glowing gems on a green web" width="395">&nbsp;<img src="docs/app-report.webp" alt="The app's full report on a catch: a timeline of the two seconds that mattered, what to do now, and where the program was sending" width="395"></p>

## Install

On a Mac or Linux? See [Linux and macOS](#linux-and-macos-early).

### Installer (Windows 10/11, 64-bit)

Download **[ABA-Setup.exe](https://abetterantivirus.com/download/)** and double-click it. It carries both the x64 and Arm64 builds of `aba.exe`, asks no questions, and protects the PC right away with the recommended baits, Balanced protection and automatic updates. Then the ABA app opens with a short welcome tour that ends with a **safe test**. Running Setup again on an existing install updates or repairs ABA without changing your settings.

> Releases aren't code-signed, so Windows SmartScreen warns that the publisher is unknown. Check the file's SHA-256 against `SHA256SUMS.txt` on the [download page](https://abetterantivirus.com/download/) first:
> ```powershell
> (Get-FileHash .\ABA-Setup.exe -Algorithm SHA256).Hash
> ```
> If it matches, click **More info → Run anyway**.
>
> If Windows Defender or another antivirus **blocks** ABA-Setup.exe instead, install with the [PowerShell command](#powershell) below.

### PowerShell

Prefer the terminal (or want to pick every bait and response yourself)? **Or did Windows Defender or another antivirus block ABA-Setup.exe?** Antivirus programs sometimes block a new installer for a few days, until enough people have run it (each release is reported to them as a false positive). This command installs the same ABA, the app included, and gets updates the same way. In PowerShell (right-click Start, then **Terminal**):

```powershell
irm https://update.abetterantivirus.com/install.ps1 | iex
```

It downloads the latest release for your PC, checks that its checksum list carries a valid signature from ABA's release key, checks the download against it, and installs the same way as ABA-Setup.exe ([read the script first](install.ps1) if you like): no questions, about a minute, then the ABA app opens with its welcome tour and the **safe test** (a harmless fake stealer reads a bait and you watch ABA freeze it). Afterwards `aba` works in the same PowerShell window. To pick every bait and response in the terminal instead, set `$env:ABA_ARGS = 'install'` first (or run `aba configure` later).

<p align="center"><img src="docs/setup.png" alt="The end of setup: every step ticked, then a summary card saying you're protected" width="720"></p>

<details>
<summary><b>Other ways to install (silent flags, test VMs, by hand)</b></summary>

**Silent installer** (the same as double-clicking it: recommended baits, Balanced response, automatic updates on, and the extras off unless you ask for them; a flag you give is also not asked again in the app's welcome tour):

```powershell
.\ABA-Setup.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART
```

Optional flags (first install only; an existing install keeps its settings):

| Flag | Meaning |
|---|---|
| `/NTFYTOPIC=my-topic` | Send phone alerts to this [ntfy](https://ntfy.sh) topic (letters, digits, `-`, `_`) |
| `/AUTOUPDATE=0` | Don't update automatically (`1`, the default, does) |
| `/CLIPPERS=1` | Detect clippers with the clipboard bait (`0` or not given: off) |
| `/MINERS=1` | Detect hidden crypto miners with the miner trap (`0` or not given: off) |
| `/UNDO=1` | Ransomware undo (`0` or not given: off) |
| `/NETSHIELD=malware,ads` | Block sites with NetShield: lists separated by commas (`malware`, `ads`, `telemetry`, `adult`, `gambling`, `social`, `piracy`, `bypass`), or `default`, `all`, `off` (not given: off) |
| `/PRESET=alert\|balanced\|strict` | Response preset (default `balanced`) |
| `/LEARNING=3` | Days of learning mode; only changes something with `strict` (default `0`) |
| `/CANARYEMAIL=me@example.com` | Create canary tokens that email this address |
| `/BAITS=id,id` | Plant specific baits instead of the recommended set (`aba bait catalog` lists them) |
| `/LOG=setup.log` | Write Inno Setup's log, including ABA's output (keep it private: it records your command line and user folder) |

**Test VM, no questions asked** (strict mode, no learning period):

```powershell
$env:ABA_ARGS = 'install --yes --preset strict --learning 0'; irm https://update.abetterantivirus.com/install.ps1 | iex
```

**By hand:** download `aba_<version>_windows_amd64.exe` (or `arm64`) from `https://update.abetterantivirus.com/releases/v<version>/`, verify its SHA-256 against `SHA256SUMS.txt`, and run it with `install`.

> Only ever paste `irm … | iex` commands from sources you trust: it's also how many infostealers get installed ("paste this to fix your PC"). This script is open, and refuses to run a download that isn't in a checksum list signed with ABA's release key.

</details>

## Support ABA

ABA is free and built in spare time. If it's useful to you, you can support it on [Ko-fi](https://ko-fi.com/vulnix) (by card, no account needed). Thank you!

Questions, ideas, or just into malware and reversing? Join the [Discord](https://discord.gg/9SBt5BvGjh).

## Why this works

Infostealers (Lumma, RedLine, Vidar, StealC…) are the most common malware on personal PCs. They sweep your browsers, wallets, Discord and Telegram sessions, and documents, zip it all up and upload it — usually within seconds. Most **collect first and upload at the end**, and collecting means opening files in known places. ABA puts tripwires in those exact places.

- **Fake files** where file grabbers look: a password list on the Desktop, in Documents and in your home folder, a wallet recovery phrase, 2FA backup codes, and a KeePass database. Every install names them differently (from what grabbers search for), so they can't be skipped by name.
- **Fake app data for apps you don't use:** Opera, Vivaldi, Yandex and Brave browser profiles (real SQLite databases with saved logins and cookies), MetaMask, Exodus, Electrum and Atomic wallets, Telegram sessions, Discord tokens, FileZilla servers, and AWS keys. Nothing legitimate reads these when the app isn't installed, so the signal is clean. ABA checks what you actually have installed and never fakes data for those apps. If you install one later, ABA notices, retires that decoy and tells you — it has to be the real thing, signed by its publisher in its install folder; a file that merely looks like the real app is reported instead.
- **A fake profile inside the browsers you do use:** a `Profile 23` (or similar) folder next to your real profiles in Chrome, Edge and Brave, with saved logins and cookies. Stealers take every profile folder; the browser itself only opens the ones it knows, so it never touches this one. Checking whether the browser is installed doesn't help a stealer dodge it. Nor does running its code inside the genuine browser to get past the browser's own cookie encryption: on Windows, a browser that opens the fake profile and was started suspended, hidden, with no window on your screen, or by a program ABA wouldn't trust, is a stealer's throwaway copy, and it's frozen whole along with whatever started it. If it's the browser window you're actually using, ABA doesn't freeze it (you'd lose your work): it cuts the internet of every window of that browser and tells you, and one click gives it back. The program that put its code in (it holds a way into the browser's memory) is frozen and cut off, if ABA would stop it for reading a bait itself.
- **Canary tokens** (optional): fake keys that email you if someone uses them later, even if your PC was never online to tell you.

ABA catches infostealers by **what they do**, not by recognising the file, so it works on brand-new ones no antivirus has a signature for yet.

Longer guides on the website: [What is an infostealer?](https://abetterantivirus.com/what-is-an-infostealer/) · [How to check your PC for an infostealer](https://abetterantivirus.com/check-for-infostealers/) · [Canary files against infostealers](https://abetterantivirus.com/canary-files/) · [ABA vs antivirus](https://abetterantivirus.com/aba-vs-antivirus/)

```
> aba test

 A harmless copy of ABA in your Temp folder is about to read passwords.txt on the Desktop,
 exactly the way a stealer would. Nothing leaves your PC and your network isn't touched.

 ✓ Caught      critical: unsigned program running from a user-writable folder: typical of stealers
 ✓ Frozen      72 ms after it opened the bait, before it could read a byte
 ✓ Alerted     popup on your desktop, and your phone (ntfy)
 ✓ Cleaned up  the fake stealer was killed and deleted
```

## How it works

```
 stealer opens a bait
        │
        ├──► instant freeze: oplock breaks immediately (~0.1 s to freeze) ──┐
        │                                                                    ▼
        └──► backup: NTFS audit rule ──► Security event 4663 ──► ABA service (SYSTEM)
             (Windows delivers these in a few ms to ~1 s)                    │
               1. instant verdict from path/name ───┤ unsigned + Temp/AppData/Downloads? script host?
               2. freeze the process tree ──────────┤ (already frozen on the instant path)
               3. verify the code signature ────────┤ signed legit app? → unfreeze, just note it
               4. collect details while frozen ─────┤ command line, parents, hash, connections
               5. block / kill / isolate ───────────┤ as configured
               6. alert ────────────────────────────┘ desktop popup + toast + phone
```

- **Instant freeze** (on by default, `aba instant on|off`): ABA holds an exclusive *opportunistic lock* on every bait so Windows tells it the moment one is opened. If the opener is suspicious, ABA freezes it right away — typically ~0.1 s after the open — instead of waiting for the event log. To stay safe, it only acts on ordinary non-admin programs running as you (never system processes or ABA itself), and if it can't pinpoint the opener with certainty it doesn't guess.
- **Event-log backup** uses Windows' own file auditing (an NTFS audit rule on each bait, read through the Security event log). No kernel driver, no background scanning, next to no CPU use while idle. Malware running as you can neither see nor remove the audit rules, and can't read ABA's files to find out where the baits are.

<details>
<summary><b>Under the hood: oplocks, non-blocking opens, execute-only mappings and hard links</b></summary>

- **Finding the opener from an oplock:** When a program opens a guarded bait, Windows pauses it inside its open call and notifies ABA, without naming the PID. ABA snapshots the threads that entered a kernel wait at that moment and are still stuck a few milliseconds later, then releases the oplock. The opener wakes at that exact instant; an innocent thread waiting on something else (like a pipe) stays stuck. Identified precisely, never guessed — if more than one program wakes at once, ABA leaves it to the event log. (If a program already known to be sweeping is among the paused threads, ABA decides while its open is still held.)
- **Non-blocking ("ghost") opens:** A program can ask Windows *not* to pause it (`FILE_COMPLETE_IF_OPLOCKED`), so no thread is ever stuck. That open still leaves a handle behind, which ABA queries (`NtQueryInformationFile`) to find who newly holds the bait before it can read through the handle. Refusing to be paused is itself flagged as evasion (**critical**).
- **Execute-only mappings:** A program can open a bait for execute access only (`FILE_EXECUTE`) and map it into memory to read its bytes without ever asking for read access. Both ABA's oplock guard and its NTFS audit rule treat execute access on a bait as a read, so it's caught on both paths (and paired with a non-blocking open, it's also flagged as evasion).
- **Hard links:** Anything running as you can create a hard link to a bait and open it under a path ABA has never seen. The oplock and audit rule belong to the underlying file, so ABA matches audited opens by NTFS file ID — and if the link was deleted before the event arrived, correlates it with the oplock open it just saw. Reading a bait through a hard link is flagged as evasion (**critical**).

</details>

- **Severity** is automatic. Malware without admin rights can't write to `Program Files` or `Windows`, and infostealers are almost always unsigned binaries in user-writable folders or abuse script hosts like PowerShell or mshta:

  | Reader | Severity |
  |---|---|
  | Anything that goes through **several apps' data** within 2 minutes (a sweep), alone or split over several programs | **critical** |
  | Anything using a **trick to read unseen**: opening a bait so Windows doesn't pause it, a hard link, a copy of ABA as a disguise | **critical** |
  | A Windows program running **injected code** (code that isn't from any file on disk) | **critical** |
  | Unsigned program in Temp, AppData, Downloads, Desktop… or inside the Windows folder | **critical** |
  | Signed program in a user folder running an **unsigned DLL from its own folder** (sideloading) | **critical** |
  | PowerShell, cmd, mshta, rundll32, wscript, Windows tools that copy or upload a file for you (certutil, extrac32, certreq, scp…), and tools stealers hide in (RegAsm, AppLaunch, vbc, MSBuild, more.com…) | **critical** |
  | Java, Python, Node… running a script or `.jar` from your Desktop, Downloads or Temp (a "game" you double-clicked) | **critical** |
  | Java, Python, Node… started by an **unsigned program in your folders** (a fake game, movie app or tool in AppData that brings its own Java), directly or through cmd/PowerShell. That program and its other copies are frozen too | **critical** |
  | The genuine browser opening the **fake profile inside it** (Windows): code is running inside it. Started suspended, hidden, with no window, or by an untrusted program: frozen whole, with what started it. The browser you're using: left running, its internet cut, and the untrusted program holding a way into its memory frozen | **critical** |
  | Signed app in a user folder, scripting runtimes (Python, Node, Java) you start yourself (a terminal, an editor, Explorer, a signed launcher, pip's and uv's tool launchers), other Windows programs in your session, network share reads | **warn** |
  | Codex, Claude Code or Gemini CLI **installed with npm**, started from a terminal you typed into | **warn**, never frozen |
  | A **coding agent** ABA knows by its publisher's signature (Claude Code, the Claude app, Codex, Cursor, VS Code, Windsurf, Antigravity, T3 Code, Zed), and the shells and system tools it runs | **info**, never frozen at any level |
  | Signed, installed software (Program Files), Windows services, the preview pane | **info**: noted quietly, no popup |
  | Defender, Windows Search, your trust rules | ignored |

- **Behaviour beats identity.** Infostealers often hide inside a legitimate program (process injection / hollowing), so *who* opened a bait can lie. *What* it opened can't: a real app only touches its own data, while a stealer grabs everything it knows in seconds. A process that reads several different apps' baits (your password files count as one; browsers, Discord, wallets… each count on their own) is stopped as a stealer whatever it claims to be — signed, trusted by you, or part of Windows. Only Defender, Windows Search, programs you explicitly allow to read everything (such as a backup tool) and the coding agents ABA knows are exempt. When a Windows program reads a bait, ABA also looks inside it for a whole program running from memory that isn't backed by any file, the footprint of injected code.

- **Destroying a bait counts like reading one.** A program that opens a bait only to write to it, or deletes it, has no use for what's in it: that's what ransomware and wipers do to a file. So one that would be stopped for reading a bait (an unsigned program in a user-writable folder, a script host) is stopped the same way for going to overwrite or delete it, inside the open where the system can hold it there. And a program that goes to overwrite your *documents* in two different folders within two minutes is stopped as ransomware whatever it is or is signed by, except the system's own sync (OneDrive and iCloud put your Desktop and Documents back file by file). A program that looks legitimate deleting one bait (you in Explorer, a cleaner) is only reported, and the bait put back; so is a script host deleting one (you at a prompt, or a script of yours), but a script that deletes your documents in two folders is stopped as a wiper.
- **Responses** per severity:

  | Preset | Critical | Warn |
  |---|---|---|
  | Alert only | notify | notify |
  | **Balanced** (default) | freeze + block that program's internet | notify |
  | Strict | freeze + block + isolate the PC | freeze |

  Isolation uses the Windows Filtering Platform (the same engine enterprise "isolate device" uses). It survives reboots so malware can't wait it out, and still lets ABA's own phone alerts through. `aba release` undoes everything.

- **Frozen means frozen.** A stealer is rarely one process, and anything running as you can un-suspend a suspended process. ABA freezes the whole thing — the reader and what it started, the unsigned loader or script host that started *it*, and other running copies of the same file — and holds them in a frozen job object that only the ABA service can reach, so no accomplice can thaw them (`aba resume` and `aba release` ask the service to). Windows' own processes are never frozen, checked by the real file on disk: a stealer that calls itself `svchost.exe` is.

## Standalone decoy honeypot

`tools/honeypot/honeypot.py` is a small Python tool for a PC where you don't want to install ABA. It plants fake credentials where stealers look first — a Discord token (in Local Storage and in two text files), `.env` API keys, `~/.aws/credentials`, Firefox cookies and logins, wallet files and a Desktop `passwords.txt` — and alerts when one is read. Every value is invalid. No admin rights, no service, no persistence, and a manifest so `remove` deletes only the files it planted. Removable drives are included by default; `--no-drives` skips them. Two riskier decoys are opt-in: `--ssh` for `~/.ssh/id_rsa` and `--browser-profiles` for a fake profile inside a real browser.

```
python tools/honeypot/honeypot.py plan           # dry run
python tools/honeypot/honeypot.py plant --yes    # plant
python tools/honeypot/honeypot.py watch          # alert on a read
python tools/honeypot/honeypot.py remove --yes
```

Reads are detected with a file-system audit rule (SACL, needs admin) or, without admin, by polling last-access times. See [tools/honeypot/README.md](tools/honeypot/README.md).

## Everyday use

```
aba              live dashboard
aba test         simulate a stealer safely and watch it get caught
aba alerts       what touched your baits (aba alerts show <id> for everything)
aba doctor       check everything is armed (--fix to repair)
aba learn        trust several of your own apps at once
```

When something trips:

```
aba trust <id>       it's yours: undo everything and stop alerting about it
aba kill <id>        it's malware: end what the alert froze (it stays cut off)
aba resume <id>      not sure: let it run again, without trusting it
aba release          undo all responses: network back, everything unfrozen/unblocked
aba report <id>      did it take your real data? the full report, as a page in your web browser
```

Setup:

```
aba configure    change baits, response, learning mode, phone alerts, updates, canary tokens
aba update       check for a new version and install it (--check to only look)
aba bait list | show <id> | add <path or catalog id> | remove <id> | rename | catalog
aba ignore list | add <pattern> [--signer X] | remove <n>
aba instant [on|off]
aba agents [on|off]            trust AI coding agents (on)
aba uninstall [--purge]
```

Most commands ask for administrator rights (a Windows prompt): what touched which bait, and where the baits are, is exactly what an infostealer would like to read, so ABA's files are closed to everything not running as admin. Plain `aba` works without: it shows whether you're protected and whether anything is waiting for you.

**Don't open your bait files**: that's a read. Use `aba bait show <id>` instead; it prints the content without touching the file. If you do open one, Windows adds it to *Recent files*, and apps like Copilot then read it (that's how we found out). ABA removes those shortcuts automatically.

## When it's one of your apps

Every alert asks whether that program should be reading that bait. One click on *It's mine* undoes anything ABA did (unfreezes it, restores its internet) and stops alerting on it. A read by a program that already looks legitimate (signed, installed software, like Edge opening the password list on your Desktop after it starts) doesn't ask at all: it's noted quietly in `aba alerts`, with no popup, and you can trust it from there with `aba trust <id>` if you like a clean history. Should that same program go on to change or delete a bait, you hear about it. Trust is kept as narrow as possible so malware can't reuse it:

- it covers **only the bait(s) the program was seen reading**: code injected into a trusted app that goes after anything else is still caught;
- a signed program is pinned to its folder **and** its code-signing publisher;
- an unsigned program is pinned to **that exact file** (its SHA-256), not its path, since anything can be dropped at the same path later;
- a script host or runtime (`python.exe`, `powershell.exe`, `java.exe`…) is pinned to **the exact command line**: trusting your script never trusts every script;
- a Windows program (or script host) that went through several apps' data is never trusted permanently, only unfrozen that once;
- nothing that used a trick to read unseen is trusted permanently from an alert, and a trick overrides trust you gave earlier. If a backup or security tool of yours really reads files that way, allow it as administrator with `aba ignore add "<path>" --signer <publisher> --allow-tricks`.

When something is **frozen**, the popup asks "Kill it?" and reminds you that games, mods, cheats and cracks never need to read this, rather than asking "is it yours?" (you *did* start that cracked game yourself). Only signed programs can be trusted in one click; anything else is unfrozen that once (`aba trust <id>` in a terminal still trusts it, pinned to the file). A program that keeps touching a bait without you answering only pops up once every 12 hours, except script hosts and anything critical; the rest goes to `aba alerts`.

**Coding agents** (Claude Code, Codex, Cursor, VS Code, Windsurf, Antigravity, T3 Code, Zed, the Claude app) read and search your files all day, and so do the shells and tools they start. ABA recognizes them by their publisher's code signature (on Linux, by the package that installed them), never by name, and only notes their reads quietly: never a popup, never frozen at any level, even when they go through several apps' data. The same goes for the shell or `grep` an agent started, as long as nothing unsigned stands between them (a project's script, a `python -c` one-liner, a program from your folders) and the agent itself wasn't started by something ABA doesn't trust. Codex, Claude Code and Gemini CLI installed with `npm install -g` can't be checked that way: started from your terminal, they get a warning that never freezes them.

**Learning mode** (Strict and custom setups, 3 days by default): critical threats are stopped from minute one, while merely suspicious programs only alert so you can mark your own apps before Strict starts freezing them. You get a notification when learning mode ends. `aba learn` lists everything that tripped so you can trust several at once.

## After a catch: did it take your real data?

After a catch, ABA's report tells you whether the program had already opened your real browser data, wallets or keys, whether anything left the PC, and what to do about each, now.

## Clipboard bait (Windows)

Catches clippers: malware that swaps a crypto wallet address you copy for the attacker's. Off until you turn it on.

## Miner trap (Windows)

Catches hidden crypto miners when they try to reach a mining pool, and tells you which wallet they mine for. Off until you turn it on.

## Fake password window (macOS)

Freezes the fake "enter your password" windows that Mac stealers (Atomic/AMOS, Poseidon, Odyssey, Banshee…) show to get your login password.

## Discord put back (Windows, macOS, Linux)

Puts the Discord app back when a stealer has rewritten it to keep sending your login after the stealer is gone.

## NetShield (Windows, Linux, macOS)

Blocks malware, phishing and scam sites, ads and trackers (and, if you switch them on, more lists) for every program on the PC, without your internet ever depending on ABA running.

## Ransomware undo (Windows, macOS)

Brings back files that ransomware scrambled before ABA stopped it. Off until you turn it on yourself, because it uses disk space.

## Phone alerts

ntfy (free, no account), Discord webhook, Pushover or email: your phone gets what your PC shows you, from the level you choose, even when the PC is isolated.

## Updates

On Windows ABA keeps itself up to date automatically from the start (turn it off in the app's welcome tour or Settings, with `aba update auto off`, or with Setup's `/AUTOUPDATE=0`); the terminal setup (Linux, macOS) asks. Run `aba update` yourself any time.

When it's on, the service checks ABA's update site (`update.abetterantivirus.com`) about once a day. A new version is only installed if:

1. the release's `SHA256SUMS.txt` carries a valid **ed25519 signature** from ABA's release key (the public key is built into ABA), and
2. the downloaded `.exe` matches its hash in that signed list.

So a swapped release file, a compromised mirror or a proxy can't get code onto your PC. The update swaps the binaries, restarts the service, and **rolls back automatically** if the new version doesn't start. It never downgrades, ignores pre-releases (a PC you switched to the beta channel also takes betas), and never updates in the middle of an incident (while something is frozen or the PC is isolated).

Want new versions a few days early? Turn on **Get new versions early (beta)** in the app's Settings → Updates, or run `aba update channel beta`. Betas are signed and checked exactly like releases, and you move to the release when it's out.

## Honest limitations

- **It's a tripwire, not a shield.** It catches infostealers that go looking for files. A stealer that only grabs your real browser data and never touches a bait won't trip it. ABA's code is public, so a stealer can be written to know it: what it can't do cheaply any more is tell which files are baits (their names differ per install, ABA's own records are closed to it, the fake apps hold up to a look, and checking that a browser is really installed doesn't help against a fake profile inside it). One that reads each browser's own list of profiles and takes only those, and nothing else on the PC, still stays under the wire.
- **Against ransomware it's a tripwire too, and a late one.** ABA stops ransomware when it reaches a bait, not before: whatever it encrypted on the way there, and in the tenth of a second before the freeze, is gone, unless [ransomware undo](#ransomware-undo-windows-macos) is on (and nothing deleted its copies: ransomware running as administrator can). Baits sit where stealers look, not at the start of every folder ransomware walks. Ransomware that reads a file before rewriting it is caught as a reader; inside a program you trust it's only caught by the two-folder rule, and only where the system says an open was for writing (Windows and macOS, not Linux).
- **Speed.** With instant freeze a stealer is frozen about 0.1 s after it opens a bait (it gets the fake bait contents, not your real data). Without it, ABA waits for the event log: a few ms to about 1 s. A stealer that uploads each item the moment it reads it may get something out first; freezing stops whatever it hasn't sent yet.
- **A reader that's already gone can't lead to its parent.** ABA freezes the program that started a critical reader by looking at it while it's alive (instant freeze does). A reader that exits before its event arrives, on a PC where instant freeze couldn't single it out, is reported and cut off, but whatever started it isn't known. Its file's internet stays cut either way.
- **Instant freeze is deliberately cautious.** It skips programs running as administrator and anything it can't pinpoint with certainty; those are still caught by the event-log path, just a little later.
- **Code inside the browser you're using isn't frozen.** When the browser window you're using opens the fake profile (an add-on, or a stealer that injected into it), ABA cuts the internet of every window of that browser instead, until you give it back; it can't take the injected code out (close the browser and open it again). It freezes the program that put the code in only while that program still holds its way into the browser, and only one ABA would stop for reading a bait (a signed one is named, not stopped). A browser running in the background with no window open (Chrome's "keep running in the background", Edge's startup boost) counts as one nobody is using, and is frozen if it opens the fake profile. A stealer's browser that has already exited when ABA looks is reported, with nothing left to freeze. All of this is Windows only for now; on Linux and macOS the browser opening its fake profile is a warning.
- **Admin malware.** Malware running as administrator can stop the service, clear the audit policy or remove filters. ABA alerts if auditing is switched off, but it can't defend against an attacker who already owns the machine.
- **If the service is killed mid-incident, what it froze is ended.** A hold that nobody is left to release would otherwise stay frozen for good. That only happens if the service crashes or is killed; stopping, updating or reinstalling it releases holds properly (frozen programs stay suspended).
- **Injection is judged by its results, not watched as it happens.** Seeing one process write code into another needs a kernel driver or Microsoft's protected-antivirus signing, which ABA doesn't have. It catches injected stealers by what they read (sweeps) and, inside Windows programs, by the injected code they leave in memory. A stealer injected into an app you trusted that reads *only* the one bait you trusted that app with would get through; nothing real works that way, but it's possible. The memory check skips programs that legitimately generate code (.NET, Java, browsers), and newer tricks that disguise injected code as a file on disk (module stomping, process ghosting) aren't detected by it; the sweep rule still applies to them. Windows' own desktop processes (`explorer.exe` and a few others) are never frozen even with code injected into them: their internet is cut instead.
- **Desktop popups need you to be signed in.** Detections are always logged and phone alerts always go out, and responses happen either way.
- **Some legit software reads files** (backup, sync, search tools, Edge after it starts). If it's signed, installed software, ABA notes it quietly and doesn't interrupt you; anything else asks, and one click on *It's mine* handles that. Noting such reads quietly also means a stealer hiding inside an installed program that reads one bait and stops there doesn't make a popup; one that goes on to read several apps' data still does. A backup tool that copies your whole AppData looks like a sweep; allow it to read everything with `aba ignore add "<path>" --signer <publisher>` (or *It's mine* on the sweep alert, for signed programs).
- **Coding agents are trusted to read.** A known coding agent at work is never stopped, so whatever makes the agent read for it is too: a prompt injection, a command someone talks you into pasting, a malicious extension running inside VS Code or Cursor. Anything unsigned between the agent and the read, and anything untrusted that starts it, is still judged as before.
- **`~/.aws/credentials` is read by every AWS SDK** (OpenCode, Claude Code, VS Code, Terraform…), so a *signed* program reading it is only logged. Unsigned programs, script hosts and runtimes still trip it, and the other baits are unaffected.
- **The report after a catch can only say what ABA could see**, and says so when it can't tell.
- **Low profile, not hidden.** The service and program folder are called "File Access Monitor" so they don't advertise themselves to malware that checks for honeypots, while Windows' Installed apps list and Start menu show it as **A Better Antivirus** so you can always find it, and so do the program's file properties (see [What is famsvc.exe?](#what-is-famsvcexe-file-access-monitor)).

## What gets changed on your PC

| What | Where | Undone by uninstall |
|---|---|---|
| Program | `C:\Program Files\File Access Monitor` | ✓ |
| Service | `FileAccessMonitor`, shown as "File Access Monitor", runs `famsvc.exe` (a copy of `aba.exe`; LocalSystem, auto-start) | ✓ |
| Data, alerts, logs | `C:\ProgramData\FileAccessMonitor` (admins only; a status summary in `public\`) | alerts kept unless `--purge` |
| Audit policy | "Audit File System: Success" | ✓ restored to what it was |
| Evidence | `C:\ProgramData\FileAccessMonitor\evidence` (admins only): one folder per caught program | kept unless `--purge` |
| Baits | your folders + fake app folders | ✓ (files you made yourself are kept) |
| Firewall filters | WFP provider "A Better Antivirus" (only while responding) | ✓ |
| Extras you switch on (miner trap, ransomware undo, NetShield…) | their own settings, listed in ABA's state | ✓ |
| Icon by the clock | the ABA app's tray icon, started as you when you sign in (`aba tray off` hides it) | ✓ closed by uninstall |
| Installed apps & Start menu | **A Better Antivirus** entry in Windows' Installed apps and Start menu | ✓ |
| PATH | adds the program folder | ✓ |

**What goes over the network:** phone alerts you set up; if you opt in, canary token creation (your email is sent to canarytokens.org); with automatic updates on, a daily request to `update.abetterantivirus.com` for the latest release; NetShield's block lists, if it's on; and, when one is missing from the install, ABA's own version of the miner trap's pool list or the desktop app, from the same release on the update site and checked against its signature. Nothing else, no telemetry.

## Common questions

More answers on the [website](https://abetterantivirus.com), including how ABA fits next to Defender and other security tools: [ABA vs antivirus](https://abetterantivirus.com/aba-vs-antivirus/).

### Does ABA slow down my PC?

No, not the way traditional antivirus does. ABA has no kernel driver, doesn't scan your files and doesn't inspect every file your programs open. It puts out a few dozen bait files and lets the operating system watch just those: on Windows, its own file auditing (an NTFS audit rule on each bait) and an opportunistic lock on each bait, both built into Windows; on Linux, fanotify marks; on macOS, Apple's eslogger. A program that never touches a bait never meets ABA. While nothing touches one, the service mostly waits: in a 10-minute idle test on a Windows 11 virtual machine it used about 0.4% of one processor core and 70 MB of memory. When a bait is opened, ABA checks that one program (its signature, where it runs from), which takes milliseconds. On macOS, eslogger reports every file opened on the Mac and ABA picks out the baits, which costs a little more on a busy Mac. The desktop app's animated 3D view uses some processor and graphics while its window is open; close it and ABA keeps protecting you without it.

### What is famsvc.exe ("File Access Monitor")?

It's ABA's background service, not malware. `famsvc.exe` is an identical copy of `aba.exe` that Windows runs as the service **File Access Monitor** (`FileAccessMonitor`), as LocalSystem, from `C:\Program Files\File Access Monitor\famsvc.exe`. The neutral name is on purpose: a stealer listing services doesn't see "antivirus" there, while Installed apps and the Start menu show ABA by name. To check yours:

- Right-click it, **Properties → Details**: product name *A Better Antivirus*, original file name `aba.exe`, the version, and this project's address.
- `aba doctor` names the service and the exact program it runs, and says so if that was ever changed.
- Releases aren't code-signed, so compare its SHA-256 with the release's `SHA256SUMS.txt` (the line for `aba_<version>_windows_amd64.exe`, or `arm64`): `(Get-FileHash "C:\Program Files\File Access Monitor\famsvc.exe").Hash`. That list itself carries ABA's release signature, which the updater checks.

On macOS the same service is the launchd daemon `com.fileaccessmonitor.service`, running `famsvc` inside `/Library/Application Support/File Access Monitor/File Access Monitor.app` (the name you switch on under Full Disk Access). On Linux it's the systemd unit `file-access-monitor.service`, running `/usr/local/lib/file-access-monitor/famsvc`. `sudo aba doctor` shows both, and `/usr/local/bin/aba` is a link to that same program.

## Linux and macOS (early)

Windows is where ABA started and where it's been used longest. Its main protection also runs on Linux and macOS, and every change is built and unit-tested for both. Both are new: tell us how it goes on yours, on [Discord](https://discord.gg/9SBt5BvGjh) or at [hello@abetterantivirus.com](mailto:hello@abetterantivirus.com).

### macOS 14 or newer

Download **[ABA-macOS.pkg](https://update.abetterantivirus.com/stable/ABA-macOS.pkg)** (Apple silicon and Intel) and open it. It isn't code-signed, so the first time macOS says it can't check the package: open *System Settings → Privacy & Security*, scroll down, click **Open Anyway** next to the message about ABA-macOS.pkg, and open it again. Check its SHA-256 against `SHA256SUMS-macos.txt` first (`shasum -a 256 ABA-macOS.pkg`). Then switch on **Full Disk Access** for **File Access Monitor** in *System Settings → Privacy & Security → Full Disk Access*: without it, macOS doesn't tell ABA who opens a file. Because ABA isn't signed, macOS may take an updated ABA for a different program and stop its Full Disk Access; ABA then warns you on the desktop and your phone, and `sudo aba doctor --fix` opens the setting (switch it off and on again). On macOS 27 the installer may not be allowed to make some bait folders in `~/Library/Application Support`; setup then leaves those baits out, and ABA plants them by itself once it has Full Disk Access (`sudo aba doctor` lists the ones still waiting).

- **What works:** noticing a bait being opened through Apple's **`eslogger`**, a few milliseconds after the open, including reads through hard links and copies made through Finder, traced back to the script that asked Finder for them (Finder's copy helper is frozen with that script, and only then). Freezing with **`pid_suspend`**, which the program's own user can't undo. Closing a frozen program's connections, and in Strict mode cutting the whole Mac off with **`pf`** while ABA's phone alerts still get out. Judging programs by their **code signature** (Apple, Developer ID, App Store) and by what started them. Desktop popups, phone alerts, the report after a catch, NetShield, a **launchd** service, automatic updates, and `aba uninstall [--purge]`. If iCloud Drive syncs your Desktop and Documents, setup asks before planting decoys there, since they would show up on your other Apple devices.
- **Not there yet:** pausing the opener inside its open, before it reads (that needs an Endpoint Security entitlement from Apple, requested), cutting just one program's internet (needs a Network Extension entitlement), and the injected-code check. Secrets are kept in a file only root can read, not in the system keychain.

### Linux (with systemd)

```sh
curl -fsSL https://update.abetterantivirus.com/install.sh | sh
```

The script downloads the latest release for your machine, checks that its checksum list carries a valid signature from ABA's release key, checks the download against it, and runs the setup ([read it first](install.sh)). There are also `.deb`, `.rpm` and tarball files on the [download page](https://abetterantivirus.com/download/), for amd64 and arm64: install one, then run `sudo aba install`.

- **What works:** the kernel (**fanotify**) stops a program inside its `open()` of a bait until ABA has judged it, so a stealer is frozen before it reads a byte; hard links and renamed copies are recognised. Freezing in a **cgroup v2** group only root controls, so the program's user can't thaw it. Cutting a frozen program off the internet, and in Strict mode isolating the machine, with **nftables** (ABA's phone alerts still get out). Linux has no code signatures, so ABA goes by **who installed the program** (a package: `dpkg`, `rpm`, `pacman`, `apk`, snap or system flatpak, in folders only root can write) and **what started it**: `cat` typed in your terminal is a warning, the same `cat` run by a script from a download is a stealer. Desktop popups with the same choices as on Windows, a deleted or replaced bait put back within a second (naming who did it), trust for a scheduled backup pinned to its exact command, a fake profile inside your real Firefox and Chromium-based browsers, a **systemd** service, automatic updates, and `aba uninstall [--purge]`.
- **Not there yet:** secrets are kept in a file only root can read, not encrypted with a machine key; without nftables (iptables-only systems) ABA still freezes, but can't cut the internet, and says so.
- **SELinux** (Fedora, RHEL, CentOS Stream): setup labels ABA's program folder `bin_t`, so that systemd runs the service as an ordinary service (with a `semanage fcontext` rule when `semanage` is installed; `sudo aba uninstall` removes it). Tested on Fedora 45 (enforcing) and Ubuntu 24.04 and 26.04 (AppArmor needs nothing). `sudo aba doctor` shows the label and the service's domain.

## Building

This repository holds the ABA CLI. You need Go (see `go.mod`):

```
go test ./...
go build -o dist/aba.exe ./cmd/aba
```

Admin-only integration tests (real audit rules, Security log, WFP) run locally from an elevated shell with `ABA_INTEGRATION=1 go test ./internal/integration/`, and the full end-to-end suites (install → fake stealers → freeze/kill/isolate → uninstall) run on Windows, Linux and macOS virtual machines before a release. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Security

Found a way to bypass or abuse ABA? Please report it privately: see [SECURITY.md](SECURITY.md).

## License

The code in this repository is licensed under GPL-3.0. The ABA app installers are covered by [LICENSE-APP.md](LICENSE-APP.md).
