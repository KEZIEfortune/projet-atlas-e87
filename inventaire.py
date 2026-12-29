import csv
import requests
from commun import DELAI, PLAN_B, VERIFIER_TLS, executer, param, planb


def jeton():
    """Demande un jeton d'authentification à Catalyst Center."""
    if PLAN_B:
        return planb("dnac_token.json")["Token"]

    r = requests.post(
        f"{param('DNAC_URL')}/dna/system/api/v1/auth/token",
        auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    r.raise_for_status()
    return r.json()["Token"]


def lire(chemin, token, fichier_planb):
    """Envoie un GET avec X-Auth-Token et renvoie la liste contenue dans response."""
    if PLAN_B:
        return planb(fichier_planb)["response"]

    r = requests.get(
        f"{param('DNAC_URL')}{chemin}",
        headers={"X-Auth-Token": token},
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    r.raise_for_status()
    return r.json()["response"]


def equipements(token):
    """Appelle lire() sur l'endpoint des équipements réseau."""
    return lire(
        "/dna/intent/api/v1/network-device",
        token,
        "dnac_network_device.json",
    )


def principal():
    token = jeton()
    liste = equipements(token)

    print(f"{'Nom':<20} {'Adresse IP':<15} {'Modèle':<18} {'Version':<12} {'État'}")
    for eq in liste:
        nom = eq.get("hostname") or "N/A"
        ip = eq.get("managementIpAddress") or "N/A"
        modele = eq.get("platformId") or eq.get("type") or "N/A"
        version = eq.get("softwareVersion") or "N/A"
        etat = eq.get("reachabilityStatus") or "N/A"
        print(f"{nom:<20} {ip:<15} {modele:<18} {version:<12} {etat}")

    with open("inventaire.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Nom", "Adresse IP", "Modèle", "Version", "État"])
        for eq in liste:
            writer.writerow([
                eq.get("hostname") or "N/A",
                eq.get("managementIpAddress") or "N/A",
                eq.get("platformId") or eq.get("type") or "N/A",
                eq.get("softwareVersion") or "N/A",
                eq.get("reachabilityStatus") or "N/A",
            ])

    print(f"\n{len(liste)} équipements · fichier : inventaire.csv")


if __name__ == "__main__":
    executer(principal)