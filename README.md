# Cloud PME E-Business — Architecture Microservices

## 1. Présentation du projet

Ce projet consiste à moderniser l'infrastructure informatique d'une PME tunisienne spécialisée dans la vente de produits artisanaux, notamment les cosmétiques naturels, les huiles essentielles et les savons.

L'objectif est de concevoir et de développer une architecture Cloud basée sur des microservices conteneurisés avec Docker.

Cette architecture permet de séparer les fonctionnalités de l'application, de faciliter leur maintenance et d'améliorer la communication entre les différents services.

## 2. Architecture du projet

Le système est composé de trois microservices indépendants :

| Microservice | Port | Fonctionnalités |
|---|---:|---|
| Catalogue | 5001 | Gestion des produits, des prix et du stock |
| Commandes | 5002 | Création et consultation des commandes |
| Notifications | 5003 | Enregistrement et consultation des notifications |

Une première application Flask est également développée dans le dossier `mon-app` pour la Partie 3 du projet.

### Communication entre les microservices

Lorsqu'un client passe une commande :

1. Le service Commandes reçoit les informations de la commande.
2. Il contacte le service Catalogue pour vérifier le produit.
3. Il vérifie la disponibilité du stock.
4. Le service Catalogue réserve la quantité demandée et met à jour le stock.
5. Le service Commandes enregistre la commande dans sa base de données.
6. Le service Notifications enregistre une notification de confirmation.

## 3. Technologies utilisées

- Python 3.12
- Flask
- SQLite
- Docker
- Docker Compose
- Docker Volumes
- Git et GitHub
- API REST

## 4. Structure du projet

```text
cloud-pme-ebusiness/
│
├── mon-app/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── catalogue/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── commandes/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── notifications/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── docker-compose.yml
├── README.md
└── .gitignore
```

## 5. Installation et lancement

### Prérequis

- Docker Desktop installé et démarré.
- Git installé.

### Récupération du projet

```bash
git clone https://github.com/kmarhakim056-ftayma/cloud-pme-ebusiness.git
cd cloud-pme-ebusiness
```

### Construction et démarrage des microservices

```bash
docker compose up -d --build
```

### Vérification des conteneurs

```bash
docker compose ps
```

### Consulter les logs

```bash
docker compose logs
```

## 6. API REST et tests

### Service Catalogue

| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/products` | Afficher tous les produits |
| GET | `/products/<id>` | Afficher un produit |
| POST | `/products` | Ajouter un produit |
| POST | `/products/<id>/reserve` | Réserver du stock |
| POST | `/products/<id>/release` | Restaurer du stock |
| GET | `/health` | Vérifier l'état du service |

Afficher les produits :

```text
http://localhost:5001/products
```

### Service Commandes

| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/orders` | Créer une commande |
| GET | `/orders` | Consulter les commandes |
| GET | `/health` | Vérifier l'état du service |

Exemple de création d'une commande avec PowerShell :

```powershell
Invoke-RestMethod -Method Post `
-Uri http://localhost:5002/orders `
-ContentType "application/json" `
-Body '{"product_id":1,"quantity":2,"email":"client@test.tn"}'
```

Consulter les commandes :

```text
http://localhost:5002/orders
```

### Service Notifications

| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/notify` | Enregistrer une notification |
| GET | `/notifications` | Consulter les notifications |
| GET | `/health` | Vérifier l'état du service |

Consulter les notifications :

```text
http://localhost:5003/notifications
```

## 7. Persistance des données

Chaque microservice possède sa propre base de données SQLite :

- `catalogue.db`
- `commandes.db`
- `notifications.db`

Les bases de données sont stockées dans trois volumes Docker indépendants :

- `catalogue_data`
- `commandes_data`
- `notifications_data`

Les volumes assurent la conservation des données même après la suppression des conteneurs.

Pour vérifier les volumes :

```bash
docker volume ls
```

Pour arrêter les services sans supprimer les données :

```bash
docker compose down
```

Attention : la commande `docker compose down -v` supprime également les volumes et leurs données.

## 8. Réseau Docker

Les trois microservices communiquent à travers un réseau Docker personnalisé de type bridge nommé `pme_net`.

Ce réseau permet aux conteneurs de communiquer en utilisant leurs noms de services.

## 9. Health Checks

Chaque microservice dispose d'un endpoint `/health`.

Docker Compose utilise ces endpoints pour vérifier l'état des services et contrôler leur disponibilité au démarrage.

## 10. Première application Docker — Partie 3

La première application Flask est disponible dans le dossier `mon-app`.

Pour la lancer indépendamment :

```bash
cd mon-app
docker build -t mon-app .
docker run -p 8000:8000 mon-app
```

Accès :

```text
http://localhost:8000
```

## 11. Arrêt du projet

```bash
docker compose down
```

## 12. Équipe du projet

Projet réalisé dans le cadre du module Cloud Computing — 3ème année E-Business, ESC Sfax.

Encadrant : M. Kais Loukil
