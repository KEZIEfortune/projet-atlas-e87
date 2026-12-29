# Niveau 0 — Découverte de l'API REST Catalyst Center (Postman)

## 1. Quelle méthode HTTP sert à obtenir le jeton ? Pourquoi pas GET ?
On utilise **`POST`** sur `/dna/system/api/v1/auth/token`.
Le verbe **`GET`** est idempotent et réservé à la lecture de ressources sans effet de bord. Ici, l'endpoint déclenche la génération d'un nouveau jeton d'authentification (token JWT) côté serveur : il s'agit donc d'une création de ressource/session. De plus, `POST` est requis pour éviter de faire transiter une opération d'authentification via des paramètres d'URL (journalisés dans les logs serveurs/proxies).

## 2. Dans quel en-tête le jeton est-il ensuite envoyé ? Que se passe-t-il quand il expire ?
Le jeton est transmis dans l'en-tête HTTP **`X-Auth-Token`**.
Sur Cisco Catalyst Center, ce token a une durée de vie limitée (1 heure par défaut). Une fois expiré, le contrôleur rejette les appels API avec un code **`401 Unauthorized`**. Le client (Postman ou script Python) doit alors ré-exécuter le `POST /auth/token` pour renouveler le jeton.

## 3. Combien d'équipements compte le campus ? Lesquels sont injoignables ?
Le campus compte **4 équipements réseau** (`sw1`, `sw2`, `sw3`, `sw4`), tous des switches virtuels *Cisco Catalyst 9000 UADP 8 Port Virtual Switch* sous IOS-XE `17.12.1prd9`.
**Aucun** n'est injoignable : le champ `"reachabilityStatus"` vaut `"Reachable"` pour les 4 équipements.

## 4. Quel code renvoie la requête sans jeton, et que signifie-t-il ?
Elle renvoie **`401 Unauthorized`**.
Cela indique un échec d'authentification : l'API exige un jeton valide dans `X-Auth-Token` et refuse de traiter la requête lorsqu'il est absent, mal formé ou expiré.

## 5. Que signifient les codes 200, 201, 204, 401 et 404 ?
- **200 OK** : Requête traitée avec succès ; la réponse contient les données demandées.
- **201 Created** : Requête réussie ayant entraîné la création d'une nouvelle ressource côté serveur.
- **204 No Content** : Requête exécutée avec succès, mais aucun corps de réponse n'est retourné (fréquent sur un `DELETE` ou une mise à jour).
- **401 Unauthorized** : Authentification requise ou échouée (credentials ou token invalide/absent/expiré).
- **404 Not Found** : La ressource ou l'URI ciblée est introuvable sur le serveur.

## 6. Dans le JSON de la requête 2, quelle clé contient la liste des équipements ? Citez trois champs d'un équipement.
La liste des équipements est encapsulée dans le tableau associé à la clé **`response`**.
Trois champs notables : `hostname`, `managementIpAddress`, `softwareVersion` (autres exemples : `macAddress`, `serialNumber`, `platformId`, `reachabilityStatus`).

## Preuve : anatomie d'une requête réussie
- **Requête** : `GET 3. Un équipement par son nom`
- **Méthode & URL** : `GET https://10.10.20.185/dna/intent/api/v1/network-device?hostname=sw1`
- **En-têtes principaux** : `X-Auth-Token: <token_jwt>`, `Content-Type: application/json`
- **Code de statut** : `200 OK`
- **Corps de la réponse (extrait)** : Tableau JSON sous `"response"` retournant l'objet du switch `sw1` (`"managementIpAddress": "10.10.20.175"`, `"macAddress": "52:54:00:02:19:54"`, `"serialNumber": "CML12345UAD"`, `"softwareVersion": "17.12.1prd9"`).

## Captures d'écran
### 1. Obtention du jeton (`200 OK`)
![Jeton obtenu](captures/01_token_200.png)

### 2. Liste des équipements (`200 OK`)
![Liste des équipements](captures/02_equipements_200.png)

