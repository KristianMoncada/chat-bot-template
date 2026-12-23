"""Reusable pieces that every Monca Solutions agent template can import.

- config.py       -> loads a client's YAML config file
- Gemini_agent.py -> talks to Gemini and runs the tool loop
- leads.py        -> saves leads to a file and (optionally) sends them to a webhook
- rate_limit.py   -> stops one visitor from spamming the bot (and the client's bill)
"""
