import sys
import xml.dom.minidom
import requests
from requests.auth import HTTPBasicAuth
from ncclient import manager

from commun import DELAI, PLAN_B, VERIFIER_TLS, executer, numero_etudiant, param, planb

HEADERS_RESTCONF = {
    "Accept": "application/yang-data+json",
    "Content-Type": "application/yang-data+json",
}


def nom_loopback():
    """Retourne le nom de la Loopback de l'étudiant (ex: Loopback107)."""
    return f"Loopback{100 + numero_etudiant()}"


def adresse_loopback():
    """Retourne l'adresse IP de la Loopback de l'étudiant (ex: 10.100.7.1)."""
    return f"10.100.{numero_etudiant()}.1"


def _auth():
    return HTTPBasicAuth(param("XE_USER"), param("XE_PASSWORD"))


def _base_url():
    return f"https://{param('XE_HOST')}/restconf/data"


def lire():
    """Affiche le nom du routeur et le tableau de ses interfaces (RESTCONF GET)."""
    if PLAN_B:
        hostname_data = planb("restconf_hostname.json")
        if_data = planb("restconf_interfaces.json")
    else:
        r_host = requests.get(
            f"{_base_url()}/Cisco-IOS-XE-native:native/hostname",
            auth=_auth(), headers=HEADERS_RESTCONF, verify=VERIFIER_TLS, timeout=DELAI
        )
        r_host.raise_for_status()
        hostname_data = r_host.json()

        r_if = requests.get(
            f"{_base_url()}/ietf-interfaces:interfaces",
            auth=_auth(), headers=HEADERS_RESTCONF, verify=VERIFIER_TLS, timeout=DELAI
        )
        r_if.raise_for_status()
        if_data = r_if.json()

    hostname = hostname_data.get("Cisco-IOS-XE-native:hostname", "Inconnu")
    print(f"Routeur : {hostname}")
    print(f"{'Interface':<20} {'Adresse':<28} {'Active':<10} Description")

    interfaces = if_data.get("ietf-interfaces:interfaces", {}).get("interface", [])
    for intf in interfaces:
        nom = intf.get("name", "")
        active = str(intf.get("enabled", False))
        desc = intf.get("description", "")
        ipv4 = intf.get("ietf-ip:ipv4", {}).get("address", [])
        if ipv4:
            ip = ipv4[0].get("ip", "")
            masque = ipv4[0].get("netmask", "")
            adresse = f"{ip}/{masque}"
        else:
            adresse = "N/A"
        print(f"{nom:<20} {adresse:<28} {active:<10} {desc}")


def creer():
    """Crée la Loopback de l'étudiant (RESTCONF PUT)."""
    nom = nom_loopback()
    ip = adresse_loopback()
    num = numero_etudiant()
    desc = f"Projet Atlas - etudiant E{num:02d}"

    if PLAN_B:
        print(f"{nom} : créée (mode Plan B)")
        return

    corps = {
        "ietf-interfaces:interface": {
            "name": nom,
            "description": desc,
            "type": "iana-if-type:softwareLoopback",
            "enabled": True,
            "ietf-ip:ipv4": {
                "address": [
                    {
                        "ip": ip,
                        "netmask": "255.255.255.255"
                    }
                ]
            }
        }
    }

    url = f"{_base_url()}/ietf-interfaces:interfaces/interface={nom}"
    r = requests.put(
        url, auth=_auth(), headers=HEADERS_RESTCONF, json=corps, verify=VERIFIER_TLS, timeout=DELAI
    )
    r.raise_for_status()
    if r.status_code == 201:
        print(f"{nom} : créée (HTTP 201)")
    elif r.status_code == 204:
        print(f"{nom} : mise à jour (HTTP 204)")
    else:
        print(f"{nom} : OK (HTTP {r.status_code})")


def verifier():
    """Relit les interfaces et confirme la présence et l'IP de la Loopback."""
    nom = nom_loopback()
    ip_attendue = adresse_loopback()

    if PLAN_B:
        print(f"Vérification : {nom} {ip_attendue}/255.255.255.255 (mode Plan B)")
        return

    url = f"{_base_url()}/ietf-interfaces:interfaces/interface={nom}"
    r = requests.get(
        url, auth=_auth(), headers=HEADERS_RESTCONF, verify=VERIFIER_TLS, timeout=DELAI
    )
    if r.status_code == 404:
        print(f"Vérification : {nom} absente (HTTP 404)")
        return
    r.raise_for_status()

    intf = r.json().get("ietf-interfaces:interface", {})
    desc = intf.get("description", "")
    ipv4 = intf.get("ietf-ip:ipv4", {}).get("address", [])
    adresse = f"{ipv4[0]['ip']}/{ipv4[0]['netmask']}" if ipv4 else "N/A"
    print(f"Vérification : {nom} {adresse} « {desc} »")


def netconf():
    """Lit la config de la Loopback via NETCONF (get-config filtré) en XML lisible."""
    nom = nom_loopback()

    if PLAN_B:
        print(planb("netconf_loopback.xml"))
        return

    filtre = f"""
    <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
        <interface>
            <name>{nom}</name>
        </interface>
    </interfaces>
    """
    with manager.connect(
        host=param("XE_HOST"),
        port=int(param("XE_NETCONF_PORT")),
        username=param("XE_USER"),
        password=param("XE_PASSWORD"),
        hostkey_verify=False,
        device_params={"name": "iosxe"},
        timeout=DELAI,
    ) as m:
        reponse = m.get_config(source="running", filter=("subtree", filtre))
        doc = xml.dom.minidom.parseString(reponse.data_xml)
        print(doc.toprettyxml(indent="  "))


def supprimer():
    """Supprime la Loopback (RESTCONF DELETE), sans erreur si déjà absente."""
    nom = nom_loopback()

    if PLAN_B:
        print(f"{nom} : supprimée (mode Plan B)")
        return

    url = f"{_base_url()}/ietf-interfaces:interfaces/interface={nom}"
    r = requests.delete(
        url, auth=_auth(), headers=HEADERS_RESTCONF, verify=VERIFIER_TLS, timeout=DELAI
    )
    if r.status_code == 404:
        print(f"{nom} : déjà absente (HTTP 404)")
    else:
        r.raise_for_status()
        print(f"{nom} : supprimée (HTTP {r.status_code})")


def principal():
    actions = {
        "lire": lire,
        "creer": creer,
        "verifier": verifier,
        "netconf": netconf,
        "supprimer": supprimer,
    }
    if len(sys.argv) < 2:
        # Sans argument : enchaîne les 4 premières actions
        for nom in ("lire", "creer", "verifier", "netconf"):
            actions[nom]()
            print()
    else:
        action = sys.argv[1].lower()
        if action not in actions:
            print(f"Action inconnue : {action}. Choix : {', '.join(actions)}")
            sys.exit(1)
        actions[action]()


if __name__ == "__main__":
    executer(principal)