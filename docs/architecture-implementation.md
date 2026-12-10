# Architecture livrée — CELLUNOVA

Le profil `HACKATHON_AXA` est le seul accepté. Les sinistres et l'assureur sont fictifs. Le coordinateur est du code Python ; aucun modèle ne choisit les contrôles.

```mermaid
flowchart TD
  UI[Next.js · interface française] --> Proxy[Proxy serveur · aucun secret client]
  Proxy --> API[FastAPI · réception et suivi]
  API --> Ingestion[Signatures · limites · SHA-256 · chemins autorisés]
  Ingestion --> Form[Formulaire Pydantic]
  Ingestion --> Pieces[Processus de pièces · concurrence 2 · délai dur]
  Pieces --> Docs[TXT / PDF · OCR optionnel]
  Pieces --> Vision[Qualité pixels · Gemini / YOLO optionnels]
  Pieces --> Audio[Whisper local optionnel]
  Form --> Store[Snapshot EvidenceStore validé]
  Docs --> Store
  Vision --> Store
  Audio --> Store
  Contract[C-01 à C-05 · BM25 · E5 local optionnel] --> Store
  Store --> Compare[Comparaisons partagées · cohérence et risque]
  Compare --> Blind[Arbitre pur · snapshot seul]
  Blind --> Validate[Validation citations et montants]
  Validate --> Decision[Décision ou revue humaine]
  Decision --> Letter[Jinja2 / ReportLab · projet PDF]
  API --> DB[(PostgreSQL / pgvector · réseau interne)]
  API --> Raw[(Pièces brutes · volume privé)]
```

Les données synthétiques d'origine restent inchangées. Les examples sont copiés dans un volume brut, puis traités réellement. Le chargement est idempotent. Les dépôts utilisateurs ne peuvent pas pointer vers un fichier serveur : seules leurs pièces multipart deviennent des références autorisées. Le nom de fichier ou l'identifiant de dossier n'intervient jamais dans une règle de décision.

`backend/app/arbiter.py` importe seulement les modèles et la bibliothèque standard. Il ne lit ni base, ni pièce, ni corrigé. Un test le rejoue dans un processus séparé dont l'audit interdit les ouvertures de fichiers et le réseau. Le même résultat est attendu. Les lettres passent à nouveau le contrôle des citations et du montant.

Chaque analyse a un `run_id` et un snapshot immuable. Les exécutions et corrections sont ajoutées, sans remplacement de la décision initiale. PostgreSQL est utilisé dans Compose ; SQLite permet l'exécution Python directe. La migration initialise pgvector, mais aucun bénéfice vectoriel en base n'est revendiqué : le contrat de cinq clauses tient en mémoire.

Le RAG conserve les sections, leur hash de version et leurs références. BM25 fonctionne sans modèle. Un chemin E5 local permet d'ajouter multilingual-e5-small, avec préfixes query/passage, embeddings normalisés et fusion RRF (constante 60). Son indisponibilité conserve la recherche BM25. Les cinq clauses sont toutes examinées même si mal classées. Aucune décision n'est inférée du seul rang de recherche.

## Sûreté et erreurs

Les fichiers ont une limite de 10 Mio, le dossier de 30 Mio, avec 12 pièces, 20 pages PDF et 16 millions de pixels maximum. Les SVG refusent scripts, liens, ressources et entités externes ; tous les textes visibles, titres et descriptions sont retirés avant rasterisation. Aucun nom ou texte de SVG ne sert de vérité de dommage.

L'interface locale est liée à `127.0.0.1`, sans port PostgreSQL publié. Le mode démonstration partage un rôle gestionnaire local. `APP_ACCESS_TOKEN` peut protéger l'API ; le proxy serveur l'ajoute sans l'exposer au client. Ce n'est pas une application multi-utilisateur publique : authentification web complète et séparation des organisations restent hors périmètre local et doivent être ajoutées avec le déploiement séparé.

Les états `invalid_input`, `low_quality`, `extraction_failed`, `citation_invalid`, `needs_human_review` sont testés ou rendus visibles. Chaque agent expose durée, modèle, version, erreurs et tentatives. Un échec transitoire permet une seule reprise ; un processus bloqué est terminé. Les pièces sont traitées en parallèle, avec concurrence maximale 2. Un modèle absent produit une limite explicite, jamais un dommage inventé.

## État des modalités

| Fonction | État vérifié |
|---|---|
| Formulaire / police | Fonctionnel, deux formats du kit |
| TXT et PDF avec texte | Extraction et tests réels locaux |
| PDF scanné / PaddleOCR | Adaptateur optionnel ; poids OCR absents, non mesuré |
| Qualité JPEG/PNG/SVG | Heuristiques pixels ; Cairo fonctionne dans Docker |
| Gemini Flash-Lite | Appel synthétique réel réussi ; mode hybride configurable |
| YOLO | Notebook testé et intégration par empreinte préparée ; sorties d'entraînement attendues |
| Audio | Adaptateur Faster-Whisper local ; désactivé sans modèle, non mesuré |
| HEIC | Non activé ; validation du socle prioritaire |
| E5 | Adaptateur local et repli testés ; poids denses non mesurés |
| CatBoost | Expérience facultative non entreprise ; pas de labels de fraude comparables |

Pour une photo de devis, la réception est possible ; sans OCR/modèle documentaire exploitable, le chiffrage reste indéterminé. La catégorie visuelle d'un modèle n'est pas une extraction financière fiable. La combinaison YOLO/Gemini n'est pas utilisée pour inventer une vérité sur un dommage.
