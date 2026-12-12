# Journal VeriClaim — CELLUNOVA

Profil unique : `HACKATHON_AXA`. Aucun déploiement Azure autorisé.

## Étape 1 — validée le 10 décembre 2026

- Cahier des charges `../VERICLAIM_CODEX.md` lu intégralement.
- Clone neuf dans ce sous-dossier ; aucun travail existant remplacé.
- `git --version` : 2.46.2 ; `git remote -v` : fork Cherifmd uniquement.
- `git fetch origin`, inspection des branches, `git check-ref-format --branch BRANCH_CELLUNOVA`, création depuis `origin/main` ; branche vérifiée `BRANCH_CELLUNOVA`.
- Nom officiel fourni par Cherif : CELLUNOVA. Suivi de main retiré pour éviter un push accidentel.
- Docker Desktop 4.60.0 / Engine 29.2.0 et Compose 5.0.2 disponibles. Accès Docker et réseau Git exigent une exécution autorisée hors bac à sable.
- Python 3.13.1, Node 22.13.1, npm 10.9.2. Aucun AGENTS.md trouvé dans le dépôt ni les répertoires parents applicables.

## Étape 2 — références préparées

- Lecture intégrale README, BRIEF, ARCHITECTURE, DATASETS, EVALUATION, EVALUATOR_GUIDE, RESULTS_EXPECTATIONS, SUBMISSION, COLLABORATION, fiche Word et données / schéma.
- Les deux formats de police et les contradictions du devis réutilisé sont identifiés.
- COLLABORATION décrit le dépôt central : remplacé pour cette livraison par le workflow du cahier des charges. Aucun push central.
- Corrigés réservés aux tests. Prochaine action : tests de référence, jeu tenu à l'écart, notebook YOLO et conversion vérifiée.

## Étapes 3–6 — composants locaux

- `ml/train_yolo.ipynb` autonome généré depuis `ml/build_notebook.py` ; convertisseur embarqué, aucune sortie de cellule, graine 42, GPU gratuit, vérifications licences/groupes, 20 superpositions, smoke training, checkpoints privés et test isolé.
- `python -m pytest -q backend/tests/test_yolo_converter.py backend/tests/test_ingestion_agents.py` : 6 tests réussis. Images factices uniquement ; aucune mesure VehiDE.
- Tests de référence écrits et exécutés avant moteur : 6 échecs attendus (module pipeline encore absent). Jeu supplémentaire réservé dans `backend/tests/heldout.json`, aucun prompt ajusté sur ce jeu.
- Environnement virtuel créé ; dépendances principales épinglées installées. `.env` créé seulement s'il était absent. `git check-ignore .env` affiche `.env`, `git ls-files -- .env` vide.
- Ingestion avec limites, signatures, SHA-256, contrôle des chemins et SVG sans textes/instructions ; extraction TXT/PDF déterministe, contrôle de qualité, adaptateurs OCR/audio/YOLO optionnels.
- Windows ne fournit pas Cairo à Python : rendu SVG indisponible sur cet hôte, signal explicite ; Docker installera Cairo. Aucune observation de dommage inventée.
- Lecture du SHA central et du fork : même `0209b9e4236378977a51bbbd55dc120bc129a570` ; kit à jour au contrôle.

## Étapes 8–9 — intégration en cours

- RAG BM25 avec examen des cinq clauses ; adaptateur E5 local / fusion RRF préparé.
- Comparaisons partagées date/montant/véhicule/zone. Agrégation par maximum, disponibilité du risque explicite. Devis carrosserie de la panne mécanique signalé hors sujet.
- Arbitre pur, validation de citations existantes et pertinentes, franchise Decimal. Les dates absentes de la police intégrée sample-claim restent inconnues : revue humaine assumée.
- Prochaine validation : régression des quatre dossiers, API, lettres et interface.

## Étapes 5–10 — première chaîne validée

