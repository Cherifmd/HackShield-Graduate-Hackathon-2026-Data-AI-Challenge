# VeriClaim · CELLUNOVA

[CI GitHub réussie : tests, build, Docker et navigateur](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48662668144) — commit de code vérifié `1836cf9`.

Prototype de traitement traçable de **sinistres automobiles fictifs**, profil exclusif `HACKATHON_AXA`. Formulaire et devis deviennent des preuves ; le contrat est vérifié ; un arbitre isolé propose une décision ou une revue ; un projet de lettre PDF est généré.

**Branche publiée et vérifiée : `BRANCH_CELLUNOVA`** dans le [fork Cherifmd](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/tree/BRANCH_CELLUNOVA). Aucun push central, PR centrale ni fusion dans main. L'e-mail AXA du 9 décembre prime sur COLLABORATION.md. Livraison préparée avant le **11 décembre 2026 à 00 h, Africa/Casablanca**, interprétation conservatrice de « December 11th at midnight ».

## Lancer la démonstration

Prérequis validés : Docker Desktop, moteur Linux, Compose récent ; 16 Go de RAM recommandés. Aucune clé ni poids ne sont requis pour la chaîne locale.

```powershell
git clone --branch BRANCH_CELLUNOVA https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge.git
Set-Location HackShield-Graduate-Hackathon-2026-Data-AI-Challenge
docker compose config --quiet
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://localhost:8000/health
```

Ouvrir **http://localhost:3000**. Choisir un exemple puis « Analyser le dossier » : le vrai pipeline est exécuté. Les sources sont consultables, les preuves cliquables et le projet PDF téléchargeable. Une correction humaine conserve la décision initiale.

Web et API sont liés au loopback ; PostgreSQL reste interne. Pièces brutes et base utilisent des volumes distincts. `docker compose stop` préserve les volumes. Aucun workflow de déploiement et aucune commande Azure.

## Tests et mesures

```powershell
docker compose exec -T api python -m pytest -q
docker compose exec -T api python -m app.evaluate --output /results
```

`./results` est monté dans `/results`. Seul le banc de test/évaluation lit les corrigés ; ni API, ni extracteur, ni arbitre n'y accède.

Sur Linux, le dossier monté conserve les permissions du compte hôte. Exécuter l'évaluation avec son UID/GID pour écrire les résultats sans changer leur propriétaire ni les permissions du dépôt :

```bash
docker compose exec -T --user "$(id -u):$(id -g)" api python -m app.evaluate --output /results
```

La CI utilise cette variante ; le serveur API conserve son utilisateur non privilégié.

```powershell
Set-Location frontend
npm ci
npx playwright install chromium
npx playwright test
```

Les tests navigateur vérifient décision, sources, PDF, pièces manquantes, revue spécialisée et dépôt incomplet sur mobile. Ils créent des cas fictifs `CLM-E2E-*`. La CI exécute tests, évaluation, build, santé Docker et navigateur sans secret, sans déploiement.

Une copie propre sans `.env`, caches ni poids se prépare avec `python scripts/prepare_clean_copy.py`. Son chemin est dans `.runtime/clean-copy.json`. Depuis cette copie : `docker compose -p vericlaim-repro -f compose.yaml -f compose.repro.yaml up --build -d`, puis les mêmes commandes `exec` avec les mêmes options Compose. L'override utilise 13000 / 18000 pour préserver la démo principale sur 3000 / 8000 ; aucun volume utilisateur n'est supprimé.

## Résultats et limites

| Cas | Décision / route | Justification |
|---|---|---|
| 001 | covered / automatic | 1 850 − 300 = **1 550 EUR**, C-01 / C-05 |
| 002 | undetermined / human_review | Devis absent, C-03, risque **inconnu** |
| 003 | undetermined / fraud_review | 18 vs 25 novembre ; 1 850 vs 9 800 EUR ; C-01 / C-04 |
| 004 | not_covered / automatic | Panne sans collision assurée, C-02 |

Quatre cas publics et quatre variantes séparées ont été exécutés. Les effectifs, latences, citations, extraction et erreurs sont dans [results/metrics.json](results/metrics.json). Mesures Windows, Docker et hybride séparées. Ces petits jeux synthétiques ne prouvent pas la généralisation ; les trois références de devis publiques réutilisent un seul document.

`sample-claim` est traité en **revue humaine** : dates de validité absentes de la police intégrée. Le devis carrosserie de 004 est potentiellement hors sujet pour une panne moteur et ne produit pas de faux signal financier. Le risque est un indice de contradictions, sans label de fraude avérée ni calibration probabiliste.

La vision locale mesure la qualité ; aucun dommage n'est inventé. SVG : Cairo fonctionne dans Docker mais peut manquer en Python Windows direct. Gemini a réussi des appels synthétiques réels. YOLO et la comparaison photo YOLO/Gemini/combinaison restent non mesurés tant que les sorties Colab et les droits ne sont pas vérifiés. OCR, Whisper et E5 sont des adaptateurs optionnels, sans benchmark de modèles réels par défaut.

