# Architecture livrée — CELLUNOVA

Le profil `HACKATHON_AXA` est le seul accepté. Les sinistres et l'assureur sont fictifs. Le coordinateur est du code Python ; aucun modèle ne choisit les contrôles.

```mermaid
flowchart TD
  UI[Next.js · interface française] --> Proxy[Proxy serveur · aucun secret client]
  Proxy --> API[FastAPI · sessions client et gestionnaire]
  API --> Ownership[Propriété des dossiers · registre de polices]
  Ownership --> Jobs[File persistante · worker unique · événements]
  API --> Ingestion[Signatures · limites · SHA-256 · chemins autorisés]
  Ingestion --> Form[Formulaire Pydantic]
  Ingestion --> Pieces[Processus de pièces · concurrence 2 · délai dur]
  Pieces --> Docs[TXT / PDF · Paddle OCR local interne]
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
  Decision --> Review[Complément · révision · validation gestionnaire]
  Review --> Letter[Jinja2 / ReportLab · PDF client versionné]
  API --> DB[(PostgreSQL / pgvector · réseau interne)]
  API --> Raw[(Pièces brutes · volume privé)]
```

Les données synthétiques d'origine restent inchangées. Les examples sont copiés dans un volume brut, puis traités réellement. Le chargement est idempotent. Les dépôts utilisateurs ne peuvent pas pointer vers un fichier serveur : seules leurs pièces multipart deviennent des références autorisées. Le nom de fichier ou l'identifiant de dossier n'intervient jamais dans une règle de décision.

Le [schéma de l’analyse visuelle](assets/architecture-vision.png), également disponible en [SVG](assets/architecture-vision.svg), retranscrit le schéma fourni par l’équipe dans la conversation. Il figure dans le rapport. La « comparaison des résultats » représente l’examen des observations distinctes, sans fusion apprise ni accord chiffré YOLO/Gemini. L’arbitre aveugle reste une étape indépendante après les contrôles de cohérence ; les sorties visuelles ne calculent ni coût, ni fraude, ni garantie.

`backend/app/arbiter.py` importe seulement les modèles et la bibliothèque standard. Il ne lit ni base, ni pièce, ni corrigé. Un test le rejoue dans un processus séparé dont l'audit interdit les ouvertures de fichiers et le réseau. Le même résultat est attendu. Les lettres passent à nouveau le contrôle des citations et du montant.

Chaque analyse a un `run_id` et un snapshot immuable. La migration 002 ajoute utilisateurs, sessions, registre de polices, propriété, révisions, travaux, événements, demandes de complément et validations. Le client sélectionne sa police et ne peut pas modifier ses garanties. Un complément ou une correction crée une nouvelle révision, avec contrôle de version et conservation des pièces antérieures. Une validation porte sur le dernier run de la révision actuelle ; elle est impossible pendant une analyse ou pour une proposition indéterminée. Le PDF validé est construit à partir de cette validation immuable. PostgreSQL est utilisé dans Compose ; SQLite permet l'exécution Python directe. pgvector est installé, sans bénéfice vectoriel en base revendiqué.

Un worker local traite un travail à la fois. Les pièces indépendantes restent limitées à deux processus. La file est persistante, les soumissions concurrentes sont dédupliquées, et un travail interrompu est repris une fois après redémarrage. Les événements observés alimentent le suivi dans l'interface ; aucune progression numérique fictive. Le tableau opérationnel présente les 100 derniers travaux, leurs états et tentatives, les latences, les codes d'erreur et les tokens observés ; coût facturé inconnu.

Le RAG conserve les sections, le SHA-256 des octets du contrat et les références. Le registre de polices fixe l'identifiant et la version du contrat. Une version indisponible ou une autre famille de règles ne peut pas être interprétée silencieusement. BM25 fonctionne sans modèle. E5 local utilise l'export officiel int8 ONNX, préfixes query/passage, moyenne masquée et vecteurs normalisés de 384 dimensions, puis RRF (constante 60). Son indisponibilité conserve BM25. Les cinq clauses sont toujours examinées. Une seule famille contractuelle HACKATHON_AXA est supportée ; l'import de contrats arbitraires n'est pas implémenté.

## Sûreté et erreurs

Les fichiers ont une limite de 10 Mio, le dossier de 30 Mio, avec 12 pièces, 20 pages PDF et 16 millions de pixels maximum. Les SVG refusent scripts, liens, ressources et entités externes ; tous les textes visibles, titres et descriptions sont retirés avant rasterisation. Aucun nom ou texte de SVG ne sert de vérité de dommage.

L'interface est liée à `127.0.0.1`, sans port PostgreSQL ni OCR publié. Sessions serveur de 12 h, cookie HttpOnly SameSite Strict, mots de passe scrypt, contrôle d'origine et vérification du propriétaire sur les dossiers et sources. Le proxy transmet la session et n'ajoute aucun privilège gestionnaire partagé. Un Bearer configuré reste disponible pour les scripts opérateur. L'accès gestionnaire initial est conservé dans un fichier privé hors du web, jamais dans les logs. SSO, organisations et durcissement Internet restent à préparer avec le déploiement distinct.

Les états `invalid_input`, `low_quality`, `extraction_failed`, `citation_invalid`, `needs_human_review` sont testés ou rendus visibles. Chaque agent expose durée, modèle, version, erreurs et tentatives. Un échec transitoire permet une seule reprise ; un processus bloqué est terminé. Les pièces sont traitées en parallèle, avec concurrence maximale 2. Un modèle absent produit une limite explicite, jamais un dommage inventé.

## État des modalités

| Fonction | État vérifié |
|---|---|
| Formulaire / police | Fonctionnel, deux formats du kit |
| TXT et PDF avec texte | Extraction et tests réels locaux |
| Photo de devis / PDF scanné | PaddleOCR mobile latin réel, service privé, tests synthétiques normal et illisible |
| Qualité JPEG/PNG/SVG | Heuristiques pixels ; Cairo fonctionne dans Docker |
| Gemini Flash-Lite | Appel synthétique réel réussi ; mode hybride configurable |
| YOLO | Pilote v1 intégré, SHA et classes contrôlés ; validation modeste, aucun test photo indépendant |
| Audio | Faster-Whisper Base CPU int8 réel, horodatages et hypothèses explicites ; voix synthétique et silence testés |
| HEIC | Non activé ; validation du socle prioritaire |
| E5 | Export int8 ONNX réel, contrôle de cinq requêtes synthétiques ; repli BM25 testé |
| CatBoost | Expérience facultative non entreprise ; pas de labels de fraude comparables |

Les photos sont d'abord examinées par l'OCR local configuré. Une pièce comportant les marqueurs documentaires est traitée comme devis et ne passe pas au détecteur de dommages. Les lignes, polygones et scores OCR sont conservés. Un minimum de page inférieur à 0,90 marque l'extraction ambiguë ; ce seuil est heuristique. Les PDF sans texte sont rendus avant OCR. Paddle est isolé dans un service local afin de préserver les dépendances NumPy de YOLO/Whisper.

L'audio est décodé avec limite de 180 secondes et transcrit localement. Les segments ont une référence temporelle et une version de modèle. Les faits explicites extraits restent des hypothèses : une différence de date, montant ou type d'événement avec le formulaire conduit à une confirmation humaine, sans score acoustique de fraude. L'audio ne remplace jamais un devis. Les contradictions narratives générales et la performance sur voix/documents réels restent à mesurer.