- 20 tests réussis sur Windows : cas officiels, ingestion, PDF réel généré, pièces dégradées, clé absente, une seule reprise fournisseur, fausse citation, clause hors sujet, doublon, date modifiée, API, permissions et correction humaine conservant l'initial.
- Arbitre rejoué dans un processus distinct avec audit interdisant toute ouverture de fichier, accès réseau ou base : résultat identique.
- Les agents de pièces ont un délai dur via processus terminable et concurrence 2. L'arbitre n'a que le snapshot.
- `npm run build` : Next.js et TypeScript réussis.
- Premier essai Gemini 2.5 Flash-Lite : HTTP 404. Liste de modèles consultée sans secret. Essai synthétique réel réussi avec `gemini-3.5-flash-lite` : 1 170 tokens, réponse structurée valide, 11 470 ms. Aucun benchmark photo ni prix de facturation déduit de ce contrôle.
- Clé saisie privément par Cherif ; aucune valeur affichée. Identifiant modèle actualisé dans la configuration, clé conservée.
- Docker Desktop relancé après arrêt de son moteur ; les services `api`, `web`, `db` ont atteint l'état healthy. PostgreSQL interne sans port publié ; web/API liés au loopback.

## Étape 11 — mesures initiales Windows

- `python -m app.evaluate --output results` : 4/4 décisions et routes publiques, 4/4 variantes tenues à l'écart ; pas de réglage sur ces variantes.
- Latences et erreurs réelles dans `results/metrics.json`. Mesure Windows avec rendu SVG indisponible ; mesure Docker/Linux à produire séparément.
- Extraction TTC 3/3 références au même devis ; ce n'est pas trois documents indépendants. Aucune vérité terrain de fraude avérée ; PR-AUC et faux positifs statistiques non calculables.

## Étape 12 — contraintes officielles confirmées par Cherif

- E-mail du 9 décembre 2026 à 12 h 28 fourni dans la conversation : fork par groupe, `BRANCH_<Squad Name>`, README, résultats synthétiques et PDF ; aucun accès Write central.
- Formulation « December 11th at midnight » : préparation conservatrice avant le **11 décembre 2026 à 00 h, Africa/Casablanca** ; ne pas s'appuyer sur la confirmation antérieure mentionnant midi.
- Cherif signale un entraînement Colab à l'époque 22/30. Ce statut est déclaré par l'utilisateur ; sorties non encore inspectées. Aucune revendication de modèle entraîné ou de métriques photo validées.
- Prochaines actions : vérification Docker sans secrets/poids, tests navigateur, rapport PDF public expurgé, contrôle Git ; demander l'autorisation de publication seulement une fois ces livrables prêts.

## Étape 11 — reproduction propre et mode hybride validés

- Copie source créée par `scripts/prepare_clean_copy.py`, sans `.env`, poids ni caches. Projet Compose distinct `vericlaim-repro`, ports 13000/18000, volumes distincts conservés.
- `docker compose ... config --quiet`, `up --build -d`, tests en conteneur et évaluation : réussis. Santé : `gemini_configured=false`, `yolo_configured=false`, `mode=local`.
- Première suite propre : 25 tests réussis. Une extension ultérieure teste aussi les séparateurs monétaires ambigus et les contrats d'adaptateurs optionnels simulés.
- Les tests navigateur Chromium ont passé les deux parcours sur la démo principale ; captures `results/ui-desktop.png`, `results/ui-mobile.png` inspectées. Une seconde exécution vise la copie propre après redémarrage API/web.
- Mesure Docker initiale locale : moyenne 996,41 ms, p95 1 262,27 ms ; n=4, une exécution/cas. Mesure Windows séparée, sans rendu SVG. Les chiffres définitifs seront repris depuis la dernière copie vérifiée.
- Évaluation hybride réelle : 4/4 décisions/routes publiques, 4/4 variantes locales ; 3 534 tokens, aucune erreur d'agent, moyenne publique 6 850,34 ms, p95 9 749,92 ms. Les variantes tenues à l'écart restent exécutées localement, comme indiqué dans le protocole.
- Aucun benchmark photo dans ces appels (SVG du kit uniquement). Coût réel du compte non inféré. Appel minimal et hybride ne sont pas présentés comme des simulations.
- Le test d'adaptateur audio avec WAV valide utilise une transcription **simulée** ; la détection YOLO dans le test d'adaptateur est **simulée** ; aucun modèle réel OCR/audio/YOLO n'est prétendu testé.
- Audit de livraison initial : 108 fichiers candidats, aucun secret ni poids détecté, sorties notebook vides, aucune action Azure dans la CI. La clé privée est comparée en mémoire sans être affichée.

## Étape 12 — livrables préparés