### 3. Requête sans jeton (`401 Unauthorized`)
![Erreur 401](captures/03_erreur_401.png)
### 4. Détail d'un équipement par son nom (`sw1` — `200 OK`)
![Équipement sw1](captures/04_equipement_sw1_200.png)



### Réponses aux questions – Niveau 1

1. **À quoi sert le paramètre `timeout` ? Que se passe-t-il sans lui si la sandbox ne répond plus ?**
   `timeout` fixe le délai maximal d'attente (en secondes) pour obtenir une réponse du serveur. Sans lui, si la sandbox ne répond plus, le script reste bloqué indéfiniment (attente infinie).

2. **Que fait `raise_for_status()` ?**
   Il vérifie le code HTTP de la réponse et lève automatiquement une exception Python (`HTTPError`) en cas d'erreur client ou serveur (`4xx` ou `5xx`, par exemple `401 Unauthorized`).

3. **Pourquoi ranger les mots de passe dans `.env` plutôt que dans le code ?**
   Pour ne pas exposer les identifiants sensibles dans le code source ni les pousser par erreur sur Git (`.env` est ignoré via `.gitignore`), et pour pouvoir modifier la configuration sans toucher au code.

4. **`verify=False` désactive la vérification du certificat : quel risque en production ?**
   Le script accepte n'importe quel certificat TLS/SSL sans vérifier l'identité du serveur. Cela expose la connexion aux attaques de l'homme du milieu (*Man-in-the-Middle*), permettant d'intercepter ou de modifier le trafic (notamment le mot de passe et le jeton).

### 1. Obtention du jeton via Python (`jeton()`)
![Jeton obtenu en Python](captures/05_jeton_python_200.png)

### 2. Liste des équipements via Python (`equipements()`)
![Liste des équipements en Python](captures/06_equipements_python_200.png)

### 3. Tableau d'inventaire sur la sandbox (`PLAN_B=0`) et export CSV
![Inventaire sur la sandbox](captures/07_inventaire_sandbox.png)

### 4. Gestion d'erreur avec un faux mot de passe
![Erreur faux mot de passe](captures/08_erreur_faux_mdp.png)



## Niveau 2 · Superviser le campus

### Preuve : second rapport avec le seuil à 100
![Alerte seuil à 100](captures/09_alerte_seuil_100.png)

### Réponses aux questions – Niveau 2

1. **Les trois ressources renvoient-elles la même structure JSON ? Laquelle est la plus difficile à lire, et pourquoi ?**
   Non, chaque ressource a sa propre structure JSON. `client-health` est la plus difficile à lire car les données sont imbriquées sur plusieurs niveaux (`scoreDetail` puis `scoreCategory.value`), avec la convention `-1` pour indiquer l'absence de clients.

2. **Votre rapport compte combien de requêtes ? Comment le rendre plus rapide s’il fallait le lancer toutes les 5 minutes ?**
   Le rapport effectue **5 requêtes HTTP** : 1 pour le jeton (`auth/token`) et 4 `GET` (`network-device`, `network-health`, `client-health`, `issues`). Pour l'accélérer, on peut réutiliser le jeton tant qu'il est valide et exécuter les 4 `GET` en parallèle (avec `concurrent.futures.ThreadPoolExecutor` ou `asyncio`).

3. **Comparez avec la supervision SNMP : qu’apporte un contrôleur comme Catalyst Center ?**
   SNMP est un protocole de bas niveau basé sur des OID équipement par équipement. Un contrôleur comme Catalyst Center offre une vue centralisée du réseau, des données déjà corrélées (scores de santé, incidents priorisés P1 à P4) et une API REST/JSON moderne plus simple à automatiser.





   ## Niveau 3 : Configurer un routeur IOS XE par API (RESTCONF / NETCONF)

