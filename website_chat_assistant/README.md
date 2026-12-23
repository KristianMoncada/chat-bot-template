# Website Chat Assistant

A chat bubble for a local business's website. It answers questions (hours, prices, services, parking...), sends visitors the booking link, and saves leads when someone wants a call back. It's powered by **Gemini** (`google-genai`), and each client's details live in one config file, so setting up a new client means editing that file, not the code.

## How it works (the big picture)

```
Visitor types in the chat bubble (widget.js, on the client's website)
        │  POST /chat
        ▼
Your server (app.py, FastAPI, running on Railway)
        │  sends: system prompt + conversation + list of tools
        ▼
Gemini (Google AI Studio API, using GEMINI_API_KEY)
        │  "I need to call search_faqs('insurance')"
        ▼
Your server runs the tool (tools.py) and sends the result back to Gemini
        │  ...repeat until Gemini has an answer...
        ▼
Reply shows up in the chat bubble
```

That back-and-forth between Gemini and your tools is what makes it an **agent** rather than a plain chatbot: Gemini decides which tool to use, and your code does the work. The `google-genai` SDK's **Automatic Function Calling** handles that loop for you.

## What each file does

| File | What it is | Edit it per client? |
|---|---|---|
| `client_config.yaml` | The business's name, hours, FAQs, booking link, assistant name, colors and allowed websites. | **Yes, this is the only one** |
| `prompts.py` | Builds the system prompt (the assistant's job description) from the config. | No |
| `tools.py` | The 4 tools Gemini can use: `search_faqs`, `get_business_info`, `get_booking_link`, `capture_lead`. | No (unless adding a tool) |
| `app.py` | The web server. Receives chat messages, remembers each conversation, calls Gemini, returns the reply. | No |
| `static/widget.js` | The chat bubble. A client's website loads it with one `<script>` line. | No |
| `static/demo.html` | A test page with the bubble on it, at `http://localhost:8000`. | No |
| `.env.example` | A list of the secret settings you need. Copy it to `.env` locally (or add them to Railway Variables). | Copy per client |
| `../requirements.txt` | The Python libraries to install (kept at the **repo root** for Railway auto-detection). | No |

Shared pieces that other templates will reuse live in `../shared/`:

| File | What it is |
|---|---|
| `shared/gemini_agent.py` | Talks to Gemini with automatic function calling. Picks the model and returns the updated conversation history. |
| `shared/config.py` | Loads a client's YAML config and validates required fields. |
| `shared/leads.py` | Saves leads to `data/leads.jsonl` and, optionally, sends them to a webhook. |
| `shared/rate_limit.py` | Stops one visitor from spamming messages (and running up API usage). |

### A few words you'll see

- **API key**: a secret key from Google AI Studio (`aistudio.google.com`) that lets your code call Gemini. It goes in `.env` locally (or Railway's **Variables** tab), never in the code and never on GitHub.
- **System prompt**: the instructions Gemini reads before every conversation.
- **Tool**: a plain typed Python function Gemini can call automatically. The function signature and docstring tell Gemini what it does, so keep docstrings clear.
- **Endpoint**: a URL your server answers, like `/chat`, `/config`, `/widget.js`, and `/health`.
- **CORS**: browser security that controls which websites may call your server. That's what `allowed_origins` in `client_config.yaml` is for.
- **Webhook**: a URL that accepts JSON data. n8n, Zapier, Make, Slack, or Google Sheets can give you one so leads land somewhere useful.

## Run it locally

You need **Python 3.12 or newer** from [python.org](https://www.python.org/downloads/).

Open your terminal in the **repo root** (the folder containing `requirements.txt`, `shared/`, and `website_chat_assistant/`):

### macOS / Linux
```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your local .env from the example
cp website_chat_assistant/.env.example website_chat_assistant/.env
```

### Windows (PowerShell)
```powershell
# 1. Create and activate a virtual environment
py -m venv .venv
.venv\Scripts\Activate.ps1
# If Windows blocks activation, run once:
# Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your local .env from the example
copy website_chat_assistant\.env.example website_chat_assistant\.env
notepad website_chat_assistant\.env
```

In `website_chat_assistant/.env`, replace `your-gemini-api-key-here` with a real API key from [Google AI Studio](https://aistudio.google.com/) (**Get API key → Create API key**). For demos/testing, you can use a free-tier key; for a paying client, use a key tied to their (or your agency's) paid Gemini project.

```bash
# 4. Start the server (from the repo root)
uvicorn website_chat_assistant.app:app --reload --reload-dir website_chat_assistant --reload-dir shared
```

Open **http://localhost:8000** and click the chat bubble in the bottom-right corner. Stop the server with **Ctrl + C**.

Leads you capture while testing show up in `data/leads.jsonl`.

**Common problems**
- `ModuleNotFoundError: No module named 'shared'`: you ran `uvicorn` from inside `website_chat_assistant/`. `cd` back to the repo root.
- Bot replies `"The assistant isn't set up yet"`: `GEMINI_API_KEY` is missing or invalid in `.env` / Railway Variables.
- `'uvicorn' is not recognized`: the virtual environment isn't activated. Re-run step 1.

## Set up a new client

1. Create a new private repo from this template (e.g., `<client-name>-website-chat-assistant`).
2. Edit `website_chat_assistant/client_config.yaml` with their business info, hours, FAQs, booking link, assistant name, and `brand_color`.
   - Wrap text values in double quotes `""` (especially anything containing a colon `: `) and keep 2-space YAML indentation consistent.
3. Add the client's website URLs (e.g., their Vercel URL and custom domain) to `allowed_origins`.
4. Set `GEMINI_API_KEY` and `CLIENT_CONFIG` in `.env` (for local testing) or Railway Variables (for production).
5. Test locally, then deploy.

## Deploy to Railway

Railway runs your FastAPI server on the internet so live websites can reach it.

1. Push the client's chatbot repo to GitHub (keep it **private** and confirm `.env` and `data/` are not committed).
2. At [railway.com](https://railway.com), click **New Project → Deploy from GitHub repo** and pick the repo. Railway detects `requirements.txt` at the root and installs Python automatically.
3. Open the new service → **Variables**, and add:
   - `GEMINI_API_KEY` = Google AI Studio API key
   - `AGENT_MODEL` = `gemini-3.5-flash-lite`
   - `CLIENT_CONFIG` = `website_chat_assistant/client_config.yaml`
   - `LEAD_WEBHOOK_URL` = optional, but recommended (see below)
4. Go to **Settings → Deploy**:
   - **Custom Start Command**:
     ```bash
     uvicorn website_chat_assistant.app:app --host 0.0.0.0 --port $PORT
     ```
   - **Healthcheck Path**: `/health`
5. Under **Settings → Networking**, click **Generate Domain**. You'll get a URL like `https://something.up.railway.app`. Verify `/health`, `/config`, and `/widget.js` in your browser.
6. Confirm the client's live website URL is in `allowed_origins` inside `client_config.yaml`.
7. Embed the widget on the client's website:
   - **Plain HTML** (right before `</body>`):
     ```html
     <script src="[https://something.up.railway.app/widget.js](https://something.up.railway.app/widget.js)" defer></script>
     ```
   - **Next.js (App Router — `app/layout.tsx`)**:
     ```tsx
     import Script from "next/script";

     // Inside your existing RootLayout <body>, right after {children}:
     <Script id="monca-chat-widget" src="[https://something.up.railway.app/widget.js](https://something.up.railway.app/widget.js)" strategy="afterInteractive"/>
     ```

**About leads on Railway:** Railway resets its filesystem on every redeploy, so `data/leads.jsonl` is only temporary there. Set `LEAD_WEBHOOK_URL` to an n8n, Zapier, or Make webhook URL to forward each lead to the client's email, CRM, Slack, or Google Sheet. (Or attach a Railway Volume and set `DATA_DIR` to its mount path.)

## Settings you can change

| Variable (in `.env` / Railway) | Default | What it does |
|---|---|---|
| `GEMINI_API_KEY` | required | The Google AI Studio API key for Gemini. |
| `CLIENT_CONFIG` | `website_chat_assistant/client_config.yaml` | Which client YAML config to load. |
| `AGENT_MODEL` | `gemini-3.5-flash-lite` | Which Gemini model answers chat messages. |
| `AGENT_MAX_TOOL_CALLS` | `8` | Max automatic tool calls Gemini can make in a single turn. |
| `LEAD_WEBHOOK_URL` | none | Webhook URL where captured leads are POSTed as JSON. |
| `RATE_LIMIT_PER_5_MIN` | `20` | Max messages per visitor IP every 5 minutes. |
| `DATA_DIR` | `data` | Folder for local `leads.jsonl` storage. |

## Good to know

- **Conversations are kept in memory**, so they reset when the server restarts. That's normal for website chat.
- **Safety & cost control:** the `/chat` endpoint is public, so there's a 1,000-character message limit, a per-IP rate limit, and a 30-turn cap per chat. For paying clients, use a dedicated Google AI Studio project with billing alerts enabled.
- **Error handling:** `app.py` catches Gemini API errors (`401`/`403` auth errors and `429` rate-limit errors) and returns clean `503` messages to the widget instead of exposing raw stack traces.
- **Adding a tool:** write a new typed Python function inside `make_tools()` in `tools.py` with a clear docstring (describing what it does and its `Args:`), then add it to the returned list at the bottom. Gemini will automatically pick it up via automatic function calling.