- README de l'équipe rédigé ; README initial préservé dans `docs/README-kit-original.md`.
- Documentation d'architecture, règles, coûts et licences ; démo de six minutes et rapport PDF public généré.
- Rapport organisateurs privé en attente des noms/e-mails et du canal de remise. Répétition orale non déclarée réalisée. Publication GitHub non effectuée tant que Cherif ne l'a pas autorisée sur les livrables vérifiés.

## Extension YOLO demandée par Cherif — pilote reçu

- Poids locaux `models/yolo/VeriClaim_YOLO_pilot/best.pt` fournis et intégration explicitement autorisée par Cherif. Dossier entier immédiatement exclu de Git et Docker, aucun poids incorporé à une image.
- SHA-256 `218380b2044327a780173c1848d862d0845f6af96b2e35f7bb687e35edd9887d`, vocabulaire de sept classes contrôlé à l'inférence réelle.
- Manifeste : 1 098 train, 156 val, pas de test ni groupes véhicules. Métriques utilisateur 31,6 / 28 / 25,6 / 12,5 % ; meilleur CSV mAP50-95 à l'époque 27 : 30,985 / 28,366 / 25,636 / 12,494 %. Sources distinguées, métriques présentées comme validation.
- `app.smoke_yolo` réellement exécuté sur pixels générés : deux détections, preuve `ev-yolo-smoke` valide ; premier appel 23 671 ms, chaud 206 ms sur Windows. Pas de performance photo déduite de ce contrôle.
- Registre versionné, sélection `YOLO_MODEL_ID`, chemins et empreintes configurables ; vocabulaire contrôlé avant chargement. Les observations Gemini et YOLO restent séparées et sans influence financière, contractuelle ou de fraude.
- Dépendances CPU optionnelles épinglées, montage en lecture seule `compose.models.yaml`. Les tests sans poids désactivent explicitement les modèles privés.
- Première tentative parallèle d'installation dans le même environnement a échoué sur un verrou Windows ; reprise séquentielle avec versions CPU imposées réussie. Aucun secret impliqué.
- Rebuild Docker requis après ajout de l'intégration ; le premier conteneur vision, construit avant l'ajout du smoke, ne contenait pas ce module. Reconstruction finale en cours avant annonce de validation Docker.

## Validation finale du pilote

- 33 tests réussis sur Windows et 33 dans l'image Docker avec dépendances vision. La copie propre sans secrets et sans poids passe aussi ses 33 tests.
- Inférence Docker réelle : sept classes identiques au registre, deux boîtes sur pixels synthétiques ; premier appel 3 409 ms, chaud 103 ms. Ce contrôle d'intégration reste distinct du benchmark photo indépendant non disponible.
- Le modèle est monté en lecture seule, son hash vérifié avant chaque utilisation et ses classes vérifiées au chargement ; dépendances vision transitives épinglées dans `backend/requirements-vision.lock`.
- Les observations Gemini restent conservées si YOLO échoue, et YOLO est maintenu si Gemini échoue. Test de contrat d'indisponibilité Gemini ajouté ; sorties simulées identifiées dans le test, pas dans les métriques réelles.
- Rapport public mis à jour sur cinq pages : chiffres utilisateur et CSV séparés, limites du manifeste train/val, première inférence réelle et procédure de remplacement v2.
- Contrôle des liens de preuve complété : le gestionnaire ouvre la déclaration et la police sources, ou le contrat intégral, par une route distincte. La police intégrée sample-claim référence bien `claim.json#/policy`.

## Livraison locale révisée — prête pour revue

- Régression de 33 tests passée de nouveau dans Docker vision et dans la copie propre ; 10 tests API/référence ciblés après correction des liens vers les sources.
- Évaluation réelle combinée : 4/4 décisions/routes publiques, 4/4 variantes ; les preuves du premier exemple contiennent à la fois `vision_observation` (Gemini) et `yolo_detection` (modèle privé vérifié).
- Évaluation YOLO seul également conforme. `results/mode-comparison.json` distingue local sans modèle, Gemini seul, YOLO seul et combinaison ; même petit kit synthétique, pas de benchmark photo ni de gain de latence inféré d'exécutions isolées.
- Dernier smoke Docker YOLO : 2 459 ms au premier chargement, 76 ms à chaud ; pixels générés uniquement, aucun label photo. L'ancien relevé Windows reste conservé séparément.
- Quelques accents corrompus par un pipeline PowerShell ont été corrigés dans les libellés YOLO et le PDF ; génération UTF-8 et contrôle du texte extractible refaits. Rapport public de cinq pages.
- Les poids, le manifeste brut d'entraînement et tous les fichiers `models/` sont ignorés ; aucune photo VehiDE publiée. Contrôle des secrets répété sans imprimer leurs valeurs.
- Coordonnées organisateurs et autorisation de publication toujours attendues. Les livrables publics restent prêts indépendamment de la remise nominative privée et du test photo indépendant.

