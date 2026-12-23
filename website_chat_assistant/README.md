# Website Chat Assistant

A chat bubble for a local business's website. It answers questions (hours, prices, insurance, parking...), sends people the booking link, and saves leads when someone wants a call back. It's powered by Claude, and each client's details live in one config file, so setting up a new client means editing that file, not the code.

## How it works (the big picture)

```
Visitor types in the chat bubble (widget.js, on the client's website)
        │  POST /chat
        ▼
Your server (app.py, FastAPI, running on Railway)
        │  sends: system prompt + conversation + list of tools
        ▼
Claude (Anthropic API, billed to the client's own API key)
        │  "I need to call search_faqs('insurance')"
        ▼
Your server runs the tool (tools.py) and sends the result back to Claude
        │  ...repeat until Claude has an answer...
        ▼
Reply shows up in the chat bubble
```

That back-and-forth between Claude and your tools is what makes it an **agent** rather than a plain chatbot: Claude decides which tool to use, and your code does the work. The Anthropic SDK's **Tool Runner** handles that loop for you.

## What each file does

| File | What it is | Edit it per client? |
|---|---|---|
| `client_config.yaml` | The business's name, hours, FAQs, booking link, assistant name, colors and allowed websites. | **Yes, this is the only one** |
| `prompts.py` | Builds the system prompt (the assistant's job description) from the config. | No |
| `tools.py` | The 4 tools Claude can use: `search_faqs`, `get_business_info`, `get_booking_link`, `capture_lead`. | No (unless adding a tool) |
| `app.py` | The web server. Receives chat messages, remembers each conversation, calls Claude, returns the reply. | No |
| `static/widget.js` | The chat bubble. A client's website loads it with one `<script>` line. | No |
| `static/demo.html` | A test page with the bubble on it, at `http://localhost:8000`. | No |
| `.env.example` | A list of the secret settings you need. Copy it to `.env` and fill it in. | Copy per client |
| `requirements.txt` | The Python libraries to install. | No |

Shared pieces that other templates will reuse live in `../shared/`:

| File | What it is |
|---|---|
| `shared/claude_agent.py` | Talks to Claude with the Tool Runner. Picks the model, keeps the full conversation history. |
| `shared/config.py` | Loads a client's YAML config and checks it. |
| `shared/leads.py` | Saves leads to `data/leads.jsonl` and, optionally, sends them to a webhook. |
| `shared/rate_limit.py` | Stops one visitor from spamming messages (each message costs the client a little). |

### A few words you'll see

- **API key**: a password that lets your code use Claude. It goes in `.env` (or Railway's Variables), never in the code and never on GitHub.
- **System prompt**: the instructions Claude reads before every conversation.
- **Tool**: a Python function Claude can ask you to run. The docstring of each function is how Claude learns what it does, so keep docstrings clear.
- **Endpoint**: a URL your server answers, like `/chat`.
- **CORS**: browser security that controls which websites may call your server. That's what `allowed_origins` in the config is for.
- **Webhook**: a URL that accepts data. Zapier, Make, Slack or Google Sheets can give you one so leads land somewhere useful.

## Run it on your Windows PC

You need **Python 3.12 or newer** from [python.org](https://www.python.org/downloads/). During install, tick **"Add python.exe to PATH"**.

Open **PowerShell** and go to the repo folder (the one with `shared` and `website_chat_assistant` in it):

```powershell
cd C:\path\to\agent-templates

# 1. Make a virtual environment (a private box for this project's libraries)
py -m venv .venv

# 2. Turn it on. You'll see (.venv) at the start of the line.
.venv\Scripts\Activate.ps1
#    If Windows blocks it, run this once, then try again:
#    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 3. Install the libraries
pip install -r requirements.txt

# 4. Create your .env from the example
copy website_chat_assistant\.env.example website_chat_assistant\.env
notepad website_chat_assistant\.env
```

In Notepad, replace `sk-ant-your-key-here` with a real API key and save. To get one: sign in at [platform.claude.com](https://platform.claude.com) (the Claude Console, separate from your claude.ai login), add a little credit under Billing, then create a key under API keys. For testing, use your own key. For a real client, use **their** key.

```powershell
# 5. Start the server (from the repo root, not inside website_chat_assistant)
uvicorn website_chat_assistant.app:app --reload
```

Open **http://localhost:8000** and click the bubble in the corner. `--reload` restarts the server every time you save a file. Stop it with **Ctrl + C**.

Leads you capture while testing show up in `data\leads.jsonl`.

**Common problems**
- `ModuleNotFoundError: No module named 'shared'`: you ran uvicorn from the wrong folder. `cd` to the repo root.
- Bot replies "The assistant isn't set up yet": the API key is missing or wrong in `.env`.
- `'uvicorn' is not recognized`: the virtual environment isn't on. Run step 2 again.

## Set up a new client

1. Copy `client_config.yaml` to something like `clients/joes-plumbing.yaml` (or just edit it in the client's own copy of the repo).
2. Fill in their business info, hours, FAQs (the more the better), booking link, assistant name and brand color.
3. Put the client's website address in `allowed_origins`, for example `https://joesplumbing.com` and `https://www.joesplumbing.com`.
4. Set `CLIENT_CONFIG` to that file's path, and `ANTHROPIC_API_KEY` to the client's own key.
5. Test locally, then deploy.

## Deploy to Railway

Railway runs your server on the internet so real websites can reach it.

1. Push this repo to GitHub (it's private, which is good).
2. At [railway.com](https://railway.com), click **New Project → Deploy from GitHub repo** and pick the repo. Railway sees `requirements.txt` and installs Python for you.
3. Open the new service, then **Variables**, and add:
   - `ANTHROPIC_API_KEY` = the client's key
   - `CLIENT_CONFIG` = `website_chat_assistant/client_config.yaml` (or the client's file)
   - `LEAD_WEBHOOK_URL` = optional, but recommended (see below)
4. Go to **Settings**, find **Custom Start Command**, and enter:
   ```
   uvicorn website_chat_assistant.app:app --host 0.0.0.0 --port $PORT
   ```
   Optionally set the **Healthcheck Path** to `/health`.
5. Under **Settings → Networking**, click **Generate Domain**. You get a URL like `https://something.up.railway.app`. Open it to see the demo page.
6. Add the client's website to `allowed_origins` in the config, push, and Railway redeploys on its own.
7. On the client's website, paste this right before `</body>`:
   ```html
   <script src="https://something.up.railway.app/widget.js" defer></script>
   ```

**About leads on Railway:** Railway wipes its disk on every deploy, so `data/leads.jsonl` won't last there. Set `LEAD_WEBHOOK_URL` to a Zapier or Make "Catch Hook" URL and send each lead to the client's email, a Google Sheet or Slack. (Or attach a Railway Volume and set `DATA_DIR` to its mount path.)

## Settings you can change

| Variable (in `.env` / Railway) | Default | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | required | The client's Claude key. |
| `CLIENT_CONFIG` | `website_chat_assistant/client_config.yaml` | Which client config to load. |
| `AGENT_MODEL` | `claude-opus-5-5` | Which Claude model answers. `claude-haiku-5-5` costs far less per message (about 1/40th) and is often good enough for FAQ-style chat; try both on a client's real questions. |
| `AGENT_EFFORT` | `low` | How hard Claude thinks before replying. `low` is fast and fine for chat. |
| `LEAD_WEBHOOK_URL` | none | Where to send each new lead. |
| `RATE_LIMIT_PER_5_MIN` | `20` | Max messages per visitor every 5 minutes. |
| `DATA_DIR` | `data` | Folder for `leads.jsonl`. |

## Good to know

- **Conversations are kept in memory**, so they reset when the server restarts. That's normal for website chat.
- **Safety:** the endpoint is public, so there's a message length limit (1,000 characters), a per-visitor rate limit, and a 30-message cap per chat. Also set a monthly **spend limit** in the client's Claude Console so a surprise can't run up their bill.
- **If Claude declines a message** for safety reasons, the code turns on Anthropic's automatic fallback so another model answers instead of the chat failing.
- **Adding a tool:** write a new function inside `make_tools()` in `tools.py`, decorate it with `@beta_tool`, give it a clear docstring, and add it to the list at the bottom. Claude will start using it.
