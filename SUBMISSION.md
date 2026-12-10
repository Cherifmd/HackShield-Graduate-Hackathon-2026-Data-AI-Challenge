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
- [ ] presentation de 5 a 8 minutes ;
- [x] aucune donnee personnelle ni secret dans les nouveaux fichiers publics contrôlés.

## Livraison CELLUNOVA

- [x] Fork Cherifmd contrôlé, branche locale `BRANCH_CELLUNOVA` depuis `origin/main`.
- [x] Pipeline réel sur quatre dossiers publics et sample-claim ; variantes séparées.
- [x] Démarrage Docker et reproduction sans clé ni poids privés.
- [x] Tests navigateur desktop/mobile et contrôle de la lettre PDF.
- [x] [Rapport PDF public](docs/VeriClaim_CELLUNOVA_rapport_public.pdf) généré et contrôlé (5 pages, textes extractibles).
- [x] [Script de démonstration de six minutes](docs/demo-6-minutes.md) préparé.
- [ ] Répétition orale chronométrée par l'équipe.
- [ ] Version organisateurs avec noms/e-mails et canal privé confirmés ; générateur prêt dans `scripts/build_private_report.py`.
- [x] Autorisation explicite de publication reçue de Cherif.
- [x] Commit et push sur la branche du fork ; SHA local et distant comparés et identiques.
- [x] [CI GitHub réussie](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48662668144) sur `1836cf9` : 33 tests Python sur runner, 33 dans Docker, évaluation 4/4 + 4/4, build frontend et 3 parcours navigateur.
- [x] Poids YOLO pilote reçus, SHA-256 et sept classes contrôlés ; inférence réelle et preuve EvidenceStore vérifiées sur pixels synthétiques.
- [ ] Test photo indépendant YOLO ; les artefacts livrés ne contiennent que train/val et ne démontrent pas la séparation par véhicule.
- [ ] Comparaison photo YOLO/Gemini/combinaison sur les mêmes images autorisées.

Les adaptateurs OCR, audio et E5 ne sont pas présentés comme des modèles réels évalués. Les tests d'adaptateurs avec sorties simulées sont explicitement identifiés. Aucun score de fraude avérée ni performance photo n'est inventé. Azure exclu de cette livraison locale.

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
