# Projet EMIoT — Virtualisation & Cloud Computing

## Présentation

EMIoT (Event Manager IoT) est une application de supervision de capteurs IoT développée dans le cadre du module Virtualisation & Cloud Computing.

L'application permet de :
- Simuler des mesures de température, d'humidité et de qualité de l'air.
- Transmettre les événements entre microservices avec RabbitMQ.
- Détecter les mesures anormales.
- Historiser les données dans MongoDB.
- Visualiser les mesures et les alertes dans un tableau de bord web.

## Membres du projet

- Meina El Khattat

## Technologies utilisées

- Python / Flask
- RabbitMQ
- MongoDB
- Docker
- Kubernetes
- GitHub

## Organisation du dépôt

- `TD/` : travaux dirigés Terraform, Docker et Kubernetes.
- `application/` : code source des microservices.
- `kubernetes/` : fichiers YAML de déploiement.

## Avancement du projet

- [x] Création de la structure du dépôt.
- [x] Développement de l'API REST.
- [x] Mise en place de RabbitMQ.
- [x] Développement des microservices.
- [x] Configuration de MongoDB.
- [ ] Création du simulateur IoT.
- [ ] Création du dashboard web.
- [ ] Conteneurisation Docker.
- [ ] Déploiement Kubernetes.
- [ ] Tests et documentation finale.