- Derniers parcours navigateur de la démonstration combinée : **3/3 réussis**, dont tableau des mesures, accès aux sources et réception incomplète sur mobile. Captures inspectables dans `results/ui-*.png`. Aucun poids ni secret dans les captures.
- Réglages de caractères corrigés sans changement des règles ; sept tests ciblés d'adaptateurs et de sélection des modèles réussis après cette correction. Rapport PDF : aucune page vide ni mot français corrompu détecté.

## Étape 12 — publication autorisée

- Cherif a explicitement autorisé le commit et le push dans la conversation. Cible unique : fork Cherifmd, branche `BRANCH_CELLUNOVA`.
- Contrôles prépublication : origine fetch/push exacte, branche exacte, index explicite, audit des secrets et `git diff --cached --check` réussis. Attributs binaires Git définis pour préserver les octets du PDF et des captures.
- Identité publique des nouveaux commits : compte GitHub Cherifmd avec adresse GitHub noreply ; configuration globale personnelle inchangée.
- Premier commit publié : `5998a907fc5607ae3d01db889861c9ca6570ee0d`. `git push -u origin BRANCH_CELLUNOVA` réussi ; `git rev-parse HEAD` et `git ls-remote origin refs/heads/BRANCH_CELLUNOVA` identiques. Aucun déploiement Azure.
- Branche distante ouverte par le connecteur GitHub : 134 fichiers, livrables requis présents, aucun `.env`, fichier `models/`, `.runtime/` ou `results/private/`. Empreintes Git du PDF et du notebook distants identiques aux fichiers locaux.
- CI GitHub lancée sur le commit de code ; tests/évaluation Python et build frontend réussis, contrôles Docker et navigateur en cours au premier contrôle. Les résultats finaux seront ajoutés après vérification.
- Première CI : tests Python, build et santé des services réussis, puis échec de l'évaluation Docker sur `PermissionError: /results/metrics.json`. Le bind mount Linux appartenait au runner, pas à l'utilisateur non privilégié du conteneur.
- Correction ciblée : seule l'évaluation CI utilise `--user "$(id -u):$(id -g)"` ; le serveur garde son compte non privilégié et les permissions/propriétaires hôte ne sont pas modifiés. Variante Linux documentée dans README. Nouvelle CI à vérifier.
- Deuxième CI : l'évaluation Docker et les 33 tests en conteneur réussissent. L'installation navigateur échoue ensuite parce que `ubuntu-latest` est passé à Ubuntu 26.04, non pris en charge par Playwright 1.58.2. Runner épinglé à `ubuntu-24.04`, présent dans la matrice de dépendances de la version Playwright installée ; pas de modification de l'application ni des tests.

## Livraison GitHub vérifiée — 10 décembre 2026

- Commit de code/CI `1836cf9b9c6f50d02ab4a9606cdaca7f07703e0e` publié ; SHA local et distant identiques.
- [CI complète réussie](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48662668144) : 33 tests Python sur runner, 33 en conteneur, évaluation publique 4/4 et variantes 4/4, build Next.js, santé Docker et **3 tests navigateur réussis**. Aucun secret ni poids privé dans le runner.
- Le dernier commit de clôture ne modifie que README, SUBMISSION et ce journal ; `[skip ci]` évite de répéter les mêmes builds pour cette documentation. La CI référencée valide le code inchangé.
- Code, notebook, métriques, captures et PDF présents dans le fork ; poids, `.env` et coordonnées privées exclus. Sources binaires PDF et captures préservées par `.gitattributes`.
- La démonstration locale reste active sur http://localhost:3000 en mode hybride, avec Gemini et le pilote YOLO monté en lecture seule. La pile de reproduction séparée a été arrêtée en conservant ses volumes.
- Préparation locale et GitHub terminée, sous réserve des écarts ci-dessous. Azure reste une séance séparée avec Cherif ; aucune ressource Azure créée, aucune PR centrale et aucune fusion dans main.

