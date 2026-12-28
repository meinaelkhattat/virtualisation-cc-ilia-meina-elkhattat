# Application EMIoT — Event Manager IoT

## 1. Présentation de l'application

EMIoT est une application distribuée de supervision de capteurs
IoT (Internet of Things — Internet des objets).

Elle repose sur une architecture de microservices pilotée par
les événements (Event-Driven Architecture).

L'objectif est de collecter, analyser, historiser et visualiser
des mesures de température, d'humidité et de qualité de l'air,
ainsi que de détecter les valeurs anormales.

## 2. Architecture cible de l'application

```mermaid
flowchart TD
    SIM[Simulateur IoT] -->|POST /api/events| API[API Flask]
    API -->|Publication| MQ[RabbitMQ]
    MQ -->|Evenements bruts| TRI[Triage]
    TRI -->|Republication| MQ
    MQ --> T[Temperature]
    MQ --> H[Humidity]
    MQ --> A[Air Quality]
    T --> DB[(MongoDB)]
    H --> DB
    A --> DB
    API -->|Consultation| DB
    UI[Dashboard Web] -->|GET /api/measurements| API
```

### Répartition des fonctionnalités

| Composant | Responsabilité | État |
|---|---|---|
| API Flask | Réception et consultation des mesures | Fonctionnel |
| RabbitMQ | Communication asynchrone | Fonctionnel |
| Triage | Classification et routage des événements | Fonctionnel |
| Temperature | Analyse et enregistrement des températures | Fonctionnel |
| Humidity | Analyse et enregistrement de l'humidité | Fonctionnel |
| Air Quality | Analyse et enregistrement de la qualité de l'air | Fonctionnel |
| MongoDB | Historisation des mesures | Fonctionnel |
| Simulateur IoT | Génération automatique des événements | Fonctionnel |
| Dashboard | Visualisation des mesures et des anomalies | À développer |

## 3. Service API REST

