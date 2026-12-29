from datetime import datetime
from commun import executer
from inventaire import equipements, jeton, lire

# Seuil minimal de santé réseau (à modifier à 100 pour la preuve du Niveau 2)
SEUIL_SANTE = 80


def sante_reseau(token):
    """Récupère le score global et le nombre d'équipements en bonne/mauvaise santé."""
    donnees = lire("/dna/intent/api/v1/network-health", token, "dnac_network_health.json")
    if not donnees:
        return {"score": -1, "bons": 0, "mauvais": 0, "total": 0}
    bloc = donnees[0]
    return {
        "score": bloc.get("healthScore", -1),
        "bons": bloc.get("goodCount", 0),
        "mauvais": bloc.get("badCount", 0),
        "total": bloc.get("totalCount", 0),
    }


def sante_clients(token):
    """Récupère le nombre et le score des clients par catégorie (ALL, WIRED, WIRELESS)."""
    donnees = lire("/dna/intent/api/v1/client-health", token, "dnac_client_health.json")
    clients = {}
    if not donnees:
        return clients
    for detail in donnees[0].get("scoreDetail", []):
        categorie = detail.get("scoreCategory", {}).get("value", "INCONNU")
        clients[categorie] = {
            "nombre": detail.get("clientCount", 0),
            "score": detail.get("scoreValue", -1),
        }
    return clients


def incidents_ouverts(token):
    """Récupère les incidents et les trie par priorité (P1 à P4)."""
    donnees = lire("/dna/intent/api/v1/issues", token, "dnac_issues.json")
    return sorted(donnees, key=lambda i: i.get("priority", "P9"))


def generer_rapport():
    token = jeton()

    # Collecte des 4 sources de données
    liste_equipements = equipements(token)
    reseau = sante_reseau(token)
    clients = sante_clients(token)
    incidents = incidents_ouverts(token)

    # Analyse des alertes (3 cas demandés)
    alertes = []

    if reseau["score"] <SEUIL_SANTE:
        alertes.append(f"Santé du réseau à {reseau['score']}, sous le seuil de {SEUIL_SANTE}")

    injoignables = [
        eq.get("hostname", "?")
        for eq in liste_equipements
        if eq.get("reachabilityStatus") != "Reachable"
    ]
    if injoignables:
        alertes.append(f"Équipements injoignables : {', '.join(injoignables)}")

    critiques = [i for i in incidents if i.get("priority") in ("P1", "P2")]
    if critiques:
        alertes.append(f"{len(critiques)} incident(s) actif(s) de priorité P1 ou P2")

    # Construction du rapport Markdown
    date_heure = datetime.now().strftime("%d/%m/%Y %H:%M")
    lignes = [
        f"# État du campus Atlas · {date_heure}",
        "",
        "## Alertes",
    ]

    if alertes:
        for alerte in alertes:
            lignes.append(f"- {alerte}")
    else:
        lignes.append("- Aucune alerte active.")

    # Section Équipements
    lignes.extend([
        "",
        "## Équipements",
        f"- Score global du réseau : **{reseau['score']}**",
        f"- En bonne santé : {reseau['bons']} / {reseau['total']} (mauvaise santé : {reseau['mauvais']})",
        "",
        "| Nom | Adresse IP | Modèle | État |",
        "| :--- | :--- | :--- | :--- |",
    ])
    for eq in liste_equipements:
        lignes.append(
            f"| {eq.get('hostname', '')} | {eq.get('managementIpAddress', '')} "
            f"| {eq.get('type', eq.get('platformId', ''))} | {eq.get('reachabilityStatus', '')} |"
        )

    # Section Clients
    lignes.extend([
        "",
        "## Clients",
        "| Catégorie | Nombre | Score |",
        "| :--- | :--- | :--- |",
    ])
    for cat in ("ALL", "WIRED", "WIRELESS"):
        if cat in clients:
            score = clients[cat]["score"]
            score_txt = "Aucun client" if score == -1 else str(score)
            lignes.append(f"| {cat} | {clients[cat]['nombre']} | {score_txt} |")

    # Section Incidents ouverts
    lignes.extend([
        "",
        "## Incidents ouverts",
    ])
    if incidents:
        lignes.extend([
            "| Priorité | Nom / Titre | État |",
            "| :--- | :--- | :--- |",
        ])
        for inc in incidents:
            lignes.append(
                f"| {inc.get('priority', '')} | {inc.get('name', inc.get('issueName', ''))} "
                f"| {inc.get('status', '')} |"
            )
    else:
        lignes.append("- Aucun incident ouvert.")

    contenu = "\n".join(lignes) + "\n"
    with open("rapport_sante.md", "w", encoding="utf-8") as f:
        f.write(contenu)

    print(contenu)
    print("Rapport généré : rapport_sante.md")


if __name__ == "__main__":
    executer(generer_rapport)