## Écarts restant à valider

- Coordonnées des membres et canal privé organisateurs : formulaire `results/private/team.json` prêt, vide et exclu de Git.
- Répétition orale chronométrée à faire par l'équipe.
- Test photo indépendant, séparation par véhicule, droits/licence de redistribution des poids à confirmer avant partage ; validation et inférence pilote distinguées du test final.
- Modèles réels OCR, audio et E5 non évalués ; adaptateurs et replis testés, limites documentées.

## Extension avancée autorisée — 11 décembre 2026

- Cherif demande de poursuivre le parcours avancé avec le pilote YOLO actuel ; aucune nouvelle version des poids ne doit être sélectionnée avant son signalement.
- SHA du modèle conservé : `218380b2044327a780173c1848d862d0845f6af96b2e35f7bb687e35edd9887d`.
- Priorités : police indépendante, comptes client/gestionnaire, compléments et révisions, approbation et PDF versionné ; travaux asynchrones et suivi réel ; extraction OCR/audio et RAG ensuite.
- Migration additive 002 : comptes, sessions, polices attribuées, versions de dossier, demandes de complément, travaux persistants, événements et validations humaines. Les dossiers et décisions existants ne sont pas écrasés.
- Stockage disponible initial : environ 5,8 Go sur C:. Demande non bloquante à Cherif pour l'espace nécessaire aux modèles OCR/audio/recherche ; poursuite du parcours sans télécharger les gros modèles en attendant.

### Parcours client et gestionnaire — vérifié

- Migration additive 002 : comptes, sessions hachées, propriété des dossiers, registre de polices indépendant du sinistre, révisions immuables, travaux persistants, événements, compléments et validations.
- Le proxy transmet la session HttpOnly ; il ne transforme plus chaque navigateur en gestionnaire via un token partagé. Tests d'accès croisé, révocation, origine et modification de police réussis.
- Un gestionnaire peut demander un complément, corriger les faits dans une nouvelle révision, puis approuver une proposition déterminée. Le PDF est lié à la validation et à la révision ; les anciens résultats restent conservés. Une proposition indéterminée ne peut pas être approuvée.
- File locale à un worker, reprise bornée après redémarrage, déduplication des soumissions et progression issue d'événements réels. Suivi des travaux, latences, erreurs, appels et tokens observés ; coût non inventé.
- Premiers contrôles : 39 tests réussis Windows et Docker ; évaluation 4/4 publics et 4/4 variantes ; trois parcours Playwright réussis, dont client mobile → complément → révision 2 → calcul 1 550 EUR → validation → PDF.
- Les tests navigateur ont révélé deux défauts corrigés : sélection de police avant chargement et affichage transitoire d'un ancien résultat pendant une nouvelle analyse.

### Audio local et recherche dense — contrôles réels

- Solution allégée retenue après examen de l'espace : Whisper Base, environ 148 Mo de fichiers, et E5 int8 ONNX, environ 135 Mo. Téléchargements explicites depuis les dépôts officiels, révisions et empreintes conservées. Aucun téléchargement au démarrage ou à l'inférence ; aucun nouveau secret requis.
- `scripts/smoke_audio.py` : vrai Faster-Whisper 1.2.1 CPU int8, voix française synthétique Hortense, une phrase claire, sa copie bruitée et un silence. WER normalisé 0 puis 0,1364 ; silence sans preuve inventée. Ce n'est pas une évaluation de locuteurs réels.
- `scripts/smoke_portal_modalities.py` : dépôt réel WAV + devis TXT, travail Docker, trois preuves audio horodatées, calcul 1 550 EUR, validation gestionnaire et PDF client vérifiés. Voir `results/audio-workflow-smoke.json`.
- Les hypothèses audio restent séparées des faits documentaires ; une contradiction explicite appelle confirmation humaine sans augmenter le score de fraude. Accent, stress et voix ne sont pas utilisés.
- `scripts/smoke_e5.py` : modèle réel officiel quantifié, vecteurs 384 dimensions, préfixes query/passage, mean pooling masqué, normalisation et RRF avec BM25. Accord top-1 de 4/5 sur cinq requêtes synthétiques rédigées pour ce contrôle ; pas de benchmark indépendant. Toutes les clauses restent examinées.
- Les dépendances Paddle exigent une autre version de NumPy : préparation d'un service OCR local interne distinct pour préserver les dépendances principales. Poids officiels détecteur mobile et reconnaissance latin téléchargés explicitement (environ 13 Mo), empreintes vérifiées. Test d'inférence OCR bout en bout encore en cours à ce point du journal.

