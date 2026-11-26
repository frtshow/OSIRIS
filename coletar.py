"""Coleta a guild Have Season (AmonOT) e atualiza data.json.
Rodado automaticamente pelo GitHub Actions a cada 30 minutos."""
import json, os, re, sys
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

URL, GUILD, ARQ = "https://amonot.online/guilds", "Have Season", "data.json"
CARGOS = {"The Leader": "Líder", "Vice-Leader": "Vice", "Member": ""}
VOC = re.compile(r"Druid|Knight|Paladin|Sorcerer|Monk")


def coletar():
    r = requests.get(URL, params={"name": GUILD}, timeout=30,
                     headers={"User-Agent": "painel-guild/1.0"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    membros = []
    for tr in soup.find_all("tr"):
        link = tr.find("a", href=re.compile(r"characters\?name="))
        if not link:
            continue
        cols = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
        nums = [c for c in cols if c.isdigit()]
        if len(nums) < 2:
            continue
        cab = tr.find_previous(string=re.compile(r"^\s*(The Leader|Vice-Leader|Member)\s*\(\d+\)"))
        cargo = ""
        if cab:
            cargo = CARGOS.get(re.sub(r"\s*\(\d+\)\s*$", "", cab.strip()), "")
        membros.append(dict(
            nome=link.get_text(strip=True), level=int(nums[0]), resets=int(nums[1]),
            vocacao=next((c for c in cols if VOC.search(c)), ""),
            online=any(c.lower() == "online" for c in cols), cargo=cargo))
    return membros


if __name__ == "__main__":
    membros = coletar()
    if not membros:
        sys.exit("Nenhum membro encontrado: data.json não foi alterado.")
    antigo = json.load(open(ARQ, encoding="utf-8")) if os.path.exists(ARQ) else {}
    hist = antigo.get("historico", {})
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for m in membros:
        h = hist.setdefault(m["nome"], [])
        if not h or h[-1][1] != m["resets"]:
            h.append([ts, m["resets"]])
    json.dump(dict(atualizado=ts, membros=membros, historico=hist),
              open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(membros)} membros salvos")
