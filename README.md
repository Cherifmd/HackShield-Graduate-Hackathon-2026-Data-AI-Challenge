# VeriClaim · CELLUNOVA

[CI réussie : 52 tests sur runner, 52 dans Docker, évaluation 4/4 + 4/4, build et trois parcours navigateur](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48834454788) — commit de code vérifié `08fef7d`. Le parcours client, les validations, les modèles locaux et la présentation métier sont vérifiés ; les contrôles de modèles réels sont détaillés dans le journal.

Prototype de traitement traçable de **sinistres automobiles fictifs**, profil exclusif `HACKATHON_AXA`. Formulaire et devis deviennent des preuves ; le contrat est vérifié ; un arbitre isolé propose une décision ou une revue ; un projet de lettre PDF est généré.

**Équipe CELLUNOVA : CHERIF MADANI et FAYCAL NABIL.** [Présentation PDF](VISUELS_ARCHITECTURE_ET_PARCOURS.pdf) · [Vidéo de présentation — Google Drive, 6 min 05 s](https://drive.google.com/file/d/1qPOdH9pP-TocPMBc0Dznp8ktwIumafnI/view?usp=sharing) · [Rapport technique](docs/VeriClaim_CELLUNOVA_rapport_public.pdf).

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

Ouvrir **http://localhost:3000**. Créer un compte client fictif pour déposer et suivre ses propres dossiers. La police est sélectionnée dans le registre ; elle ne dépend pas du type d'accident déclaré. Un dossier incomplet est accepté.

La présentation utilise un vocabulaire métier, sans noms de modèles dans le parcours courant. Les informations techniques restent accessibles dans les détails et les relevés d'évaluation. Le [courrier de prise en charge](results/example-letter.pdf) illustre la présentation professionnelle : références, objet, montant après franchise et signature du service ; la mention de démonstration reste discrète en pied de page.

Pour le gestionnaire, récupérer le fichier privé créé au premier démarrage, sans afficher son contenu dans les logs :

```powershell
New-Item -ItemType Directory -Path .runtime -Force | Out-Null
docker compose cp api:/storage/manager-access.json .runtime/docker-manager-access.json
```

Ouvrir ce fichier localement pour se connecter, puis sélectionner un exemple et « Analyser le dossier ». Les étapes réelles s'affichent pendant l'exécution. Le gestionnaire peut demander un complément, corriger les faits dans une nouvelle révision et valider une proposition déterminée. Le client retrouve ensuite son PDF validé. Les révisions, analyses, validations et PDF précédents sont conservés. Aucun courrier réel n'est envoyé.

`scripts/start_demo.ps1` lance cette version sans modèles privés et récupère le fichier d'accès. `scripts/start_demo.ps1 -Full -Mode hybrid` lance la configuration multimodale lorsque les modèles décrits plus bas ont été préparés.

Web et API sont liés au loopback ; PostgreSQL reste interne. Pièces brutes et base utilisent des volumes distincts. `docker compose stop` préserve les volumes. Aucun workflow de déploiement Azure.

La préparation Azure est documentée dans un guide opérateur conservé localement hors du dépôt. Aucune ressource ni programmation d’arrêt n’a encore été créée.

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

Copier d'abord l'accès gestionnaire comme ci-dessus. Les tests navigateur vérifient décision, sources, PDF, revues et parcours client mobile avec complément, révision et approbation. Ils créent des comptes fictifs et des dossiers `CLM-E2E-*`. Les traces navigateur sont désactivées pour protéger les sessions. La CI prépare son propre compte de test et n'utilise aucun secret externe.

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

La vision locale mesure la qualité. YOLO pilote et Gemini ont produit des observations réelles sur pixels synthétiques. YOLO conserve les limites de validation VehiDE : précision 31,6 %, rappel 28 %, mAP50 25,6 %, mAP50-95 12,5 %, sans test photo indépendant fourni. La comparaison photo YOLO/Gemini/combinaison reste à réaliser. Les scores visuels ne déterminent ni coût, ni fraude, ni couverture.

Whisper Base, PaddleOCR mobile latin et E5 int8 ont des contrôles réels séparés, sur données synthétiques, dans `results/audio-smoke.json`, `results/audio-workflow-smoke.json`, `results/ocr-smoke.json` et `results/e5-smoke.json`. Ces contrôles d'intégration ne sont pas des benchmarks de voix ou de documents réels.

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
| APP_ACCESS_TOKEN | Accès gestionnaire pour scripts via Bearer ; jamais injecté par le proxy web |
| E5_MODEL_PATH | multilingual-e5-small local ; repli lexical si absent |
| AUDIO_MODE / WHISPER_MODEL_PATH | local + modèle existant ; sinon audio désactivé |
| PADDLE_OCR_ENABLED / PADDLE_API_URL | OCR facultatif via service Paddle local interne |
| YOLO_WEIGHTS_PATH / YOLO_WEIGHTS_SHA256 | Poids privés et empreinte attendue |
| YOLO_ORIGIN_APPROVED | true seulement après contrôle de provenance |

Pour mesurer l'hybride sans changer la démo : `docker compose exec -T api python -m app.evaluate --mode hybrid --output /results/hybrid`. Les pièces du kit sont autorisées ; un dépôt client n'est transmis à Gemini que si les deux attestations « données fictives » et « consentement distant » sont présentes. Sans consentement, le traitement reste local. Aucun dataset tiers envoyé sans droits. Tokens observés, coût facturé non supposé ; CPU/électricité non mesurés.

Les comptes clients et gestionnaires utilisent des sessions serveur de 12 h, un cookie HttpOnly SameSite Strict et des mots de passe scrypt. L'accès aux dossiers et pièces est contrôlé par propriétaire. Le proxy ne fournit aucun privilège partagé. Le consentement distant est réinitialisé à chaque révision, y compris pour un exemple du kit complété par de nouvelles pièces. SSO, gestion d'organisations, récupération de compte, durcissement Internet et validation réglementaire restent hors de cette démonstration locale. Aucun port n'est publié hors loopback.

## Modèles locaux facultatifs

Les modèles ne sont jamais récupérés au démarrage. La préparation est explicite, les fichiers sont exclus de Git et des images Docker ; seuls manifestes, révisions et empreintes sont publics.

```powershell
.venv\Scripts\python scripts/prepare_audio_model.py
.venv\Scripts\python scripts/prepare_e5_model.py
.venv\Scripts\python scripts/prepare_ocr_models.py
./scripts/start_demo.ps1 -Full -Mode hybrid
```

Le mode complet requiert aussi les poids YOLO privés existants. Sans clé Gemini, choisir `-Mode local`. Les modèles audio, recherche et OCR représentent environ 296 Mo de fichiers ; leurs environnements ajoutent de l'espace disque. Paddle est isolé dans un quatrième service local, sur réseau privé sans port publié, car ses contraintes NumPy diffèrent du serveur principal. Concurrence bornée et inférence CPU ; aucune ressource Azure.

Pour rejouer les contrôles optionnels : installer `backend/requirements-audio.lock` et `pypdfium2==5.15.2` dans l'environnement Python local, puis générer le WAV synthétique avec `scripts/create_synthetic_audio.ps1` (voix Windows Hortense) et exécuter les scripts `smoke_audio.py`, `smoke_portal_modalities.py`, `smoke_ocr.py`, `smoke_e5.py`, `smoke_complete_journey.py`, avec `$env:PYTHONPATH='backend'`. Les scripts API utilisent le fichier d'accès Docker privé. Le dernier prépare un dossier réutilisable dans `.runtime/demo-client/` avec ses pièces et un PDF validé.

L'audio est plafonné à 180 secondes. Une transcription est une hypothèse horodatée à confirmer ; une contradiction avec le formulaire provoque une revue humaine sans score de fraude acoustique. Une photo de devis est analysée comme document ; les lignes et polygones OCR restent consultables. Un score OCR minimum de page inférieur à 0,90 empêche le chiffrage automatique. Ce seuil heuristique n'est pas calibré.

Le RAG combine BM25 et l'export officiel E5 quantifié ONNX, avec préfixes query/passage, moyenne masquée, normalisation et fusion RRF. Les cinq clauses sont toujours examinées. Une seule famille contractuelle HACKATHON_AXA est supportée ; identifiant et version de contrat doivent correspondre à la police. Importer et interpréter arbitrairement de nouveaux contrats reste à construire. pgvector est installé, sans gain vectoriel en base revendiqué.

## YOLO dans Colab

[Notebook autonome](ml/train_yolo.ipynb) : versions épinglées, graine 42, GPU gratuit, inspection VIA, conversion testée, contrôles des groupes et du test isolé, 20 superpositions, une époque de contrôle, entraînement et sauvegardes privées. Le pilote fourni par Cherif est intégré ; son manifeste ne permet pas de certifier un test indépendant ni la séparation par véhicule. Voir [le relevé YOLO](docs/yolo-pilot.md).

Pour une future version annoncée par Cherif : vérifier best.pt sélectionné sur validation, metrics.json du test isolé, courbes, manifeste, licences et SHA-256. Le modèle actuel reste actif jusque-là. Aucun score YOLO ne représente coût, fraude ou couverture. Photos et poids non publiés automatiquement.

Pour les poids privés contrôlés : conserver best.pt dans `models/yolo/VeriClaim_YOLO_pilot`, renseigner empreinte et provenance. `compose.models.yaml` construit l'image vision et monte les poids **en lecture seule** sous `/models`. En Python direct, utiliser `backend/requirements-vision.lock`. Paddle dispose de son environnement isolé ; ne pas mélanger ses dépendances avec celles du serveur principal. Les modèles sont facultatifs pour la chaîne formulaire + texte + contrat.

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

Le [README original du kit](docs/README-kit-original.md) est conservé ; les autres documents et données d'origine sont inchangés. Le rapport public présente les noms des deux membres avec leur autorisation ; les e-mails et accès restent privés. La version organisateurs attend les e-mails et un canal privé ; répétition orale de six minutes à faire par l'équipe.

**Hébergement cible sur VPS : configuration et recette distante gérées séparément. Aucun déploiement effectué par cette procédure.**