### Contrôles finaux de l'extension — terminés localement

- PaddleOCR réel via service privé : PNG de devis et PDF constitué uniquement de pixels, chacun avec total 1 850 EUR extrait et calcul 1 550 EUR ; image blanche sans montant en revue humaine. Relevé `results/ocr-smoke.json` ; aucun benchmark documentaire réel revendiqué.
- Dossier multimodal unique réellement exécuté : trois pièces fictives (WAV, PNG de devis, SVG véhicule), Whisper horodaté, PaddleOCR, YOLO v1 inchangé, une observation Gemini, E5 + BM25/RRF, décision couverte 1 550 EUR, approbation et PDF client. Contrôle d'intégration en 18,302 s, non représentatif de latence ; `results/complete-journey.json`.
- Dossier de test local prêt dans `.runtime/demo-client/` : pièces, `LIRE-MOI.txt` et PDF validé. Les modèles et accès restent privés. Accès opérateur Docker dans `.runtime/docker-manager-access.json`, distinct du fichier natif.
- Réinitialisation du consentement distant à chaque révision, y compris après complément d'un exemple du kit ; test spécifique réussi. Une relance échouée ne présente plus l'ancienne proposition comme actuelle ; l'historique reste conservé.
- Dernière suite complète : **48 tests réussis sur Windows**, puis **48 dans Docker avec modèles** et **48 dans une copie sans .env ni poids privés**. Contrôles ciblés supplémentaires après la protection contre une ancienne proposition : 7/7 réussis.
- Derniers parcours Playwright de la configuration complète : **3/3 réussis**, dont sélection de dossier pendant un chargement retardé, client mobile avec complément/réanalyse/validation/PDF et tableaux opérationnels. Captures `results/ui-*.png` mises à jour.
- La copie propre démarre sur 13000/18000 ; évaluation **4/4 publics et 4/4 variantes**. Services de reproduction arrêtés après contrôle en préservant les volumes ; démonstration multimodale principale laissée active sur 3000/8000.
- Rapport public régénéré : **6 pages non vides, textes extractibles**, avec limites des contrôles réels et du pilote YOLO. Soutenance orale et coordonnées privées de l'équipe restent à compléter par les membres.
- Environ 4,5 Go restent sur C: après installation des modèles compacts et du service isolé ; aucune suppression des caches ou volumes de l'utilisateur. Aucun nouveau secret externe requis, aucune ressource Azure créée.
- Publication de cette extension et vérification de sa CI : prochaine vérification, sans push vers le dépôt central.

### Publication et CI de l'extension — vérifiées

- Commit de code `20d153f7124042172bd47f00aa80b419698dda0c` poussé sur le fork, branche `BRANCH_CELLUNOVA`. SHA local et distant comparés et identiques. Arbre distant contrôlé : 176 fichiers, aucun `.env`, répertoire `.runtime` ou poids privés ; rapport public PDF présent.
- [CI 48701675011](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48701675011) terminée avec succès sur ce SHA : **48 tests sur le runner et 48 dans Docker**, évaluation 4/4 + 4/4, build frontend, santé Docker et **3 parcours navigateur**. Résultats confirmés dans les logs du job 149702544686.
- Les contrôles réels des modèles facultatifs ont été réalisés localement ; la CI propre ne télécharge aucun de ces poids et n'utilise aucun secret fournisseur.
- Dernière modification après CI limitée à la documentation et au relevé de vérification. La démonstration locale reste active avec Gemini, le même pilote YOLO, Whisper, PaddleOCR privé et E5. Azure reste exclu.

### Présentation commerciale et courriers — demande de Cherif