API : Application Programming Interface
(interface de programmation d'application).

REST : Representational State Transfer
(style d'architecture pour les services web).

Le service API est développé en Python avec Flask.

### Organisation des fichiers

```text
api/
├── app.py
├── openapi.yaml
├── requirements.txt
└── Dockerfile
```

- `app.py` : implémentation des endpoints REST.
- `openapi.yaml` : spécification OpenAPI de l'API.
- `requirements.txt` : dépendances Python.
- `Dockerfile` : instructions de construction de l'image Docker.

### Endpoints disponibles

| Méthode | Endpoint | Description |
|---|---|---|
| GET | /api/health | Vérifier le fonctionnement de l'API |
| POST | /api/events | Recevoir une mesure IoT |
| GET | /api/measurements | Consulter les mesures reçues |

### Validation des événements

L'API vérifie :

- Le format des données reçues.
- La présence des champs obligatoires.
- Le type de mesure.
- Le caractère numérique de la valeur.

Un timestamp est généré automatiquement lorsqu'il est absent.

## 4. Structure des données

Les événements sont représentés au format JSON
(JavaScript Object Notation).

Exemple :

```json
{
  "sensor_id": "sensor-001",
  "type": "temperature",
  "value": 24.5,
  "unit": "celsius",
  "timestamp": "2026-12-26T19:08:26.032551+00:00"
}
```

| Champ | Type | Description |
|---|---|---|
| sensor_id | String | Identifiant du capteur |
| type | String | Type de mesure |
| value | Number | Valeur mesurée |
| unit | String | Unité de mesure |
| timestamp | String | Date et heure de la mesure |

Les types de mesure acceptés sont :

- temperature
- humidity
- air_quality

### Données enregistrées dans MongoDB

Les mesures analysées sont stockées dans la base `emiot`,
collection `measurements`. Chaque document contient les champs
précédents, complétés par :

| Champ | Type | Description |
|---|---|---|
| _id | ObjectId | Identifiant interne de MongoDB, non renvoyé par l'API |
| event_id | String | Identifiant unique de l'événement |
| anomaly | Boolean | true si la valeur est hors des seuils |

## 5. Dockerisation de l'API

### Objectif

La conteneurisation permet de garantir un environnement
d'exécution isolé et reproductible.

L'image Docker repose sur Python 3.11-slim et contient
le code source de l'API ainsi que ses dépendances.

### Construction de l'image

Depuis la racine du dépôt :

```bash
docker build -t emiot-api:latest application/api
```

Vérification de l'image :

```bash
docker images
```

### Création et lancement du conteneur

RabbitMQ (section 10) et MongoDB (section 13) doivent être
démarrés au préalable.

```bash
docker run -d --name emiot-api --network emiot-net \
  -e RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672/ \
  -e MONGO_URL=mongodb://mongodb:27017/ \
  -p 5000:5000 emiot-api:latest
```

Le port 5000 de la machine hôte est associé au port 5000
du conteneur.

### Vérification du fonctionnement

```bash
docker ps
docker logs emiot-api
```

## 6. Tests et validation

Les tests ont été réalisés le 26 décembre 2026 depuis
WSL (Windows Subsystem for Linux), avec l'outil curl.

HTTP : Hypertext Transfer Protocol.

### Test 1 — Vérification de l'état de l'API

```bash
curl http://localhost:5000/api/health
```

Résultat obtenu :

```json
{"status":"ok"}
```

### Test 2 — Envoi d'une mesure

```bash
curl -i -X POST http://localhost:5000/api/events \
  -H "Content-Type: application/json" \
  -d '{
    "sensor_id": "sensor-001",
    "type": "temperature",
    "value": 24.5,
    "unit": "celsius"
  }'
```

Résultat obtenu : HTTP 202 Accepted.

### Test 3 — Consultation des mesures

```bash
curl -i http://localhost:5000/api/measurements
```

Résultat obtenu : HTTP 200 OK.

La mesure de température envoyée précédemment est
correctement retournée au format JSON.

### Bilan des tests

| Test | Résultat |
|---|---|
| Construction de l'image Docker | Réussi |
| Démarrage du conteneur | Réussi |
| Vérification de l'état de l'API | Réussi |
| Réception d'une mesure | Réussi |
| Consultation des mesures | Réussi |

## 7. Difficultés rencontrées

Une erreur liée au démarrage de WSL empêchait initialement
Docker Desktop de démarrer.

Le problème de démarrage a été résolu en arrêtant WSL
avec la commande suivante :

```bash
wsl --shutdown
```

Docker Desktop a ensuite été redémarré et la communication
avec WSL a été vérifiée.

## 8. Limites actuelles et améliorations prévues

- Développement du dashboard Web.
- Utilisation éventuelle d'un serveur WSGI
  (Web Server Gateway Interface) adapté à la production.
- Publication des images dans Google Artifact Registry.
- Déploiement de l'application sur Kubernetes.

## 9. Documentation interactive avec Swagger

### Objectif

Swagger UI (User Interface) permet de consulter la documentation
de l'API (Application Programming Interface) et de tester ses
endpoints directement depuis un navigateur Web.

### Implémentation

La spécification OpenAPI est définie dans le fichier
`api/openapi.yaml`.

La bibliothèque `flask-swagger-ui` permet d'intégrer
la documentation interactive dans Flask.

Le Dockerfile a été adapté pour inclure cette documentation
dans l'image Docker.

### Architecture

```mermaid
flowchart LR
    U[Navigateur Web] --> SW[Swagger UI]
    SW --> OAS[openapi.yaml]
    SW <-->|Requetes HTTP| API[API Flask]
    API -->|Publication| MQ[RabbitMQ]
    DB[(MongoDB)] -->|Historique| API
```

### Accès à la documentation

Interface Swagger :

http://localhost:5000/api/docs/

Spécification OpenAPI :

http://localhost:5000/api/openapi.yaml

### Tests et validation

Les tests interactifs ont été réalisés le 27 décembre 2026
depuis Swagger UI.

| Méthode | Endpoint | Résultat |
|---|---|---|
| GET | /api/health | 200 OK |
| POST | /api/events | 202 Accepted |
| GET | /api/measurements | 200 OK |

Les trois tests ont été validés avec succès.

### Choix techniques

- Utilisation d'OpenAPI 3.0.3 pour standardiser la documentation.
- Intégration de Swagger UI pour faciliter les tests interactifs.
- Utilisation d'une adresse relative pour permettre le fonctionnement
  local et préparer le futur déploiement sur Kubernetes.
- Intégration de la documentation dans l'image Docker pour
  garantir sa disponibilité avec l'application.

## 10. Messagerie avec RabbitMQ

### Objectif

RabbitMQ transporte les événements entre les microservices.
L'API n'a pas besoin de connaître les services qui les traitent.

### Fonctionnement actuel

```mermaid
flowchart LR
    C[Client] -->|POST /api/events| API[API Flask]
    API -->|cle sensor.raw| EX{{Exchange emiot.events}}
    EX --> Q[(Queue sensor.raw)]
```

| Élément | Nom | Rôle |
|---|---|---|
| Exchange (type topic) | emiot.events | Aiguille les messages selon leur clé |
| Clé de routage | sensor.raw | Identifie un événement brut |
| Queue | sensor.raw | Conserve les événements en attente de triage |

### Démarrage de RabbitMQ

```bash
docker network create emiot-net

docker run -d --name rabbitmq --network emiot-net \
  -p 127.0.0.1:5672:5672 \
  -p 127.0.0.1:15672:15672 \
  rabbitmq:3.12-management
```

- Port 5672 : échange des messages (AMQP — Advanced Message
  Queuing Protocol).
- Port 15672 : interface d'administration, http://localhost:15672.

Le compte par défaut `guest` est réservé aux tests locaux.

### Test et validation

Test réalisé le 27 décembre 2026 : les mesures envoyées depuis
Swagger UI avec POST /api/events sont visibles dans l'interface
d'administration de RabbitMQ (1 queue, 2 messages en attente).

### Configuration de l'API

| Variable d'environnement | Rôle |
|---|---|
| RABBITMQ_URL | Adresse et identifiants de connexion à RabbitMQ |

### Choix techniques

- Exchange de type topic pour router ensuite les événements par
  catégorie de mesure.
- Queue durable et messages persistants pour limiter les pertes
  lors d'un redémarrage de RabbitMQ.
- Confirmation de publication : l'API répond 202 uniquement si
  RabbitMQ a accepté le message, sinon 503.

## 11. Service Triage

### Objectif

Le Triage lit les événements bruts, identifie leur type et les
republie vers la queue correspondante.

```mermaid
flowchart LR
    RAW[(sensor.raw)] --> TRI[Triage]
    TRI --> EX{{Exchange emiot.events}}
    EX -->|temperature.*| T[(temperature)]
    EX -->|humidity.*| H[(humidity)]
    EX -->|air_quality.*| A[(air_quality)]
```

### Construction et lancement

```bash
docker build -t emiot-triage:latest application/triage

docker run -d --name emiot-triage --network emiot-net \
  -e RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672/ \
  emiot-triage:latest
```

### Test et validation

Tests réalisés le 27 décembre 2026, vérifiés avec
`docker logs emiot-triage` :

| Type envoyé | Clé de routage obtenue | Résultat |
|---|---|---|
| temperature | temperature.measurement | Réussi |
| humidity | humidity.measurement | Réussi |
| air_quality | air_quality.measurement | Réussi |

### Choix techniques

- Un message brut est retiré de sa queue seulement après sa
  republication, pour éviter les pertes.
- Un événement de type inconnu ou illisible est rejeté.
- Le service se reconnecte automatiquement si RabbitMQ est
  indisponible.

## 12. Services Temperature, Humidity et Air Quality

### Objectif

Chaque service lit les mesures de sa queue, compare la valeur à un
seuil minimum et maximum, puis ajoute deux champs à l'événement :

| Champ | Type | Description |
|---|---|---|
| event_id | String | Identifiant unique de l'événement |
| anomaly | Boolean | true si la valeur est hors des seuils |

```mermaid
flowchart LR
    Q[(Queue du type)] --> S[Service de traitement]
    S --> C{Valeur entre MIN et MAX ?}
    C -->|oui| N[anomaly = false]
    C -->|non| A[anomaly = true]
```

### Seuils

Les seuils sont définis par les variables d'environnement
MIN_VALUE et MAX_VALUE. Une valeur égale à un seuil est normale.

| Service | Queue | Minimum | Maximum | Unité |
|---|---|---|---|---|
| Temperature | temperature | 10 | 35 | celsius |
| Humidity | humidity | 30 | 70 | percent |
| Air Quality | air_quality | 0 | 100 | aqi (indice de qualité de l'air) |

### Construction et lancement

```bash
docker build -t emiot-temperature:latest application/temperature
docker build -t emiot-humidity:latest application/humidity
docker build -t emiot-air-quality:latest application/air_quality

docker run -d --name emiot-temperature --network emiot-net \
  -e RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672/ \
  -e MONGO_URL=mongodb://mongodb:27017/ \
  -e MIN_VALUE=10 -e MAX_VALUE=35 emiot-temperature:latest

docker run -d --name emiot-humidity --network emiot-net \
  -e RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672/ \
  -e MONGO_URL=mongodb://mongodb:27017/ \
  -e MIN_VALUE=30 -e MAX_VALUE=70 emiot-humidity:latest

docker run -d --name emiot-air-quality --network emiot-net \
  -e RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672/ \
  -e MONGO_URL=mongodb://mongodb:27017/ \
  -e MIN_VALUE=0 -e MAX_VALUE=100 emiot-air-quality:latest
```

### Test et validation

Tests réalisés les 27 et 28 décembre 2026, vérifiés avec
`docker logs` :

| Service | Valeur normale | Valeur anormale | Résultat |
|---|---|---|---|
| Temperature | 24.5 | 40 | Réussi |
| Humidity | 55 | 90 | Réussi |
| Air Quality | 42 | 150 | Réussi |

Les mesures envoyées avant le démarrage des services ont été
conservées par RabbitMQ, y compris après un arrêt de Docker, puis
traitées.

## 13. Historisation avec MongoDB

### Objectif

MongoDB conserve toutes les mesures analysées. Les trois services
de traitement y écrivent, et l'API y lit l'historique.

```mermaid
flowchart LR
    T[Temperature] -->|insert_one| DB[(MongoDB)]
    H[Humidity] -->|insert_one| DB
    A[Air Quality] -->|insert_one| DB
    DB -->|find| API[API Flask]
    API -->|GET /api/measurements| C[Client]
```

### Démarrage de MongoDB

```bash
docker run -d --name mongodb --network emiot-net \
  -p 127.0.0.1:27017:27017 \
  -v emiot-mongo-data:/data/db mongo:7
```

Le volume `emiot-mongo-data` conserve les données même si le
conteneur est supprimé.

La variable d'environnement MONGO_URL fournit l'adresse de MongoDB
à l'API et aux services de traitement.

### Consultation de l'historique

L'API renvoie au maximum 100 mesures, les plus récentes en premier.

| Requête | Résultat |
|---|---|
| /api/measurements | Toutes les mesures |
| /api/measurements?type=humidity | Un seul type de mesure |
| /api/measurements?anomaly=true | Uniquement les anomalies |

### Test et validation

Tests réalisés le 28 décembre 2026 :

| Test | Résultat |
|---|---|
| Enregistrement d'une mesure de chaque type | Réussi |
| Lecture de l'historique après recréation du conteneur de l'API | Réussi |
| Filtre des anomalies (humidité à 85 %) | Réussi |

### Choix techniques

- Une seule collection pour les trois types, car leurs documents
  ont la même structure.
- Si MongoDB est indisponible, la mesure est remise dans sa queue
  RabbitMQ pour être traitée plus tard, et l'API répond 503 aux
  demandes de lecture.

### Limite actuelle

L'accès à MongoDB se fait sans authentification, ce qui est réservé
aux tests locaux.

## 14. Simulateur IoT

### Objectif

Le simulateur remplace des capteurs réels. À chaque exécution, il
choisit un capteur au hasard, génère une mesure, l'envoie à l'API,
puis s'arrête.

```mermaid
flowchart LR
    S[Simulateur IoT] -->|POST /api/events| API[API Flask]
    API -->|202 Accepted| S
```

### Mesures générées

Les plages dépassent volontairement les seuils des services de
traitement, afin de produire des anomalies.

| Capteur | Type | Plage générée | Plage normale | Unité |
|---|---|---|---|---|
| sensor-001 | temperature | 0 à 45 | 10 à 35 | celsius |
| sensor-002 | humidity | 15 à 85 | 30 à 70 | percent |
| sensor-003 | air_quality | 0 à 150 | 0 à 100 | aqi |

### Construction et lancement

```bash
docker build -t emiot-event-simulator:latest application/event_simulator

docker run --rm --network emiot-net \
  -e API_URL=http://emiot-api:5000 \
  emiot-event-simulator:latest
```

La variable d'environnement API_URL fournit l'adresse de l'API.

### Test et validation

Test réalisé le 28 décembre 2026, avec 10 exécutions successives :

| Vérification | Résultat |
|---|---|
| Mesures enregistrées dans MongoDB | 10 sur 10 |
| Anomalies détectées | 5 (3 de température, 2 de qualité de l'air) |

### Choix techniques

- Une seule mesure par exécution, pour permettre une planification
  toutes les minutes avec un CronJob Kubernetes.
- En cas d'échec de l'envoi, le programme se termine avec un code
  d'erreur, ce qui permet à Kubernetes de détecter l'échec.