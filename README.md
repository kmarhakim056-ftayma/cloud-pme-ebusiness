# Cloud PME E-Business — Architecture Microservices

![CI/CD](https://github.com/kmarhakim056-ftayma/cloud-pme-ebusiness/actions/workflows/ci.yml/badge.svg)

## 1. Présentation du projet

Ce projet consiste à moderniser l'infrastructure informatique d'une PME tunisienne spécialisée dans la vente de produits artisanaux (cosmétiques naturels, huiles essentielles, savons).

Il met en œuvre une architecture Cloud basée sur des **microservices conteneurisés avec Docker**, chacun disposant de sa **propre base PostgreSQL**, orchestrés par **Docker Compose** et validés par un pipeline **CI/CD GitHub Actions**.

### Activités bonus réalisées

| Bonus | Réalisation |
|---|---|
| **Bonus 1 : Base de données** | Une base **PostgreSQL 16** dans un conteneur Docker pour chaque microservice (`catalogue-db`, `commandes-db`, `notifications-db`). |
| **Bonus 2 : Docker Compose avancé** | Volumes persistants, variables d'environnement (fichier `.env`), deux réseaux personnalisés (`pme_net`, `db_net` privé), health checks et ordre de démarrage (`depends_on`). |
| **Bonus 3 : CI/CD** | Workflow GitHub Actions : tests `pytest`, construction des images Docker, test d'intégration de toute la stack. |
| **Bonus Passerelle Nginx** | Point d'entrée unique en **HTTPS** (certificat auto-signé), redirection HTTP→HTTPS, microservices non exposés. |
| **Bonus Sécurité** | Clé admin et jeton interne, limitation de débit, en-têtes de sécurité, conteneurs durcis, scan `pip-audit` et Trivy dans la CI (voir section 12). |

## 2. Architecture du projet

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

Les ports 5001 à 5003 ne sont **plus publiés** : tout passe par la passerelle Nginx (`https://localhost`).

Une première application Flask est également présente dans le dossier `mon-app` (Partie 3 du projet).

### Communication entre les microservices

Lorsqu'un client passe une commande :

1. Le service Commandes reçoit les informations de la commande.
2. Il contacte le service Catalogue pour vérifier le produit.
3. Il vérifie la disponibilité du stock.
4. Le service Catalogue réserve la quantité demandée (mise à jour atomique du stock).
5. Le service Commandes enregistre la commande dans sa base PostgreSQL.
6. Le service Notifications enregistre une notification de confirmation.

## 3. Technologies utilisées

- Python 3.12, Flask, Gunicorn (serveur WSGI de production)
- PostgreSQL 16 (driver `psycopg2`)
- Docker, Docker Compose, volumes et réseaux Docker
- pytest (tests automatiques)
- Git, GitHub, GitHub Actions
- API REST

## 4. Structure du projet

```text
cloud-pme-ebusiness/
│
├── .github/workflows/ci.yml      # Pipeline CI/CD (Bonus 3)
│
├── mon-app/                      # Partie 3
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── catalogue/
│   ├── app.py
│   ├── requirements.txt
│   ├── requirements-dev.txt      # pytest
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── pytest.ini
│   └── tests/
│
├── commandes/                    # même structure
├── notifications/                # même structure
│
├── docker-compose.yml
├── .env.example                  # modèle de configuration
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

### Configuration (optionnelle)

Le projet fonctionne sans configuration grâce aux valeurs par défaut. Pour personnaliser les identifiants PostgreSQL :

```bash
cp .env.example .env        # Windows CMD : copy .env.example .env
```

Le fichier `.env` est ignoré par Git : les mots de passe ne sont jamais envoyés sur GitHub.

### Construction et démarrage

```bash
docker compose up -d --build
```

### Vérification

```bash
docker compose ps       # 7 conteneurs : passerelle + 3 services + 3 bases (Healthy)
docker ps
docker compose logs
```

## 6. API REST et tests manuels

### Service Catalogue

| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/products` | Afficher tous les produits (public) |
| GET | `/products/<id>` | Afficher un produit (public) |
| POST | `/products` | Ajouter un produit (**clé admin** `X-API-Key`) |
| POST | `/products/<id>/reserve` | Réserver du stock (**interne**, jeton `X-Internal-Token`, bloqué par la passerelle) |
| POST | `/products/<id>/release` | Restaurer du stock (**interne**, bloqué par la passerelle) |
| GET | `/health` | Vérifier l'état du service et de sa base |

```text
https://localhost/products
```

Ajouter un produit (réservé à l'administrateur) :

```bash
curl -k -X POST https://localhost/products \
  -H "Content-Type: application/json" -H "X-API-Key: admin-dev-key" \
  -d '{"name":"Savon au miel","price":9.0,"stock":20}'
```

> `-k` accepte le certificat auto-signé de démonstration. PowerShell : utiliser `curl.exe`.

### Service Commandes

| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/orders` | Créer une commande (public) |
| GET | `/orders` | Consulter les commandes (**clé admin** : données personnelles) |
| GET | `/health` | Vérifier l'état du service et de sa base |

PowerShell :

```powershell
Invoke-RestMethod -Method Post `
-Uri https://localhost/orders `
-ContentType "application/json" `
-Body '{"product_id":1,"quantity":2,"email":"client@test.tn"}' `
-SkipCertificateCheck
```

Linux / macOS / Git Bash :

```bash
curl -k -X POST https://localhost/orders \
  -H "Content-Type: application/json" \
  -d '{"product_id":1,"quantity":2,"email":"client@test.tn"}'

# Consulter les commandes (administrateur)
curl -k https://localhost/orders -H "X-API-Key: admin-dev-key"
```

### Service Notifications

| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/notify` | Enregistrer une notification (**interne**, jeton `X-Internal-Token`, non exposé par la passerelle) |
| GET | `/notifications` | Consulter les notifications (**clé admin**) |
| GET | `/health` | Vérifier l'état du service et de sa base |

```bash
curl -k https://localhost/notifications -H "X-API-Key: admin-dev-key"
```

## 7. Persistance des données (Bonus 1 et 2)

Chaque microservice possède sa propre base PostgreSQL, stockée dans un volume Docker nommé :

- `catalogue_pgdata`
- `commandes_pgdata`
- `notifications_pgdata`

Les volumes conservent les données même après la suppression des conteneurs.

```bash
docker volume ls
docker compose down        # arrête sans supprimer les données
docker compose up -d       # les données sont toujours là
```

Attention : `docker compose down -v` supprime aussi les volumes et leurs données.

Consulter directement une base :

```bash
docker exec -it commandes-db psql -U pme -d commandes -c "SELECT * FROM orders;"
```

## 8. Réseaux Docker (Bonus 2)

- `pme_net` : réseau des microservices (communication par nom de service, ex. `http://catalogue:5001`).
- `db_net` : réseau **privé** (`internal: true`) réservé aux bases de données. Les bases ne publient aucun port : elles ne sont pas accessibles depuis la machine hôte ni depuis Internet.

## 9. Health checks et ordre de démarrage

- Chaque base PostgreSQL est surveillée avec `pg_isready`.
- Chaque microservice expose `/health`, qui vérifie aussi la connexion à sa base.
- `depends_on` avec `condition: service_healthy` garantit l'ordre : bases → Catalogue et Notifications → Commandes.

## 10. Tests automatiques et CI/CD (Bonus 3)

### Lancer les tests en local

Les tests utilisent un vrai PostgreSQL. Démarrer une base de test :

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

1. **tests** : exécute `pytest` pour Catalogue, Commandes et Notifications (avec un service PostgreSQL).
2. **build** : construit les 5 images Docker (`mon-app`, `catalogue`, `commandes`, `notifications`, `gateway`).
3. **dependency-audit** : `pip-audit` recherche les failles connues dans les dépendances Python.
4. **image-scan** : **Trivy** analyse les 5 images Docker (rapport des failles graves).
5. **integration** : lance toute la stack avec Docker Compose, puis déroule un scénario de commande complet (stock, commande, notification) et vérifie la sécurité : redirection HTTPS, en-têtes, refus 401 sans clé, 201 avec la clé, routes internes en 403, ports des microservices fermés.

## 11. Première application Docker — Partie 3

```bash
cd mon-app
docker build -t mon-app .
docker run -p 8000:8000 mon-app
```

Accès : `http://localhost:8000`

## 12. Sécurité (Bonus)

| Menace | Mesure | Où |
|---|---|---|
| Écoute du trafic | **HTTPS** (TLS 1.2/1.3), HSTS, redirection HTTP→HTTPS | `gateway/nginx.conf` |
| Abus / trop de requêtes | **Limitation de débit** : 10 req/s par IP (rafale 20), réponse 429 | `gateway/nginx.conf` |
| Détails techniques exposés | `server_tokens off`, en-têtes `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`, corps de requête limité | `gateway/nginx.conf` |
| Ajout de produits par un inconnu | **Clé admin** `X-API-Key` sur `POST /products` | `catalogue/app.py` |
| Fuite de données personnelles (e-mails) | Clé admin sur `GET /orders` et `GET /notifications` | `commandes/`, `notifications/` |
| Appel direct des routes internes | Blocage Nginx (403) **et** jeton interne `X-Internal-Token` sur `reserve`, `release`, `/notify` | `gateway/`, services |
| Contournement par les ports des services | Ports 5001 à 5003 **non publiés** : seule la passerelle est exposée | `docker-compose.yml` |
| Compromission d'un conteneur | Utilisateur non-root, `read_only`, `cap_drop: ALL`, `no-new-privileges` | `docker-compose.yml`, Dockerfiles |
| Failles connues | `pip-audit` (dépendances Python) et **Trivy** (images Docker) dans la CI | `.github/workflows/ci.yml` |

Les secrets se règlent dans le fichier `.env` (voir `.env.example`) : `ADMIN_API_KEY` et `INTERNAL_TOKEN`. Les valeurs par défaut sont réservées à la démonstration : en production, utiliser des valeurs longues et aléatoires.

**Limites connues :** certificat auto-signé (en production : Let's Encrypt ou certificat du fournisseur Cloud), une seule clé admin partagée (une solution complète utiliserait des comptes et des jetons JWT), secrets dans `.env` (en production : gestionnaire de secrets du Cloud).

## 13. Migration depuis la version SQLite

Les anciens volumes `catalogue_data`, `commandes_data` et `notifications_data` ne sont plus utilisés. Pour les supprimer :

```bash
docker compose down -v
docker volume rm catalogue_data commandes_data notifications_data
```

## 14. Arrêt du projet

```bash
docker compose down
```

## 15. Équipe du projet

Projet réalisé dans le cadre du module Cloud Computing — 3ème année E-Business, ESC Sfax.

Encadrant : M. Kais Loukil
