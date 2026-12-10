# Données, dépendances et modèles

| Source / modèle | Usage | État des droits / mesure |
|---|---|---|
| Kit AXA synthétique | Démonstration et régression | Fourni par les organisateurs ; conservé sans données clients |
| VehiDE, Kaggle | Entraînement et futur test photo | Apache 2.0 indiqué dans le kit ; confirmer page et métadonnées dans Colab. Photos et poids non publiés automatiquement |
| YOLO11n / Ultralytics | Pilote reçu, inférence réelle intégrée | AGPL-3.0 ou licence entreprise selon conditions ; aucune licence payante achetée. Poids privés, SHA vérifié, validation modeste et test indépendant absent |
| Gemini 3.5 Flash-Lite | Observation visuelle optionnelle | Appel synthétique réel vérifié ; limites/quota et facturation du compte à vérifier, aucun abonnement créé |
| multilingual-e5-small | Recherche dense optionnelle | Modèle local non chargé par défaut ; consulter fiche MIT avant téléchargement |
| Faster-Whisper / Whisper | Transcription locale optionnelle | Poids non téléchargés au démarrage ; vérifier licences du code et du modèle choisi |
| PaddleOCR / PaddlePaddle | OCR optionnel | Adaptateur préparé, modèle local et test réel encore nécessaires |

Références consultées pour l'implémentation :

- [YOLO11](https://docs.ultralytics.com/models/yolo11/) et [licence Ultralytics](https://www.ultralytics.com/license).
- [VehiDE](https://www.kaggle.com/datasets/hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection) : page sans contenu extractible depuis le lecteur web, vérification runtime requise.
- [Modèles Gemini](https://aistudio.google.com/docs/models) et [tarification](https://aistudio.google.com/docs/pricing). 2.5 Flash-Lite a renvoyé 404 lors du contrôle ; 3.5 Flash-Lite a réussi avec la clé configurée. Aucun fallback de modèle automatique.
- [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small).
- [Next.js](https://nextjs.org/docs/app/getting-started/installation).

Le notebook utilise une version Ultralytics épinglée pour l'expérience. L'adaptateur facultatif de l'application est épinglé séparément ; l'origine et l'empreinte de chaque poids doivent être vérifiées avant chargement. Les bibliothèques principales et transitives sont épinglées dans `backend/requirements.lock` et `frontend/package-lock.json`.

Le coût API local est nul puisqu'aucun fournisseur n'est appelé. Le coût CPU/électricité n'est pas mesuré. Les tokens des appels hybrides sont observables. La tarification publique distingue quota gratuit et facturation payante : le palier réel du compte n'est pas supposé et aucun coût final n'est inventé. Ni achat ni Azure ne sont déclenchés par les commandes du dépôt.