Voir [architecture](docs/architecture-implementation.md), [règles et protocole](docs/rules-and-evaluation.md), [licences](docs/licenses-and-models.md), [rapport public PDF](docs/VeriClaim_CELLUNOVA_rapport_public.pdf), [démo de six minutes](docs/demo-6-minutes.md) et [journal](docs/progress.md).

## Configuration privée au moment utile

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
git check-ignore .env
git ls-files -- .env
```

Premier contrôle : `.env`. Second : aucune sortie. Aucun secret dans le chat, le client, les logs, les captures ou le PDF ; secrets et poids exclus du build et de Git. Aucun abonnement ou fallback payant automatique.

| Variable | Usage |
|---|---|
| APP_PROFILE | HACKATHON_AXA uniquement |
| APP_MODE | local par défaut ; hybrid pour Gemini |
| GEMINI_API_KEY | Secret serveur requis seulement pour appel réel |
| GEMINI_MODEL | gemini-3.5-flash-lite, succès vérifié ; aucun changement automatique |
| APP_ACCESS_TOKEN | Protection optionnelle API locale, injectée par le proxy serveur |
| E5_MODEL_PATH | multilingual-e5-small local ; repli lexical si absent |
| AUDIO_MODE / WHISPER_MODEL_PATH | local + modèle existant ; sinon audio désactivé |
| PADDLE_OCR_ENABLED / PADDLE_MODEL_PATH | OCR facultatif, modèle local nécessaire |
| YOLO_WEIGHTS_PATH / YOLO_WEIGHTS_SHA256 | Poids privés et empreinte attendue |
| YOLO_ORIGIN_APPROVED | true seulement après contrôle de provenance |

Pour mesurer l'hybride sans changer la démo : `docker compose exec -T api python -m app.evaluate --mode hybrid --output /results/hybrid`. Seules les pièces synthétiques autorisées sont transmises. Les dépôts utilisateurs restent locaux ; aucun dataset tiers envoyé sans droits. Les tokens sont observés, le coût facturé au compte n'est pas supposé. Coût API local nul ; CPU/électricité non mesurés.

La démonstration partage un rôle gestionnaire local. Un token API ne remplace pas une authentification web multi-utilisateur : l'ouverture publique et la séparation des organisations restent à concevoir avec le déploiement distinct. Ne pas exposer ces ports publiquement en l'état.

## YOLO dans Colab

[Notebook autonome](ml/train_yolo.ipynb) : versions épinglées, graine 42, GPU gratuit, inspection VIA, conversion testée, groupes véhicules vérifiés, test isolé, 20 superpositions, une époque de contrôle, entraînement et sauvegardes privées. Cherif a lancé l'entraînement ; les sorties restent à inspecter.

Après la fin : vérifier best.pt sélectionné sur validation, metrics.json du test isolé, courbes, manifeste des partitions, licences et SHA-256. Aucun score YOLO ne représente coût, fraude ou couverture. Photos et poids non publiés automatiquement.

Pour des poids privés contrôlés : installer les dépendances facultatives dans un environnement adapté, conserver best.pt dans `models/yolo/VeriClaim_YOLO_pilot`, renseigner empreinte et provenance. `compose.models.yaml` prévoit un montage **en lecture seule** sous `/models`. L'image de base n'inclut pas Ultralytics : construire une image optionnelle ou utiliser Python direct après `pip install -r backend/requirements-optional.txt`. Ces paquets lourds ne sont pas nécessaires pour la chaîne documentaire.

## Sans Docker

Python 3.13 et Node 22 ont été vérifiés.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.lock
.venv\Scripts\python -m pytest -q
$env:PYTHONPATH='backend'
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Dans un second PowerShell :

```powershell
Set-Location frontend
npm ci
npm run build
npm run start -- --hostname 127.0.0.1
```

SQLite utilise `.runtime` hors Compose. Les tests Windows choisissent un nouveau répertoire temporaire local pour éviter les ACL du répertoire global.

## Dépannage et livraison

- Docker absent : lancer Docker Desktop en mode Linux, puis `docker compose up --build -d`.
- Modèle API indisponible : conserver local ; le contrôle fournisseur ne publie ni clé ni corps de réponse.
- Dossier incomplet : réception acceptée, demande de pièces raisonnables ; ni CIN ni audio systématiques.
- Une nouvelle analyse ajoute une version ; une correction n'écrase pas l'initial.

Le [README original du kit](docs/README-kit-original.md) est conservé ; les autres documents et données d'origine sont inchangés. Le rapport public exclut les coordonnées. La version organisateurs attend les noms/e-mails et un canal privé ; répétition orale de six minutes à faire par l'équipe.

**Arrêt avant Azure : aucune ressource cloud créée.**
