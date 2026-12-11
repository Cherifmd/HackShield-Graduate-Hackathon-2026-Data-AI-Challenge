# Données, dépendances et modèles

| Source / modèle | Usage | État des droits / mesure |
|---|---|---|
| Kit AXA synthétique | Démonstration et régression | Fourni par les organisateurs ; conservé sans données clients |
| VehiDE, Kaggle | Entraînement et futur test photo | Apache 2.0 indiqué dans le kit ; confirmer page et métadonnées dans Colab. Photos et poids non publiés automatiquement |
| YOLO11n / Ultralytics | Pilote reçu, inférence réelle intégrée | AGPL-3.0 ou licence entreprise selon conditions ; aucune licence payante achetée. Poids privés, SHA vérifié, validation modeste et test indépendant absent |
| Gemini 3.5 Flash-Lite | Observation visuelle optionnelle | Appel synthétique réel vérifié ; limites/quota et facturation du compte à vérifier, aucun abonnement créé |
| multilingual-e5-small | Recherche dense locale optionnelle | Fiche MIT consultée ; export officiel int8, révision et SHA dans config/e5-model.json ; contrôle synthétique réel |
| Faster-Whisper / Whisper Base | Transcription locale optionnelle | Code et fiche du modèle MIT ; révision et SHA dans config/audio-model.json ; voix fictive générée localement, non publiée |
| PaddleOCR / PaddlePaddle | OCR local optionnel | Détecteur PP-OCRv5 mobile et reconnaissance latin officiels, Apache-2.0 ; config/ocr-models.json ; service local interne isolé |

Références consultées pour l'implémentation :

- [YOLO11](https://docs.ultralytics.com/models/yolo11/) et [licence Ultralytics](https://www.ultralytics.com/license).
- [VehiDE](https://www.kaggle.com/datasets/hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection) : page sans contenu extractible depuis le lecteur web, vérification runtime requise.
- [Modèles Gemini](https://aistudio.google.com/docs/models) et [tarification](https://aistudio.google.com/docs/pricing). 2.5 Flash-Lite a renvoyé 404 lors du contrôle ; 3.5 Flash-Lite a réussi avec la clé configurée. Aucun fallback de modèle automatique.
- [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small).
- [Export E5 ONNX officiel](https://huggingface.co/intfloat/multilingual-e5-small/tree/main/onnx), quantification int8 ; pas d'équivalence de performance supposée avec les poids float32.
- [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) et [Whisper Base CTranslate2](https://huggingface.co/Systran/faster-whisper-base).
- [Détecteur Paddle mobile](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det), [reconnaissance latin](https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec) et [API PaddleOCR](https://www.paddleocr.ai/main/en/version3.x/pipeline_usage/OCR.html).
- [Next.js](https://nextjs.org/docs/app/getting-started/installation).

Le notebook utilise une version Ultralytics épinglée pour l'expérience. L'adaptateur facultatif de l'application est épinglé séparément ; l'origine et l'empreinte de chaque poids doivent être vérifiées avant chargement. Les bibliothèques principales et transitives sont épinglées dans `backend/requirements.lock` et `frontend/package-lock.json`.

Le coût API local est nul puisqu'aucun fournisseur n'est appelé. Le coût CPU/électricité n'est pas mesuré. Les tokens des appels hybrides sont observables. La tarification publique distingue quota gratuit et facturation payante : le palier réel du compte n'est pas supposé et aucun coût final n'est inventé. Ni achat ni Azure ne sont déclenchés par les commandes du dépôt.
