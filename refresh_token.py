"""Pratęsia Instagram ilgalaikį tokeną dar 60 dienų.

Tokenas galioja 60 dienų. GitHub Actions šį skriptą paleidžia kartą per savaitę.
Jei Instagram grąžina naują tokeną ir nurodytas GH_PAT, workflow pats atnaujina
GitHub Secret IG_ACCESS_TOKEN. Kitu atveju naują tokeną reikia įklijuoti ranka.
"""

import os
import sys

import requests

token = os.environ["IG_ACCESS_TOKEN"]
if token.startswith("EAA"):
    # Facebook (Unified login) tokeno taip pratęsti negalima – jį reikia sugeneruoti iš naujo Meta puslapyje.
    print("EAA tokenas: automatinis pratęsimas nepalaikomas, praleidžiama.")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write("changed=false\n")
    sys.exit(0)
r = requests.get("https://graph.instagram.com/refresh_access_token",
                 params={"grant_type": "ig_refresh_token", "access_token": token}, timeout=30)
data = r.json()
if r.status_code >= 400 or "access_token" not in data:
    print("Nepavyko pratęsti tokeno:", data)
    sys.exit(1)

days = int(data.get("expires_in", 0)) // 86400
print(f"Tokenas pratęstas, galios dar ~{days} d.")
out = os.environ.get("GITHUB_OUTPUT")
if out:
    with open(out, "a") as f:
        f.write(f"changed={'true' if data['access_token'] != token else 'false'}\n")
    # naują tokeną perduodame per failą, kad jis nepatektų į logus
    with open(".new_token", "w") as f:
        f.write(data["access_token"])