### Question 1 : Quels codes HTTP renvoie `creer` au 1er puis au 2e appel ?
- **1er appel** : `HTTP 201 Created`, car la ressource (l'interface `Loopback107` n'existait pas encore et a été créée.
- **2e appel** : `HTTP 204 No Content`, car la ressource existait déjà et la requête `PUT` l'a remplacée de manière idempotente sans renvoyer de corps de réponse.

### Question 2 : Quelle est la différence entre `PUT`, `PATCH` et `POST` ?
- **`PUT`** : crée ou remplace intégralement la ressource ciblée. L'opération est **idempotente** (l'exécuter plusieurs fois produit le même résultat).
- **`PATCH`** : modifie **partiellement** la ressource existante (seuls les champs transmis sont mis à jour).
- **`POST`** : crée une nouvelle sous-ressource. L'opération n'est **pas idempotente** (l'exécuter plusieurs fois peut créer des doublons ou générer une erreur).

### Question 3 : RESTCONF et NETCONF manipulent-ils le même modèle de données ?
Oui, les deux protocoles s'appuient sur les mêmes modèles **YANG** (`ietf-interfaces` et `ietf-ip`) :
- **RESTCONF** transporte les données au format **JSON** via HTTPS (port 443).
- **NETCONF** transporte les données au format **XML** via SSH (port 830).

### Question 4 : Quelle commande CLI IOS XE permet de voir le résultat équivalent ?
La commande suivante affiche la configuration générée automatiquement à partir du modèle YANG :
```bash
show running-config interface Loopback107
```
### Capture d'écran (Niveau 3)
![Sortie du terminal routeur.py](captures/niveau3_terminal.png)




## Niveau 4 · Datacenter SDN avec ACI

### Question 1 : Lancez `deployer` deux fois : que se passe-t-il ? Pourquoi est-ce une qualité ?
Le deuxième appel renvoie aussi un **HTTP 200** sans créer de doublon ni générer d'erreur : le tenant `Atlas-E07` et ses objets restent exactement dans le même état. C'est une qualité appelée **idempotence** : on peut relancer le script autant de fois que nécessaire pour garantir l'état souhaité du réseau sans rien casser.

### Question 2 : Quel EPG fournit le contrat, lequel le consomme ? Que se passe-t-il pour un flux HTTP de `web` vers `db` ?
* L'EPG **`db`** **fournit** (`fvRsProv`) le contrat `web-vers-db`.
* L'EPG **`web`** **consomme** (`fvRsCons`) le contrat `web-vers-db`.
* Un flux **HTTP** (TCP 80/443) de `web` vers `db` est **bloqué** : par défaut, ACI applique une politique de liste blanche (*whitelist*) et le contrat `web-vers-db` n'autorise que le filtre `postgresql` (TCP **5432**).

### Question 3 : Ouvrez l'interface web de l'APIC et retrouvez votre tenant : quel lien voyez-vous entre l'objet de l'interface et votre JSON ?
Chaque élément affiché dans l'interface web de l'APIC (Tenant `Atlas-E07`, VRF `vrf-prod`, Bridge Domain `bd-boutique`, Application Profile `boutique`, EPGs `web`/`db`, contrat `web-vers-db`) correspond exactement à une classe et une hiérarchie parent/enfant (`children`) du modèle d'objets JSON envoyé sur `/api/mo/uni.json`. L'interface web est simplement une vue graphique de ce même arbre d'objets.

### Question 4 : Comparez avec le niveau 3 : ici, on décrit une intention ou on configure des équipements ?
* Au **niveau 3** (IOS XE / RESTCONF / NETCONF), on configure **un équipement précis** (le routeur `Cat8000V`, interface `Loopback107`).
* Au **niveau 4** (Cisco ACI), on décrit une **intention applicative globale** (quels groupes de serveurs existent et quel flux est autorisé entre eux). Le contrôleur APIC se charge ensuite de traduire et de déployer automatiquement les règles sur l'ensemble des équipements de la fabric.

### Capture d'écran (Niveau 4)
![Déploiement ACI niveau 4](captures/niveau4_apic.png)




## Niveau 5 — Orchestration (`atlas.py`)

### Capture d'écran (Niveau 5)
![Orchestration Atlas niveau 5](captures/niveau5_atlas.png)