- Libellés orientés métier : contrat d'assurance, référence du dossier, examen des pièces et suivi de gestion. Mentions répétées « fictif », noms de modèles et détails d'implémentation retirés du parcours courant ; traçabilité et mesures conservées dans les données et les détails. Mention de démonstration discrète et consentement explicite au prestataire externe conservés.
- Aucun changement des feuilles de style, de la palette, de la mise en page de l'interface ou des règles de décision. Traduction des statuts et catégories pour la lecture métier ; les valeurs et détections ne sont pas modifiées.
- Courriers remis en forme : en-tête VeriClaim, références, date, objet, formule d'appel, paragraphes adaptés à la prise en charge, à l'exclusion et aux examens complémentaires, signature du service et pied de page discret. Format monétaire français ; citations et montant contrôlés avant génération. Le statut de projet reste distinct d'une validation.
- Lettre réellement validée du dossier multimodal régénérée via l'API, inspectée visuellement, une page : `results/example-letter.pdf` ; copie locale dans `.runtime/demo-client/lettre-validee.pdf`.
- Contrôles Windows : 52 tests Python réussis, dont quatre cas de courrier ; construction TypeScript réussie. Parcours navigateur de la nouvelle présentation en cours de vérification à ce point du journal.
- Parcours navigateur terminés : 3/3 réussis (dossier normal et revues, complément client mobile jusqu'au PDF, mesures et suivi). Captures mises à jour et inspectables. Aucun secret ni poids privé dans les fichiers candidats ; feuilles de style inchangées.
- Présentation publiée dans le commit de code `08fef7d4d7f984dbaacf8e0905a5c5ed89744efc`, SHA distant vérifié. [CI 48834454788 réussie](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48834454788) : 52 tests runner, 52 Docker, évaluation 4/4 + 4/4, build, santé et trois parcours navigateur. Application locale mise à jour et exemple de courrier validé disponible dans le dossier de test.

### Guide cloud et budget — 11 décembre 2026

- Budget total maximal de **50 EUR** et arrêt au **30 décembre 2026, Africa/Casablanca**, fournis par Cherif. Heure exacte et plages d’ouverture à définir lors de la préparation effective ; aucune programmation ni ressource Azure créée.
- Guide demandé, désormais conservé localement hors du dépôt. Architecture CPU dédiée avec quatre services existants, Caddy HTTPS sur l’hôte, accès jury, secrets privés, modèles actuels et volumes persistants. Procédure de recette publique et désallocation documentées ; les frais résiduels disque/IP et la nécessité d’une décision distincte pour supprimer sont expliqués.
- Tarifs publics Azure interrogés : North Europe, Linux à la demande, B2ms 0,0829 EUR/h et B2s 0,0410 EUR/h. Montants indicatifs pour la VM seule ; devis complet et solde réel de l’abonnement non accessibles. Le budget Azure alerte sans bloquer les dépenses. Disponibilité, quota et aptitude de la taille à la charge multimodale restent à vérifier sur Azure.
- Vérification du code : seule la clé Gemini existante est nécessaire au mode hybride ; YOLO, OCR, Whisper et recherche dense restent locaux. `GROQ_API_KEY` et `LLM_API_KEY` ne sont pas utilisées par ce parcours.
- Fraude documentée sans surpromesse : comparaisons Python date/montant/véhicule/zone, score maximal des signaux 0,65, seuil 0,60 et revue humaine ; aucun modèle de fraude entraîné ni probabilité calibrée. Audio contradictoire soumis à confirmation humaine, sans analyse acoustique de fraude.
- Changement documentaire uniquement ; aucune modification des règles, des poids ou de l’application. Vérification des références locales, de l’arithmétique budgétaire et audit de livraison avant publication. La CI applicative déjà réussie reste applicable au code inchangé.
- À la demande de Cherif, copie du guide hors du dépôt, empreinte SHA-256 comparée, retrait du fichier de la version courante de la branche et exclusion Git pour éviter une republication accidentelle. Le commit précédent reste dans l’historique ; aucun historique distant réécrit. Aucun changement applicatif ni déploiement.

### Présentation et rapport nominatif — 11 décembre 2026

- Autorisation explicite de Cherif de publier la présentation et les noms **CHERIF MADANI** et **FAYCAL NABIL**, équipe **CELLUNOVA**, dans le rapport du hackathon. Aucune adresse e-mail publiée.
- Présentation finale trouvée à la racine sous « VeriClaim — Présentation HackShield AXA.pdf » : neuf pages. Copie exacte sous le nom demandé `VISUELS_ARCHITECTURE_ET_PARCOURS.pdf` ; original utilisateur conservé sans modification. Empreinte SHA-256 : `2a469a5b6125d5ab973570dddfd4d27db567b9912882f6dc526820b42fa0ba4a`. Le pack de quatre schémas préparé précédemment n’est pas substitué à cette présentation finale.
- Le schéma joint dans la conversation n’avait pas de fichier local accessible. Retranscription fidèle des libellés et connexions en SVG/PNG, explicitement attribuée dans le rapport ; source reproductible `scripts/build_vision_architecture.py`. Une demande de chemin du PNG original a été envoyée ; l’original pourra remplacer la transcription si fourni.
- Rapport régénéré : **sept pages**, noms sur la couverture et dans les métadonnées, schéma visuel en page 3 et légende précisant les limites de la comparaison YOLO/Gemini. Les preuves restent distinctes ; aucune fusion apprise ou décision financière par la vision n’est revendiquée.
- Hébergement décrit comme cible sur **VPS**, configuration et recette distante gérées séparément. Aucun déploiement ni changement de poids ou de règles. Le guide Azure reste hors de la version courante du dépôt.
- Vérifications locales : lecture de toutes les pages avec pypdf, texte présent sur chaque page du rapport, image intégrée en page 3, absence de chiffrement du support et neuf pages de présentation ; rendu des couvertures et schémas pour inspection. Contrôles des références, des empreintes et audit de livraison avant publication sur le fork uniquement.

### Enregistrement vidéo — 12 décembre 2026

- Cherif demande explicitement la publication de l’enregistrement et sa mention dans `SUBMISSION.md`. Source locale : `Enregistrement 2026-12-12 000404.mp4`, 404 059 708 octets, durée 365,163 secondes. Original conservé et exclu de Git pour éviter un ajout accidentel au-delà de la limite GitHub de 100 Mio.
- Version de diffusion : `docs/videos/VeriClaim_CELLUNOVA_presentation.mp4`, **16 249 425 octets**, même durée, aucune coupe ; résolution 1918 × 1078 conservée, H.264 à 15 images/s. Audio AAC recopié sans réencodage ; empreinte des charges utiles de tous les paquets audio identique à la source. Aucune dépendance ou configuration Git LFS ajoutée.
- Vérifications : décodage intégral des 5 477 images et des 17 117 trames audio, horodatages vidéo croissants, index MP4 placé avant les données pour la lecture progressive, taille compatible avec GitHub et empreintes des fichiers. Quelques images source et compressées inspectées ; ce contrôle ne constitue pas une écoute intégrale ou une revue exhaustive du contenu.
- Lien direct ajouté à la checklist de livraison et à une section vidéo de `SUBMISSION.md`, ainsi qu’au README. Durée indiquée : **6 min 05 s**. Les MP4 sont exclus du contexte Docker pour ne pas alourdir les constructions ; les fichiers publiés restent dans Git et les attributs binaires préservent leurs octets.
- Relevé reproductible : `results/video-publication.json`. SHA-256 de la version publiée : `a34873a80ef9ea918be720c9670c1b14aab3f94abc2e941d09f4ab7ce7d1ed61`. Aucune modification du code applicatif, des modèles ou de l’hébergement.
- Premier push refusé car la branche distante avait avancé jusqu’à `990b691`. Les quatre commits distants de Cherif sont conservés ; rebase du seul ajout vidéo, avec résolution du conflit de checklist en conservant la présentation PDF soumise et en ajoutant la vidéo. Les mentions d’accès à la démonstration publiées par Cherif restent inchangées ; aucun push forcé.

### Lien de visionnage Google Drive — 12 décembre 2026

- Cherif signale que le visionnage de la vidéo sur GitHub est inaccessible et fournit un lien Google Drive à utiliser à la place. Les trois liens de visionnage du README et de `SUBMISSION.md` pointent désormais vers l’URL fournie, identifiant `1qPOdH9pP-TocPMBc0Dznp8ktwIumafnI`.
- La mention demandant d’utiliser le lecteur/téléchargement GitHub est remplacée par le lien Drive. Le MP4 déjà versionné et son relevé technique restent conservés ; aucune vidéo ni historique Git supprimés.
- Validation : URL exacte et absence des anciens liens relatifs dans les deux documents, audit de livraison et vérification de la branche distante avant publication. L’outil web n’a pas pu ouvrir le fichier Drive ; les permissions de partage et la lecture distante ne sont pas déclarées vérifiées.
