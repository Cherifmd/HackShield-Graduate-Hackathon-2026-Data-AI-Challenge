# Règles et protocole

## Couverture et pièces

`config/HACKATHON_AXA.json` versionne les limites, seuils et poids. C-03 demande une description et des preuves raisonnables du dommage. Une collision doit disposer d'un devis pertinent pour être chiffrée automatiquement ; aucune CIN, carte grise, permis, constat ou piste audio n'est obligatoire à la réception. Une panne mécanique sans collision assurée peut être exclue par C-02 sans devis de règlement.

Pour C-01, la police doit correspondre au dossier, contenir `collision_damage` et couvrir la date d'incident. Une police sans dates ou hors période conduit à une revue, sans inventer de condition. Le sample-claim possède une police intégrée sans dates : il est traité et dirigé en revue humaine. L'écart avec une acceptation de démonstration est intentionnel et documenté.

C-05 soustrait la franchise au devis éligible avec `Decimal` et un plancher zéro. Aucun montant n'est produit pour les routes indéterminées. Le score YOLO ne participe pas au coût, à la fraude ou à la couverture.

## Cohérence et risque

Les comparaisons sont effectuées une seule fois dans `consistency.py`. Les pièces sont rattachées au dossier par leur provenance ; le contenu doit aussi présenter un lien documentaire exploitable. Un devis sans référence, véhicule ni date n'est pas utilisé. Un devis de carrosserie est potentiellement hors sujet pour une panne moteur : son écart de montant/date ne constitue pas un signal de fraude lié.

Une date de devis antérieure à l'incident déclenche `date_mismatch`. Une différence de montant supérieure à `max(1 EUR, 20 % du devis)` déclenche `amount_mismatch`. Les champs véhicule et zone ne sont comparés que si les deux sources les fournissent ; leur comparaison exacte est prudente et peut nécessiter une revue de variantes sémantiques. Chaque signal cite déclaration et pièce. Le maximum des poids 0,65 est retenu : les signaux corrélés ne sont pas additionnés. Seuil de risque élevé 0,60. Ce sont des règles explicites de démonstration, pas des probabilités ni un modèle calibré.

Pour 003 : devis du 18 novembre contre incident du 25 novembre ; devis 1 850 contre déclaration 9 800 EUR. La route spécialisée reste neutre. Pour 004, le devis carrosserie est hors sujet, la panne déclarée suffit à examiner l'exclusion, et une variante avec devis moteur pertinent fait partie du test séparé. Un doublon exact est signalé sans conclure à une fraude.

En l'absence de données comparables, `fraud.available=false`, le score technique vaut 0 pour satisfaire le schéma et n'est ni affiché comme risque faible, ni inclus dans la moyenne, ni utilisé pour router. La réception est acceptée et C-03 demande le complément.

## Confiance et citations

Une confiance de 1 pour une transcription déterministe signifie copie exacte des champs de la source ; elle ne certifie pas leur vérité. La confiance de décision est le minimum des transcriptions citées et n'est pas calibrée. Les observations d'un modèle sont marquées comme telles. Les contradictions prévalent sur toute acceptation automatique.

La validation rejette identifiants absents, mauvais sinistre, clause hors sujet, preuve financière non pertinente et montant ne correspondant pas à `devis − franchise`. Le projet PDF est refusé si les citations échouent. Les instructions insérées dans des pièces sont des données non fiables, sans rôle sur le graphe ou la décision.

## Mesures

1. Les quatre cas publics sont des tests de régression, dont les étiquettes ne sont lues que dans le banc d'évaluation/tests. Le pipeline, l'API et l'arbitre n'y accèdent pas.
2. Quatre cas additionnels ont été écrits avant les règles : plancher de franchise, police expirée, devis moteur pertinent, décimales. Première évaluation après réussite des cas publics ; aucun prompt réglé sur ces cas. Ils sont désormais livrés pour reproductibilité ; ce n'est pas une évaluation externe en aveugle.
3. Les tests perturbent date, devis manquant, fichier illisible, doublon, fournisseur absent, instruction malveillante dans un document, citation inexistante et vraie clause hors sujet. L'arbitre est testé sans accès brut.
4. `python -m app.evaluate --output /results` écrit JSON et rapport. Les effectifs, décisions/routes, abstention, citations, extraction TTC, erreurs par agent, moyenne/p95 et tokens sont consignés. Une exécution par cas est rapportée : aucune précision statistique excessive.
5. Les modes local et hybride sont exécutés séparément. Un fournisseur indisponible ne devient pas un appel réussi. Les observations photo et OCR/audio/E5 restent non mesurées tant que poids, jeu autorisé et sorties ne sont pas validés.

Les quatre cas construits ne remplacent pas les 200 dossiers indépendants évoqués dans la fiche générale. Aucun label de fraude avérée n'est fourni : PR-AUC, rappel et faux positifs de fraude ne sont pas disponibles. Les défauts de comparaison sémantique et de pertinence documentaire sont discutés comme limites, sans chiffres inventés.
