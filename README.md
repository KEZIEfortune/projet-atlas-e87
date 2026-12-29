# Projet Atlas – Outil d'orchestration (`atlas.py`)

Outil CLI NetOps pour l'étudiant **E87** (`Loopback187`, tenant `Atlas-E87`) réunissant les niveaux 1 à 5 (Catalyst Center, IOS XE RESTCONF/NETCONF, Cisco ACI) avec prise en charge du mode Plan B.

## Installation

```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuration (`.env`)

1. Copier `.env.exemple` vers `.env` (jamais versionné dans Git).
2. Renseigner les identifiants des sandboxes et `ETUDIANT=E87`.
3. Pour activer le secours hors ligne : `PLAN_B=1` dans `.env`.

## Commandes

```bash
python atlas.py -h
python atlas.py inventaire
python atlas.py sante
python atlas.py etat
python atlas.py deployer
python atlas.py nettoyer
```


## Journal des incidents et passage en mode Plan B

- **Date de l'incident** : `2026-12-29`
- **Étudiant** : `E87`
- **Sandbox concernée** : Catalyst Center Always-On (`10.10.20.185`)
- **Messages d'erreur constatés** :
  - `Pas de réponse en 15 s : sandbox lente ou en panne, passez en plan B`
  - `ping 10.10.20.185` : `Délai d’attente de la demande dépassé.` (100 % de perte), puis `PING : échec de la transmission. Défaillance générale.` (25 % de perte)
  - `401 : identifiants refusés, vérifiez le fichier .env`
- **Décision** : Activation du mode secours (`PLAN_B=1`) pour poursuivre la validation des niveaux et l'orchestration (`atlas.py`) ainsi que les tests automatisés (`pytest -v`).

## Bonus – Tests automatiques (`pytest`)

```bash
pytest -v
```

## Vérification Git

- Aucun mot de passe ni fichier `.env` dans le dépôt.
- Ressources de test (`Loopback187`, `Atlas-E87`) nettoyées après les essais.

## Documentation et preuves

- Réponses aux questions niveau par niveau : [REPONSES.md](REPONSES.md)
- Captures d'écran et preuves de validation : [captures/](captures/)
- Conformité barème (mode Plan B) : incident du `2026-12-29` et erreurs constatées sur `10.10.20.185` documentés ci-dessus pour conserver l'intégralité des points des niveaux concernés.