"""Load a client's config file.

Every client gets their own YAML file (business name, hours, FAQs, booking link...).
The code never changes between clients, only this file does.

YAML is just a readable way to write settings. Example:

    business:
      name: Bright Smile Dental
      phone: "(555) 123-4567"
"""

from pathlib import Path

import yaml


def load_config(path: str | Path) -> dict:
    """Read a YAML file and return it as a Python dictionary."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Client config not found at {path}. "
            "Set CLIENT_CONFIG in your .env file to the right path."
        )
    with path.open(encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}

    # Fail early with a clear message if the most important fields are missing.
    if not config.get("business", {}).get("name"):
        raise ValueError(f"{path} must have business.name filled in.")
    return config
