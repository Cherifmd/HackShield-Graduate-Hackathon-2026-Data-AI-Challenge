# Checklist de rendu

## A remettre

- [x] depot lisible avec instructions d'installation ;
- [x] prototype executable sur au moins un dossier complet ;
- [x] schema ou contrat de l'EvidenceStore ;
- [x] au moins une decision avec citations verifiables ;
- [x] score de fraude et explication des signaux ;
- [x] cas d'erreur ou de revue humaine ;
- [x] evaluation avec protocole et chiffres ;
- [x] limites, cout, latence et risques ;
- [x] présentation PDF soumise ;
- [x] présentation enregistrée de 6 min 05 s, dans la durée de 5 à 8 minutes ;
- [x] aucune donnee personnelle ni secret dans les nouveaux fichiers publics contrôlés.

## Accès à la démonstration en ligne

- **Application :** https://vericlaim-web-cellunova.onrender.com
- **Compte gestionnaire :** les accès de démonstration peuvent être communiqués au jury par canal privé ( cherif.mdn1@gmail.com).
- **Compte client :** vous pouvez créer votre propre compte client depuis l'application.

L'hébergement gratuit peut nécessiter un délai de réveil après une période d'inactivité. Utilisez uniquement des données fictives pour la démonstration.

## Livraison CELLUNOVA

- [x] Fork Cherifmd contrôlé, branche locale `BRANCH_CELLUNOVA` depuis `origin/main`.
- [x] Pipeline réel sur quatre dossiers publics et sample-claim ; variantes séparées.
- [x] Démarrage Docker et reproduction sans clé ni poids privés.
- [x] Tests navigateur desktop/mobile et contrôle de la lettre PDF.
- [x] [Rapport PDF public](docs/VeriClaim_CELLUNOVA_rapport_public.pdf) régénéré et contrôlé (7 pages, textes extractibles), avec CHERIF MADANI, FAYCAL NABIL, équipe CELLUNOVA, et schéma de l’analyse visuelle.
- [x] [Script de démonstration de six minutes](docs/demo-6-minutes.md) préparé.
- [x] [Présentation PDF](VISUELS_ARCHITECTURE_ET_PARCOURS.pdf), neuf pages, fournie et autorisée à la publication par Cherif.
- [x] [Vidéo de présentation — MP4, 6 min 05 s](docs/videos/VeriClaim_CELLUNOVA_presentation.mp4), enregistrement complet avec audio, version compressée pour publication.
- [ ] Répétition orale chronométrée par l'équipe.
- [x] Noms des membres autorisés dans le rapport public : CHERIF MADANI et FAYCAL NABIL, équipe CELLUNOVA.
- [ ] Version organisateurs avec e-mails et canal privé confirmés ; générateur prêt dans `scripts/build_private_report.py`.
- [x] Autorisation explicite de publication reçue de Cherif.
- [x] Commit et push sur la branche du fork ; SHA local et distant comparés et identiques.
- [x] [CI GitHub réussie](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48662668144) sur `1836cf9` : 33 tests Python sur runner, 33 dans Docker, évaluation 4/4 + 4/4, build frontend et 3 parcours navigateur.
- [x] Poids YOLO pilote reçus, SHA-256 et sept classes contrôlés ; inférence réelle et preuve EvidenceStore vérifiées sur pixels synthétiques.
- [ ] Test photo indépendant YOLO ; les artefacts livrés ne contiennent que train/val et ne démontrent pas la séparation par véhicule.
- [ ] Comparaison photo YOLO/Gemini/combinaison sur les mêmes images autorisées.

L'extension comprend des contrôles réels distincts d'OCR, d'audio et d'E5, sur un très petit ensemble synthétique. Les tests d'adaptateurs avec sorties simulées restent explicitement identifiés ; ils ne remplacent pas ces contrôles réels. Aucun benchmark de terrain, score de fraude avérée ou performance photo n'est inventé. Azure exclu de cette livraison locale.

## Extension locale du 11 décembre 2026

- [x] Comptes client/gestionnaire, sessions serveur et accès par propriétaire.
- [x] Polices indépendantes de l'événement déclaré, garanties protégées côté serveur.
- [x] Compléments, révisions, validation du dernier run et PDF versionné, sans écraser l'initial.
- [x] File persistante, déduplication, reprise bornée et progression réelle ; suivi opérationnel.
- [x] Whisper Base local réel : transcription française horodatée, silence et copie bruitée contrôlés ; aucune notation acoustique de fraude.
- [x] PaddleOCR mobile latin réel : devis PNG et PDF scanné, puis image blanche en revue humaine.
- [x] E5 int8 ONNX réel + BM25/RRF, empreintes vérifiées et repli lexical conservant les cinq clauses.
- [x] Dossier multimodal réel : trois pièces fictives, Whisper, OCR, YOLO actuel, Gemini, E5, calcul 1 550 EUR, approbation et PDF client (`results/complete-journey.json`).
- [x] 48 tests Python sous Windows et Docker, copie propre sans secrets/modèles privés : 48 tests et évaluation 4/4 + 4/4 ; trois parcours navigateur de la configuration complète.
- [x] [CI de l'extension réussie](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48701675011) sur le commit de code `20d153f` : 48 tests runner, 48 Docker, évaluation 4/4 + 4/4, build et trois parcours navigateur sans secrets externes.
- [ ] Benchmark indépendant de voix, documents et photos réels autorisés.
- [ ] Import de contrats arbitraires, SSO/organisations et durcissement Internet.

Le consentement distant n'est jamais hérité d'une révision antérieure. Les modèles privés et accès opérateur restent exclus de Git et du contexte Docker.

## Vidéo de présentation

L’équipe **CELLUNOVA — CHERIF MADANI et FAYCAL NABIL** fournit une [vidéo de présentation](docs/videos/VeriClaim_CELLUNOVA_presentation.mp4) de **6 min 05 s**, en complément du PDF. L’enregistrement est publié intégralement, sans coupe, avec sa piste audio conservée. Télécharger le MP4 si le lecteur GitHub ne s’affiche pas.

## Format de demonstration

1. Presenter le dossier entrant.
2. Montrer les sorties des specialistes.
3. Montrer l'EvidenceStore et les identifiants de preuves.
4. Afficher la decision, les citations et le score de fraude.
5. Executer un cas degrade et expliquer le comportement attendu.

## Questions de soutenance

- Quelle partie est deterministe et quelle partie est probabiliste ?
- Comment empechez-vous l'arbitre d'utiliser une piece brute ?
- Comment detectez-vous une citation inventee ?
- Quels cas doivent obligatoirement etre transmis a un humain ?
- Qu'avez-vous mesure, et quelles erreurs restent non mesurees ?
