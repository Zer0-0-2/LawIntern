# LawIntern — Local AI Assistant for Lawyers

A fully local AI assistant for German-speaking law offices. Import legal documents (briefs, pleadings, contracts), then chat with an AI that searches and summarizes them — without a single byte of client data ever leaving your computer.

---

## How it works

```
Your documents  →  Local database  →  Local LLM (Ollama)  →  Chat interface
    (PDF/TXT)        (SQLite)          (runs on your PC)       (browser)
```

The web interface runs on `localhost:5000`. The AI model runs via [Ollama](https://ollama.com) entirely on your machine. No cloud, no API keys, no subscriptions.

---

## Features

- **Private by design** — runs on `127.0.0.1`, no internet required after setup
- **Document import** — upload `.pdf`, `.txt`, or `.md` files, or paste text directly
- **Case management** — organise documents into cases (*Fälle*)
- **AI chat** — ask questions in natural language; the assistant cites every source by document ID, title, and date
- **Multi-database support** — link and switch between multiple document databases
- **Password protection** — login with brute-force lockout (5 attempts → 15-minute block)
- **Streaming responses** — answers appear word by word, like a real conversation

### Example questions you can ask

> "Show all active cases"
> "What are the facts in case 2024-001?"
> "Search for documents about *Nachfrist*"
> "What arguments did the opposing party make?"
> "Summarise the statement of claim in case 2024-002"
> "Which tenancy law cases do we have?"

---

## Requirements

- **Python 3.10+**
- **[Ollama](https://ollama.com/download)** (free, runs locally)
- ~5 GB disk space for the AI model (downloaded once during setup)
- Windows, macOS, or Linux

---

## Installation

### 1. Install Python

Download from [python.org/downloads](https://www.python.org/downloads/).
On Windows, check **"Add Python to PATH"** during installation.

### 2. Install Ollama

Download from [ollama.com/download](https://ollama.com/download) and install it.
After installation, make sure Ollama is running (system tray on Windows, menu bar on macOS).

### 3. Run the setup wizard

```bash
python einrichten.py
```

This will:
- Install all Python dependencies
- Download the AI model (~5 GB, one-time)
- Ask you to set a password
- Create the local database

Setup takes about 10–15 minutes on first run.

---

## Daily use

**Windows:** double-click `starten.bat`
**macOS / Linux:** double-click `starten.sh` or run:

```bash
python starten.py
```

Your browser opens automatically at `http://localhost:5000`. Enter your password and you're in.

To stop: close the terminal window or press `Ctrl+C`.

> Ollama must be running before you start the assistant. It starts automatically on Windows; on macOS open the Ollama app from the menu bar first.

---

## Importing documents

1. Click **"Dokument importieren"** (top right in the browser)
2. Select an existing case or create a new one
3. Upload a `.pdf`, `.txt`, or `.md` file — or paste text directly
4. Fill in title, date, and document type
5. Click **"Schriftsatz importieren"**

---

## Tech stack

| Component | Technology |
|-----------|-----------|
| Web framework | Flask |
| AI runtime | Ollama (local LLM) |
| Database | SQLite |
| PDF parsing | pypdf |
| Terminal UI | rich |

---

## Security notes

- The application binds **only to `127.0.0.1`** — it is not accessible from other devices on your network
- The AI model runs **entirely on your computer** — no data is sent to any external server
- All documents stay in `daten/schriftsaetze.db` on your local disk
- Recommended: enable full-disk encryption (FileVault on macOS, BitLocker on Windows)

---

## Backup

Back up the file `daten/schriftsaetze.db` regularly — it contains all your documents.
Recommended: daily backup to an external drive or an encrypted cloud service.

---

## Troubleshooting

**Browser does not open automatically**
Navigate to `http://localhost:5000` manually.

**"Ollama nicht erreichbar" (Ollama not reachable)**
Start Ollama:
- macOS: open the Ollama app from the menu bar
- Windows: launch Ollama from the Start menu
- Linux: run `ollama serve` in a terminal

**Forgot your password?**
Re-run the setup wizard: `python einrichten.py`

**Where is the database?**
`daten/schriftsaetze.db` inside the project folder.

---

## License

This project is intended for private, in-office use. Review the code before deploying in any networked or multi-user environment.
