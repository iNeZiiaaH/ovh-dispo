#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

OFFRES = {
    "vps-2027-model2": "VPS-2",
    "vps-2027-model3": "VPS-3",
    "vps-2027-model4": "VPS-4",
}
PREFIXE_DATACENTERS = "eu-"
NTFY = "https://ntfy.sh/" + os.environ.get("NTFY_SUJET", "vps-ovh-523ee8bfa5ed3349")
ETAT = Path(__file__).with_name("etat.json")
API = "https://eu.api.ovh.com/v1/vps/order/rule/datacenter?ovhSubsidiary=FR&planCode={}"


def disponibles():
    trouves = set()
    for code, nom in OFFRES.items():
        with urllib.request.urlopen(API.format(code), timeout=20) as reponse:
            donnees = json.load(reponse)
        for dc in donnees.get("datacenters", []):
            if dc["code"].startswith(PREFIXE_DATACENTERS) and dc.get("linuxStatus") == "available":
                trouves.add(f"{nom} Linux à {dc['datacenter']}")
    return trouves


def notifier(texte):
    if sys.platform == "darwin":
        script = f'display notification {json.dumps(texte, ensure_ascii=False)} with title "VPS OVH disponible" sound name "Glass"'
        subprocess.run(["osascript", "-e", script], check=False)
    requete = urllib.request.Request(NTFY, data=texte.encode(), headers={"Title": "VPS OVH disponible", "Tags": "rocket"})
    try:
        urllib.request.urlopen(requete, timeout=20)
    except Exception as erreur:
        print(f"Envoi au téléphone impossible : {erreur}", file=sys.stderr)


def main():
    try:
        actuels = disponibles()
    except Exception as erreur:
        print(f"Vérification impossible : {erreur}", file=sys.stderr)
        return 1
    precedents = set(json.loads(ETAT.read_text())) if ETAT.exists() else set()
    nouveaux = sorted(actuels - precedents)
    if nouveaux:
        notifier(", ".join(nouveaux))
    ETAT.write_text(json.dumps(sorted(actuels), ensure_ascii=False))
    print("Disponibles :", ", ".join(sorted(actuels)) or "aucun")
    return 0


if __name__ == "__main__":
    sys.exit(main())
