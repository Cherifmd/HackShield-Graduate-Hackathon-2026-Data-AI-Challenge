# YOLO11n / VehiDE — pilote v1

Les poids privés fournis par Cherif résident dans `models/yolo/VeriClaim_YOLO_pilot/best.pt`. Ce dossier entier est exclu de Git et du contexte Docker. L'origine déclarée est un entraînement Colab VehiDE, explicitement autorisé pour l'intégration par Cherif le 10 décembre 2026.

- SHA-256 : `218380b2044327a780173c1848d862d0845f6af96b2e35f7bb687e35edd9887d`.
- 30 époques ; YOLO11n, 640 pixels, batch 8, graine 42, patience 7, d'après `args.yaml`.
- Le manifeste fourni contient 1 098 images train et 156 val, aucune partition test.
- Sept classes brutes : `be_den`, `mat_bo_phan`, `mop_lom`, `rach`, `thung`, `tray_son`, `vo_kinh`. Aucune traduction incertaine n'est imposée aux libellés d'entraînement.
- La séparation des véhicules et quasi-doublons n'est pas démontrée par ce manifeste, qui associe un hash à un nom et une partition, sans groupe véhicule. Le test indépendant reste à constituer avant une comparaison photo finale.

## Métriques et portée

| Source | Précision | Rappel | mAP50 | mAP50-95 |
|---|---:|---:|---:|---:|
| Valeurs rapportées par Cherif | 31,6 % | 28,0 % | 25,6 % | 12,5 % |
| CSV, époque 27 au meilleur mAP50-95 | 30,985 % | 28,366 % | 25,636 % | 12,494 % |

Ces métriques sont classées comme **validation**, car `args.yaml` indique `split: val`, `data.yaml` ne définit pas de test et aucun résultat de test indépendant n'a été fourni. Les écarts de précision entre résumé utilisateur et CSV restent attribués à leurs sources ; aucune équivalence exacte n'est inventée.

La précision et le rappel sont modestes : faux positifs et dommages manqués sont attendus. Une boîte est une observation exploratoire, jamais un coût, une preuve de fraude ou une décision de couverture. Une absence de détection ne prouve pas une absence de dommage. Les contrôles d'inférence sur illustrations synthétiques vérifient l'intégration, pas ces performances photo.

## Intégration

`config/vision-models.json` sélectionne le modèle actif. L'agent vérifie origine, SHA-256 et vocabulaire exact avant inférence CPU. Chaque preuve YOLO contient modèle/version, empreinte, classes, seuil, dimensions originales, boîtes `xyxy` en pixels et scores. L'EvidenceStore conserve séparément les observations Gemini : aucun accord artificiel n'est fabriqué et un échec d'un fournisseur ne supprime pas les observations de l'autre.

Le seuil de détection initial est 0,25 ; il n'est pas calibré sur un jeu tenu à l'écart. La franchise, le montant, le risque et les clauses ne lisent pas les scores YOLO. Le moteur documentaire reste disponible sans poids privés.

```powershell
docker compose -f compose.yaml -f compose.models.yaml up --build -d
docker compose -f compose.yaml -f compose.models.yaml exec -T api python -m app.smoke_yolo
```

L'override construit l'image avec les dépendances CPU et monte `./models/yolo` **en lecture seule** dans `/models`. Aucun poids n'entre dans l'image. Pour Gemini en complément, activer `APP_MODE=hybrid` dans l'environnement privé et conserver la clé uniquement côté serveur. Les appels distants restent limités aux pièces synthétiques explicitement autorisées.

## Remplacer par le modèle v2

1. Placer les nouveaux poids dans un sous-dossier privé de `models/yolo` et vérifier leur origine.
2. Ajouter une entrée `v2` au registre avec chemin, SHA-256, vocabulaire, seuil et métriques sourcées ; conserver l'entrée v1 pour retour arrière.
3. Configurer `YOLO_MODEL_ID=v2`. Dans Compose, adapter `YOLO_CONTAINER_WEIGHTS_PATH=/models/<sous-dossier>/best.pt` et `YOLO_WEIGHTS_SHA256` si présent dans `.env`.
4. Rejouer le smoke d'inférence puis la régression documentaire. Comparer les modèles sur le même test photo indépendant autorisé, avant de prétendre à une amélioration.

Le modèle/version et l'empreinte des anciennes exécutions restent dans les snapshots. Un changement des poids avec un hash non mis à jour est explicitement rejeté. Aucune modification du code des règles n'est nécessaire.
