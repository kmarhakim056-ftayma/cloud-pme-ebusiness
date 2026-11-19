# Cloud PME e-business — Architecture microservices

Mini-projet de Cloud Computing (3ème année E-business, ESC Sfax) : modernisation d'une PME tunisienne de produits artisanaux (cosmétiques naturels, huiles essentielles, savons) avec une architecture de microservices conteneurisés.

## Architecture

Trois microservices indépendants, chacun avec son Dockerfile, sa base SQLite et un volume Docker dédié. Ils communiquent via le réseau Docker `pme_net`.

| Service | Port | Endpoints | Rôle |
|---|---|---|---|
| `catalogue` | 5001 | `GET /products`, `GET /products/{id}`, `POST /products`, `GET /health` | Gestion des produits (nom, prix, stock) |
| `commandes` | 5002 | `POST /orders`, `GET /orders`, `GET /health` | Création des commandes ; appelle `catalogue` puis `notifications` |
| `notifications` | 5003 | `POST /notify`, `GET /notifications`, `GET /health` | Enregistrement des notifications clients |

Déroulement d'une commande : `POST /orders` → vérification du produit et du stock auprès du catalogue → enregistrement de la commande → envoi de la notification.

## Structure du dépôt

```
cloud-pme-ebusiness/
├── docker-compose.yml
├── mon-app/            # Partie 3 : première application Docker (port 8000)
├── catalogue/
├── commandes/
└── notifications/
```

## Prérequis

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installé et démarré
- Git

## Lancer le projet

```bash
git clone https://github.com/kmarhakim056-ftayma/cloud-pme-ebusiness.git
cd cloud-pme-ebusiness
docker compose up -d --build
docker ps
```

## Tester

Liste des produits :
```
http://localhost:5001/products
```

Créer une commande (PowerShell) :
```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:5002/orders -ContentType "application/json" -Body '{"product_id":1,"quantity":2,"email":"client@test.tn"}'
```

Créer une commande (bash) :
```bash
curl -X POST http://localhost:5002/orders -H "Content-Type: application/json" \
  -d '{"product_id":1,"quantity":2,"email":"client@test.tn"}'
```

Vérifier la notification envoyée :
```
http://localhost:5003/notifications
```

Voir les logs de communication entre services :
```bash
docker compose logs notifications
```

## Persistance des données

Les données sont stockées dans des volumes Docker (`catalogue_data`, `commandes_data`, `notifications_data`) et survivent à la suppression des conteneurs :

```bash
docker compose down
docker compose up -d
```

> Attention : `docker compose down -v` supprime aussi les volumes, donc les données.

## Application de la Partie 3

```bash
cd mon-app
docker build -t mon-app .
docker run -p 8000:8000 mon-app
```
Puis ouvrir http://localhost:8000.

## Arrêter le projet

```bash
docker compose down
```

## Technologies

Python 3.12, Flask, SQLite, Docker, Docker Compose, GitHub.

## Équipe

- [Hakim Kmar]
- [Elloumi chaima]

Encadrant : M. Kais Loukil
