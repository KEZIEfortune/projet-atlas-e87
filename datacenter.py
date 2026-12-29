import sys
import requests

from commun import DELAI, PLAN_B, VERIFIER_TLS, executer, numero_etudiant, param, planb


def nom_tenant():
    """Retourne le nom du tenant de l'étudiant (ex: Atlas-E07)."""
    return f"Atlas-E{numero_etudiant():02d}"


def _base_url():
    return f"https://{param('APIC_HOST')}"


def connexion():
    """Ouvre une session authentifiée auprès de l'APIC (cookie APIC-cookie)."""
    session = requests.Session()
    if PLAN_B:
        return session

    url = f"{_base_url()}/api/aaaLogin.json"
    corps = {
        "aaaUser": {
            "attributes": {
                "name": param("APIC_USER"),
                "pwd": param("APIC_PASSWORD"),
            }
        }
    }
    r = session.post(url, json=corps, verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return session


def lister_tenants(session):
    """Récupère et affiche la liste des tenants sur l'APIC."""
    if PLAN_B:
        data = planb("aci_tenants.json")
    else:
        url = f"{_base_url()}/api/class/fvTenant.json"
        r = session.get(url, verify=VERIFIER_TLS, timeout=DELAI)
        r.raise_for_status()
        data = r.json()

    noms = [
        item["fvTenant"]["attributes"]["name"]
        for item in data.get("imdata", [])
        if "fvTenant" in item
    ]
    apercu = ", ".join(noms[:3]) + (", ..." if len(noms) > 3 else "")
    print(f"{len(noms)} tenants sur l'APIC : {apercu}")
    return noms


def modele_tenant():
    """Construit le dictionnaire JSON complet du tenant Atlas-Exx."""
    num = numero_etudiant()
    tenant = nom_tenant()
    subnet = f"10.1{num:02d}.1.1/24"

    return {
        "fvTenant": {
            "attributes": {
                "name": tenant,
                "descr": f"Projet Atlas - etudiant E{num:02d}",
            },
            "children": [
                {
                    "fvCtx": {
                        "attributes": {
                            "name": "vrf-prod",
                        }
                    }
                },
                {
                    "fvBD": {
                        "attributes": {
                            "name": "bd-boutique",
                        },
                        "children": [
                            {
                                "fvRsCtx": {
                                    "attributes": {
                                        "tnFvCtxName": "vrf-prod",
                                    }
                                }
                            },
                            {
                                "fvSubnet": {
                                    "attributes": {
                                        "ip": subnet,
                                        "scope": "public",
                                    }
                                }
                            },
                        ],
                    }
                },
                {
                    "vzFilter": {
                        "attributes": {
                            "name": "postgresql",
                        },
                        "children": [
                            {
                                "vzEntry": {
                                    "attributes": {
                                        "name": "tcp-5432",
                                        "etherT": "ip",
                                        "prot": "tcp",
                                        "dFromPort": "5432",
                                        "dToPort": "5432",
                                    }
                                }
                            }
                        ],
                    }
                },
                {
                    "vzBrCP": {
                        "attributes": {
                            "name": "web-vers-db",
                        },
                        "children": [
                            {
                                "vzSubj": {
                                    "attributes": {
                                        "name": "subj-pg",
                                    },
                                    "children": [
                                        {
                                            "vzRsSubjFiltAtt": {
                                                "attributes": {
                                                    "tnVzFilterName": "postgresql",
                                                }
                                            }
                                        }
                                    ],
                                }
                            }
                        ],
                    }
                },
                {
                    "fvAp": {
                        "attributes": {
                            "name": "boutique",
                        },
                        "children": [
                            {
                                "fvAEPg": {
                                    "attributes": {
                                        "name": "web",
                                    },
                                    "children": [
                                        {
                                            "fvRsBd": {
                                                "attributes": {
                                                    "tnFvBDName": "bd-boutique",
                                                }
                                            }
                                        },
                                        {
                                            "fvRsCons": {
                                                "attributes": {
                                                    "tnVzBrCPName": "web-vers-db",
                                                }
                                            }
                                        },
                                    ],
                                }
                            },
                            {
                                "fvAEPg": {
                                    "attributes": {
                                        "name": "db",
                                    },
                                    "children": [
                                        {
                                            "fvRsBd": {
                                                "attributes": {
                                                    "tnFvBDName": "bd-boutique",
                                                }
                                            }
                                        },
                                        {
                                            "fvRsProv": {
                                                "attributes": {
                                                    "tnVzBrCPName": "web-vers-db",
                                                }
                                            }
                                        },
                                    ],
                                }
                            },
                        ],
                    }
                },
            ],
        }
    }


def deployer(session):
    """Déploie le tenant complet en un seul POST sur /api/mo/uni.json."""
    tenant = nom_tenant()
    if PLAN_B:
        print(f"{tenant} : déployé (mode Plan B)")
        return

    url = f"{_base_url()}/api/mo/uni.json"
    r = session.post(url, json=modele_tenant(), verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    print(f"{tenant} : déployé (HTTP {r.status_code})")


def verifier(session):
    """Relit le contenu du tenant et affiche chaque objet trouvé."""
    tenant = nom_tenant()
    if PLAN_B:
        data = planb("aci_tenant_contenu.json")
    else:
        url = (
            f"{_base_url()}/api/mo/uni/tn-{tenant}.json"
            "?query-target=subtree&target-subtree-class=fvCtx,fvBD,fvAEPg,vzBrCP"
        )
        r = session.get(url, verify=VERIFIER_TLS, timeout=DELAI)
        r.raise_for_status()
        data = r.json()

    libelles = {
        "fvAEPg": "EPG",
        "fvBD": "Bridge domain",
        "fvCtx": "VRF",
        "vzBrCP": "Contrat",
    }
    for item in data.get("imdata", []):
        for classe, contenu in item.items():
            nom = contenu.get("attributes", {}).get("name", "?")
            label = libelles.get(classe, classe)
            print(f"  {label:<14} {nom}")


def supprimer(session):
    """Supprime le tenant Atlas-Exx."""
    tenant = nom_tenant()
    if PLAN_B:
        print(f"{tenant} : supprimé (mode Plan B)")
        return

    url = f"{_base_url()}/api/mo/uni/tn-{tenant}.json"
    r = session.delete(url, verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    print(f"{tenant} : supprimé (HTTP {r.status_code})")


def principal():
    actions = {
        "lister": lister_tenants,
        "deployer": deployer,
        "verifier": verifier,
        "supprimer": supprimer,
    }
    session = connexion()
    if len(sys.argv) < 2:
        for nom in ("lister", "deployer", "verifier"):
            actions[nom](session)
    else:
        action = sys.argv[1].lower()
        if action not in actions:
            print(f"Action inconnue : {action}. Choix : {', '.join(actions)}")
            sys.exit(1)
        actions[action](session)


if __name__ == "__main__":
    executer(principal)