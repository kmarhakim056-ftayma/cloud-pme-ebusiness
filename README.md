# Cloud PME E-Business — Architecture Microservices

![CI/CD](https://github.com/kmarhakim056-ftayma/cloud-pme-ebusiness/actions/workflows/ci.yml/badge.svg)

> Mini-projet de Cloud Computing — 3ème année E-Business — ESC Sfax
> Sujet : *Cloudifier une PME e-business avec une architecture microservices*

## Sommaire

1. [Présentation du projet](#1-présentation-du-projet)
2. [Architecture](#2-architecture)
3. [Technologies utilisées](#3-technologies-utilisées)
4. [Structure du dépôt](#4-structure-du-dépôt)
5. [Installation et lancement](#5-installation-et-lancement)
6. [Démonstration rapide](#6-démonstration-rapide-5-minutes)
7. [API REST](#7-api-rest)
8. [Persistance, réseaux et health checks](#8-persistance-réseaux-et-health-checks)
9. [Tests automatiques et CI/CD](#9-tests-automatiques-et-cicd-bonus-3)
10. [Partie 2 et 3 : Docker et première application](#10-parties-2-et-3--docker-et-première-application)
11. [Sécurité](#11-sécurité-bonus)
12. [Livrables du sujet](#12-livrables-du-sujet)
13. [Arrêt et nettoyage](#13-arrêt-et-nettoyage)
14. [Équipe du projet](#14-équipe-du-projet)

---

## 1. Présentation du projet

Ce projet modernise l'infrastructure informatique d'une PME tunisienne spécialisée dans la vente en ligne de produits artisanaux (cosmétiques naturels, huiles essentielles, savons).

Il met en œuvre une architecture Cloud basée sur des **microservices conteneurisés avec Docker**, chacun disposant de sa **propre base PostgreSQL**, orchestrés par **Docker Compose** et validés par un pipeline **CI/CD GitHub Actions**.

### Activités bonus réalisées

| Bonus | Réalisation |
|---|---|
| **Bonus 1 : Base de données** | Une base **PostgreSQL 16** dans un conteneur Docker pour chaque microservice (`catalogue-db`, `commandes-db`, `notifications-db`). |
| **Bonus 2 : Docker Compose avancé** | Volumes persistants, variables d'environnement (fichier `.env`), deux réseaux personnalisés (`pme_net`, `db_net` privé), health checks et ordre de démarrage (`depends_on`). |
| **Bonus 3 : CI/CD** | Workflow GitHub Actions : tests `pytest`, construction des images Docker, audit des dépendances, scan Trivy, test d'intégration de toute la stack. |
| **Bonus complémentaire : passerelle Nginx** | Point d'entrée unique en **HTTPS** (certificat auto-signé), redirection HTTP vers HTTPS, microservices non exposés. |
| **Bonus complémentaire : sécurité** | Clé admin et jeton interne, limitation de débit, en-têtes de sécurité, conteneurs durcis, `pip-audit` et Trivy dans la CI (section 11). |

## 2. Architecture

![Architecture microservices](docs/architecture.png)

Schéma simplifié :

```text
        Internet ──► https://localhost (443)  /  http (80) → redirigé vers HTTPS
                          │
                   ┌──────▼───────┐
                   │ Nginx gateway│  HTTPS, limitation de débit, filtrage des routes
                   └──────┬───────┘
                          │
                    pme_net (réseau des microservices)
   ┌──────────────┐        ┌──────────────┐        ┌──────────────┐
   │  Catalogue   │◄───────│   Commandes  │───────►│ Notifications│
   │  :5001       │        │   :5002      │        │  :5003       │
   └──────┬───────┘        └──────┬───────┘        └──────┬───────┘
          │                       │                       │
          │        db_net (réseau privé, internal)        │
   ┌──────▼───────┐        ┌──────▼───────┐        ┌──────▼───────┐
   │ catalogue-db │        │ commandes-db │        │notifications-│
   │ PostgreSQL   │        │ PostgreSQL   │        │db PostgreSQL │
   └──────────────┘        └──────────────┘        └──────────────┘
```

| Microservice | Port interne | Base de données | Fonctionnalités |
|---|---:|---|---|
| Catalogue | 5001 | PostgreSQL `catalogue-db` | Gestion des produits, des prix et du stock |
| Commandes | 5002 | PostgreSQL `commandes-db` | Création et consultation des commandes |
| Notifications | 5003 | PostgreSQL `notifications-db` | Enregistrement et consultation des notifications |
| Passerelle Nginx | 80 / 443 | — | Point d'entrée unique, HTTPS, limitation de débit |

Les ports 5001 à 5003 ne sont **pas publiés** : tout passe par la passerelle Nginx (`https://localhost`). Les bases de données n'ont aucun port publié non plus.

### Communication entre les microservices

Lorsqu'un client passe une commande (`POST /orders`) :

1. Le service **Commandes** reçoit la commande (produit, quantité, e-mail).
2. Il contacte le service **Catalogue** (`GET /products/{id}`) pour vérifier le produit et le stock.
3. Il demande au Catalogue de **réserver** la quantité (`POST /products/{id}/reserve`, mise à jour atomique du stock, jeton interne).
4. Il enregistre la commande dans sa propre base PostgreSQL (en cas d'échec, le stock est restitué).
5. Il appelle le service **Notifications** (`POST /notify`, jeton interne) qui enregistre le message de confirmation.

Les services se joignent par leur nom sur le réseau Docker (par exemple `http://catalogue:5001`). Si Notifications est indisponible, la commande reste valide.

## 3. Technologies utilisées

- Python 3.12, Flask, Gunicorn (serveur WSGI de production)
- PostgreSQL 16 (driver `psycopg2`)
- Nginx (passerelle HTTPS)
- Docker, Docker Compose, volumes et réseaux Docker
- pytest (38 tests automatiques)
- Git, GitHub, GitHub Actions, pip-audit, Trivy
- API REST (JSON)

## 4. Structure du dépôt

```text
cloud-pme-ebusiness/
│
├── .github/workflows/ci.yml      # Pipeline CI/CD (Bonus 3)
├── docker-compose.yml            # Orchestration des 7 conteneurs
├── .env.example                  # Modèle de configuration (copier en .env)
├── .gitignore
├── README.md
│
├── docs/                         # Schéma d'architecture et captures d'écran
│
├── mon-app/                      # Partie 3 : première application Docker
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── gateway/                      # Passerelle Nginx (HTTPS)
│   ├── Dockerfile
│   └── nginx.conf
│
├── catalogue/                    # Microservice Catalogue
│   ├── app.py
│   ├── requirements.txt
│   ├── requirements-dev.txt      # pytest
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── pytest.ini
│   └── tests/
│
├── commandes/                    # Microservice Commandes (même structure)
└── notifications/                # Microservice Notifications (même structure)
```

## 5. Installation et lancement

### Prérequis

- Docker Desktop installé et démarré
- Git installé

### Récupération du projet

```bash
git clone https://github.com/kmarhakim056-ftayma/cloud-pme-ebusiness.git
cd cloud-pme-ebusiness
```

### Configuration (optionnelle)

Le projet fonctionne sans configuration grâce aux valeurs par défaut. Pour personnaliser les identifiants PostgreSQL et les secrets :

```bash
cp .env.example .env        # Windows CMD / PowerShell : copy .env.example .env
```

Le fichier `.env` est ignoré par Git : les mots de passe ne sont jamais envoyés sur GitHub.

### Construction et démarrage

```bash
docker compose up -d --build
```

(Les lancements suivants peuvent utiliser simplement `docker compose up -d`.)

### Vérification

```bash
docker compose ps       # 7 conteneurs : passerelle + 3 services + 3 bases (healthy)
docker ps
docker compose logs
```

![docker ps](docs/02-docker-ps.png)

## 6. Démonstration rapide (5 minutes)

Sous Windows PowerShell, utiliser `curl.exe` (et non `curl`). L'option `-k` accepte le certificat auto-signé de démonstration.

**1. Consulter le catalogue** (public) :

```bash
curl -k https://localhost/products
```

**2. Passer une commande** (public) :

```bash
curl -k -X POST https://localhost/orders \
  -H "Content-Type: application/json" \
  -d '{"product_id":1,"quantity":2,"email":"client@test.tn"}'
```

PowerShell (écrire d'abord le JSON dans un fichier pour éviter les problèmes de guillemets) :

```powershell
'{"product_id":1,"quantity":2,"email":"client@test.tn"}' | Out-File -Encoding ascii order.json
curl.exe -k -X POST https://localhost/orders -H "Content-Type: application/json" --data-binary "@order.json"
```

**3. Vérifier la communication entre les microservices** :

```bash
# Le stock du produit 1 est passé de 100 à 98 (Commandes -> Catalogue)
curl -k https://localhost/products/1

# La notification a été enregistrée (Commandes -> Notifications)
curl -k https://localhost/notifications -H "X-API-Key: admin-dev-key"

# Le message apparaît dans les journaux du service Notifications
docker compose logs notifications --tail 5
```

> `POST /notify` est une route **interne** : elle n'est pas exposée par la passerelle (réponse 404 depuis l'extérieur). C'est le service Commandes qui l'appelle directement sur le réseau Docker, avec le jeton interne. La preuve de la communication se lit donc dans les journaux et dans `GET /notifications`.

**4. Voir les données dans la base PostgreSQL** :

```bash
docker exec -it commandes-db psql -U pme -d commandes -c "SELECT * FROM orders;"
```

| Catalogue | Commande | Communication |
|---|---|---|
| ![Catalogue](docs/03-catalogue.png) | ![Commande](docs/04-commande.png) | ![Communication](docs/05-communication.png) |

## 7. API REST

### Service Catalogue

| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/products` | Afficher tous les produits (public) |
| GET | `/products/<id>` | Afficher un produit (public) |
| POST | `/products` | Ajouter un produit (**clé admin** `X-API-Key`) |
| POST | `/products/<id>/reserve` | Réserver du stock (**interne**, jeton `X-Internal-Token`, bloqué par la passerelle) |
| POST | `/products/<id>/release` | Restaurer du stock (**interne**, bloqué par la passerelle) |
| GET | `/health` | État du service et de sa base |

Ajouter un produit (administrateur) :

```bash
curl -k -X POST https://localhost/products \
  -H "Content-Type: application/json" -H "X-API-Key: admin-dev-key" \
  -d '{"name":"Savon au miel","price":9.0,"stock":20}'
```

### Service Commandes

| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/orders` | Créer une commande (public) |
| GET | `/orders` | Consulter les commandes (**clé admin** : données personnelles) |
| GET | `/health` | État du service et de sa base |

```bash
curl -k https://localhost/orders -H "X-API-Key: admin-dev-key"
```

### Service Notifications

| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/notify` | Enregistrer une notification (**interne**, jeton `X-Internal-Token`, non exposé par la passerelle) |
| GET | `/notifications` | Consulter les notifications (**clé admin**) |
| GET | `/health` | État du service et de sa base |

### Passerelle

| Route | Rôle |
|---|---|
| `GET /health` (port 80) | Contrôle de santé de la passerelle |
| `GET /health/catalogue`, `/health/commandes`, `/health/notifications` | Santé de chaque service |

## 8. Persistance, réseaux et health checks

### Persistance (Bonus 1 et 2)

Chaque microservice possède sa propre base PostgreSQL, stockée dans un volume Docker nommé : `catalogue_pgdata`, `commandes_pgdata`, `notifications_pgdata`. Les données survivent à la suppression des conteneurs.

```bash
docker volume ls
docker compose down        # arrête sans supprimer les données
docker compose up -d       # les données sont toujours là
```

Attention : `docker compose down -v` supprime aussi les volumes et leurs données.

### Réseaux Docker (Bonus 2)

- `pme_net` : réseau des microservices et de la passerelle (communication par nom de service).
- `db_net` : réseau **privé** (`internal: true`) réservé aux bases de données. Les bases ne sont accessibles ni depuis la machine hôte ni depuis Internet.

### Health checks et ordre de démarrage

- Chaque base PostgreSQL est surveillée avec `pg_isready`.
- Chaque microservice expose `/health`, qui vérifie aussi la connexion à sa base.
- `depends_on` avec `condition: service_healthy` garantit l'ordre : bases, puis Catalogue et Notifications, puis Commandes, puis la passerelle.

## 9. Tests automatiques et CI/CD (Bonus 3)

### Lancer les tests en local

Les 38 tests (17 Catalogue, 11 Commandes, 10 Notifications) utilisent un vrai PostgreSQL. Démarrer une base de test :

```bash
docker run -d --name pg-test -p 5432:5432 \
  -e POSTGRES_USER=pme -e POSTGRES_PASSWORD=pme_password -e POSTGRES_DB=pme_test \
  postgres:16-alpine
```

Puis, pour chaque service :

```bash
cd catalogue
pip install -r requirements.txt -r requirements-dev.txt
DATABASE_URL=postgresql://pme:pme_password@localhost:5432/pme_test python -m pytest -v
```

PowerShell :

```powershell
$env:DATABASE_URL="postgresql://pme:pme_password@localhost:5432/pme_test"
python -m pytest -v
```

Nettoyage : `docker rm -f pg-test`

### Pipeline GitHub Actions

Le fichier `.github/workflows/ci.yml` se déclenche à chaque `push` et `pull request` sur `main` :

1. **tests** : `pytest` pour Catalogue, Commandes et Notifications (avec un service PostgreSQL).
2. **build** : construction des 5 images Docker (`mon-app`, `catalogue`, `commandes`, `notifications`, `gateway`).
3. **dependency-audit** : `pip-audit` recherche les failles connues dans les dépendances Python.
4. **image-scan** : **Trivy** analyse les 5 images Docker (rapport des failles graves).
5. **integration** : lance toute la stack avec Docker Compose, déroule un scénario de commande complet (stock, commande, notification) et vérifie la sécurité (redirection HTTPS, en-têtes, 401 sans clé, 201 avec la clé, routes internes en 403, ports des microservices fermés).

![Pipeline CI/CD](docs/06-ci-github-actions.png)

Le pipeline ne déploie pas encore chez un fournisseur Cloud : la livraison continue vers une plateforme de conteneurs managée est une évolution prévue.

## 10. Parties 2 et 3 : Docker et première application

### Partie 2 : environnement Docker

```bash
docker --version
docker run hello-world
```

### Partie 3 : première application (`mon-app`)

Une application Flask avec un Dockerfile (Gunicorn, utilisateur non root) :

```bash
cd mon-app
docker build -t mon-app .
docker run -p 8000:8000 mon-app
```

Accès : <http://localhost:8000> (page d'accueil) et <http://localhost:8000/api/info> (JSON).

> `mon-app` est indépendante de la stack Docker Compose (la stack n'utilise que les ports 80 et 443). Arrêter `mon-app` avec `Ctrl+C` une fois la vérification faite.

## 11. Sécurité (Bonus)

| Menace | Mesure | Où |
|---|---|---|
| Écoute du trafic | **HTTPS** (TLS 1.2/1.3), HSTS, redirection HTTP→HTTPS | `gateway/nginx.conf` |
| Abus / trop de requêtes | **Limitation de débit** : 10 req/s par IP (rafale 20), réponse 429 | `gateway/nginx.conf` |
| Détails techniques exposés | `server_tokens off`, en-têtes `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`, corps de requête limité | `gateway/nginx.conf` |
| Ajout de produits par un inconnu | **Clé admin** `X-API-Key` sur `POST /products` | `catalogue/app.py` |
| Fuite de données personnelles (e-mails) | Clé admin sur `GET /orders` et `GET /notifications` | `commandes/`, `notifications/` |
| Appel direct des routes internes | Blocage Nginx (403) **et** jeton interne `X-Internal-Token` sur `reserve`, `release`, `/notify` | `gateway/`, services |
| Contournement par les ports des services | Ports 5001 à 5003 **non publiés** | `docker-compose.yml` |
| Compromission d'un conteneur | Utilisateur non-root, `read_only`, `cap_drop: ALL`, `no-new-privileges` | `docker-compose.yml`, Dockerfiles |
| Failles connues | `pip-audit` (dépendances Python) et **Trivy** (images Docker) dans la CI | `.github/workflows/ci.yml` |

Les secrets se règlent dans le fichier `.env` (voir `.env.example`) : `ADMIN_API_KEY` et `INTERNAL_TOKEN`. Les valeurs par défaut (`admin-dev-key`, `internal-dev-token`) sont réservées à la démonstration : en production, utiliser des valeurs longues et aléatoires.

**Limites connues :** certificat auto-signé (en production : Let's Encrypt ou certificat du fournisseur Cloud), une seule clé admin partagée (une solution complète utiliserait des comptes et des jetons JWT), secrets dans `.env` (en production : gestionnaire de secrets du Cloud), bases PostgreSQL en conteneurs (en production : base managée DBaaS), notifications enregistrées mais aucun e-mail réel envoyé.

## 12. Livrables du sujet

| Livrable demandé | Où le trouver |
|---|---|
| Rapport PDF (analyse, tableaux, schémas, recommandations)  | Rapport PDF (analyse, tableaux, schémas, recommandations) | [Rapport_Mini-projet_Cloud.pdf](docs/Rapport_Mini-projet_Cloud.pdf) | 
| Dépôt GitHub complet | [Ce dépôt](https://github.com/kmarhakim056-ftayma/cloud-pme-ebusiness.git) |
| Dockerfile(s) | `mon-app/`, `catalogue/`, `commandes/`, `notifications/`, `gateway/` |
| `docker-compose.yml` | À la racine |
| Schéma d'architecture | Section 2 et `docs/architecture.png` |
| Captures d'écran (Docker Desktop, `docker ps`, application, communication) | Dossier `docs/` et rapport PDF |
| Vidéo de démonstration (5 à 10 min) | [Voir la vidéo](https://REMPLACER-PAR-LE-LIEN-DE-LA-VIDEO) |
| Bonus 1, 2, 3 | Sections 1, 8 et 9 |

## 13. Arrêt et nettoyage

```bash
docker compose down         # arrête et supprime les conteneurs (données conservées)
docker compose down -v      # supprime aussi les volumes (données effacées)
```

## 14. Équipe du projet

Projet réalisé dans le cadre du module Cloud Computing — 3ème année E-Business, ESC Sfax.

- Chaima Elloumi
- Kmar Hakim

Encadrant : M. Kais Loukil
