# VeriClaim — Guide de déploiement Azure

Version préparée le 11 décembre 2026 pour CELLUNOVA.

| Paramètre validé par Cherif | Valeur |
| --- | --- |
| Budget maximal total | **50 EUR** |
| Date d’arrêt | **30 décembre 2026** |
| Fuseau | **Africa/Casablanca** |
| Profil applicatif | `HACKATHON_AXA` |
| Modèle visuel | Pilote YOLO actuel, sans remplacement |
| Périmètre Azure | Nouveau groupe dédié à VeriClaim ; aucun changement à Digital COBIT |

**Statut : guide préparé, pas de déploiement Azure effectué.** La connexion au compte, le crédit restant, les régions et les tailles autorisées ne sont pas encore vérifiés. Ce document ne programme aucun arrêt. L’heure exacte du 30 décembre sera fixée lors de la programmation, sans dépasser cette date.

## 1. Réponses immédiates : clés et fraude

### Faut-il une nouvelle clé LLM ?

**Non. La configuration actuelle ne nécessite aucune nouvelle clé LLM.**

| Composant | Technologie actuelle | Clé externe nécessaire |
| --- | --- | --- |
| Observation visuelle distante, mode hybride | Gemini `gemini-3.5-flash-lite` | `GEMINI_API_KEY`, déjà configurée localement, à transférer de façon privée sur le serveur |
| Détection des dommages | YOLO11n pilote, CPU | Aucune |
| Lecture des scans et photos de devis | PaddleOCR mobile, reconnaissance latin, service local privé | Aucune |
| Transcription audio | Faster-Whisper Base, CPU int8 | Aucune |
| Recherche contractuelle | BM25 + multilingual-e5-small int8 ONNX | Aucune |
| Cohérence et indice de risque | Règles Python, Pydantic et Decimal | Aucune |
| Arbitrage | Fonction Python pure à partir de l’EvidenceStore | Aucune |
| Courriers PDF | Jinja2 + ReportLab | Aucune |

`GROQ_API_KEY` et `LLM_API_KEY` peuvent apparaître dans le fichier d’exemple : elles ne sont pas utilisées par le parcours actuel. Aucune clé OpenAI, Anthropic ou autre fournisseur n’est nécessaire. L’accès Azure et la clé SSH de la VM sont des accès d’infrastructure, pas des clés LLM.

La clé Gemini ne sera pas récupérée depuis Git : elle doit être configurée dans le `.env` privé du serveur. Vérifier le quota et le palier du compte avant les appels ; un quota gratuit ne doit pas être supposé illimité. En cas de besoin, `APP_MODE=local` conserve les traitements locaux, sans bascule automatique vers un fournisseur payant.

### Quelle technologie détecte actuellement la fraude ?

**Un moteur de règles explicables en Python. Aucun classifieur de fraude entraîné n’est actuellement utilisé.** Les comparaisons de cohérence et de risque partagent le même calcul afin de ne pas compter deux fois les contradictions.

| Contrôle | Règle réellement implémentée |
| --- | --- |
| Date | Un devis lié, daté avant le sinistre déclaré, déclenche un signal à vérifier |
| Montant | Signal si `abs(montant_déclaré - montant_devis) > max(1 EUR, 20 % du montant du devis)` |
| Véhicule | Différence entre valeurs renseignées, après suppression des espaces de bord et comparaison sans distinction de casse |
| Zone | Même comparaison sur les zones renseignées |
| Pertinence du devis | Un devis de carrosserie potentiellement hors sujet pour une panne moteur ne produit pas de faux signal financier |
| Extraction incertaine | Un devis ambigu ou insuffisamment fiable ne sert pas de justification financière certaine |
| Audio | Des faits explicites différents du formulaire entraînent une confirmation humaine, sans signal de fraude acoustique |

Les quatre signaux documentaires ont chacun un poids **0,65**. Le score est le **maximum** des poids présents, pas leur somme. Le seuil configuré de vigilance élevée est **0,60**. Une contradiction matérielle documentée conduit à une revue spécialisée ; cela ne constitue pas une fraude avérée ni une probabilité calibrée de 65 %.

Lorsque les preuves sont insuffisantes, le risque peut être marqué **indisponible** ; la valeur numérique technique n’est pas interprétée comme un risque faible. Les doublons identiques d’un même dossier sont repérés par SHA-256 et ignorés, sans accusation automatique.

Gemini et YOLO fournissent des observations visuelles séparées ; leurs scores ne calculent ni la fraude, ni le coût, ni la garantie. Accent, voix et stress ne sont pas utilisés. CatBoost, régression logistique de fraude, analyse forensique des photos et détection globale des réutilisations entre dossiers ne sont pas implémentés. L’identification d’un devis lié reste heuristique, et les synonymes de véhicule/zone peuvent créer des alertes à examiner.

Sources du comportement : [règles du profil](../config/HACKATHON_AXA.json), [comparaisons communes](../backend/app/consistency.py), [arbitre](../backend/app/arbiter.py).

## 2. Architecture retenue pour une démonstration économique

Une VM Linux **x86_64**, sans GPU, héberge les quatre services Docker existants :

- `web` : Next.js ;
- `api` : FastAPI, orchestration, modèles et lettres ;
- `db` : PostgreSQL/pgvector, réseau interne ;
- `ocr` : PaddleOCR isolé, réseau interne.

Caddy, installé sur la VM comme service système, fournit HTTPS et relaie vers `127.0.0.1:3000`. Les services 3000 et 8000 restent liés au loopback. PostgreSQL et l’OCR n’ont pas de port public.

Les modèles sont montés en lecture seule. Les pièces brutes et la base restent sur les volumes persistants Docker, sur un disque géré Azure, pas sur le disque temporaire de la VM.

Pour ce périmètre, éviter les ajouts de services managés, GPU, passerelle NAT, registre privé ou base cloud séparée qui consommeraient inutilement le budget. La disponibilité n’est pas redondée : il s’agit d’une démonstration à faible trafic, pas d’une architecture de production.

## 3. Tenir dans 50 EUR jusqu’au 30 décembre

### Prix de référence contrôlés

L’API publique Azure Retail Prices a été interrogée le 11 décembre 2026 : Linux, consommation à la demande, hors Windows et Spot. Exemples pour **North Europe**, si cette région et ces tailles sont autorisées sur le compte :

| Taille candidate | Ressources | Tarif VM indicatif EUR/h | 240 h, exemple 12 h/j sur 20 jours | 480 h, enveloppe prudente 24 h/j |
| --- | --- | ---: | ---: | ---: |
| `Standard_B2ms` | 2 vCPU, 8 Go | 0,0829 | 19,90 EUR | 39,79 EUR |
| `Standard_B2s` | 2 vCPU, 4 Go | 0,0410 | 9,84 EUR | 19,68 EUR |

**Ces montants ne couvrent que la VM.** Ajouter disque, IPv4 publique, trafic, éventuelle automatisation, taxes applicables et appels Gemini facturés. Les prix EUR de l’API sont indicatifs ; ils ne remplacent pas la simulation du compte et sa devise de facturation. Aucun tarif de disque ou d’IP propre à l’abonnement n’a encore été vérifié.

Les VM B utilisent des crédits CPU ; des traitements répétés peuvent les épuiser et augmenter la latence. La disponibilité d’une taille n’est pas garantie par un prix publié. [Tarifs Azure](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices), [fonctionnement des VM B](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/b-family).

### Choix pratique

1. **Premier choix : 2 vCPU / 8 Go**, avec plages d’ouverture définies pour la démonstration si le fonctionnement permanent dépasse l’enveloppe. L’exemple 12 h/j est un scénario de coût, pas un horaire déjà autorisé ou configuré.
2. Si une ouverture continue est indispensable, chiffrer le coût complet de la VM 8 Go. Ne retenir cette option que si le total respecte les 50 EUR avec marge.
3. Une VM 4 Go est une alternative budgétaire, **à valider par un essai complet de charge et de mémoire sur la VM**. Les mesures locales ne prouvent pas qu’elle supportera tous les pics de construction et d’inférence. Ne pas supprimer discrètement OCR, audio ou vision pour tenir sur cette taille.

Répartition cible, à ajuster au devis réel sans dépasser le total :

| Poste | Enveloppe de travail, pas un tarif garanti |
| --- | ---: |
| Calcul de la VM | 22 EUR |
| Disque, IP, trafic et automatisation éventuelle | 13 EUR |
| Appels Gemini éventuellement facturés | 5 EUR |
| Marge de sécurité, conversion et taxes | 10 EUR |
| **Total maximal** | **50 EUR** |

Créer des alertes de coût sur les ressources VeriClaim, par exemple à 25, 35 et 40 EUR, avec réévaluation à 40 EUR pour préserver la marge. Si la devise Azure est USD, convertir et saisir les seuils dans cette devise ; ne pas saisir « 50 » en supposant qu’il s’agit d’euros.

Un budget Azure **alerte mais n’arrête pas automatiquement la consommation** ; les données de coût sont décalées. Le plafond dépend aussi du dimensionnement, des heures autorisées et de l’arrêt effectif. [Documentation des budgets](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets).

## 4. Avant de créer la VM

Dans le [portail Azure](https://portal.azure.com/) :

1. Vérifier l’abonnement personnel prévu, son état et les crédits réellement disponibles. L’ancien montant évoqué dans les échanges n’est pas une preuve du solde actuel. Pour Students, consulter aussi le [portail Sponsorships](https://www.microsoftazuresponsorships.com/).
2. Vérifier régions autorisées, quotas vCPU et tailles disponibles.
3. Obtenir le coût complet de l’option retenue dans le calculateur/portail, avec la durée maximale et la réserve. Aucun passage à une offre payante ou taille plus chère par défaut.
4. Choisir l’heure exacte de l’arrêt du 30 décembre, en heure de Casablanca, et les plages d’ouverture si une disponibilité permanente ne tient pas dans le budget.

Le connecteur navigateur demandait une réauthentification lors du dernier contrôle ; l’accès Azure n’est pas considéré comme opérationnel. Azure CLI n’était pas disponible sur le PC au moment de la préparation. Le portail et Azure Cloud Shell permettent de poursuivre sans installer immédiatement la CLI locale.

## 5. Créer un environnement dédié

Uniquement après vérification du devis et de l’abonnement :

| Paramètre | Choix de préparation |
| --- | --- |
| Groupe de ressources | `rg-vericlaim-cellunova-demo` ou autre nom distinct disponible |
| VM | `vm-vericlaim-demo` |
| Système | Ubuntu Server 24.04 LTS x86_64, offre sans supplément éditeur |
| Taille | Option chiffrée et autorisée, CPU uniquement |
| Disque | Standard SSD, capacité à chiffrer ; 64 Go constitue un point de départ pour OS, images et volumes |
| Connexion administrative | Clé SSH ; conserver la clé privée sur le PC |
| IP publique | Une seule IP ; nom DNS public associé si disponible |
| Ports publics | 80/443 ; SSH 22 limité à l’IP de Cherif |

Ne pas ouvrir 3000, 8000, 5432 ou 8001 à Internet. Ne pas sélectionner un groupe existant de Digital COBIT. Reporter l’identifiant de la VM, son groupe, son abonnement et son nom DNS dans un document opérateur privé pour éviter toute action sur une autre ressource.

## 6. Installer et récupérer la version vérifiée

Connexion SSH avec les paramètres réels donnés par Azure :

```powershell
ssh -i C:\CHEMIN_PRIVE\cle-vericlaim azureuser@IP_PUBLIQUE
```

Sur Ubuntu, installer Docker Engine et le plugin Compose selon la [procédure officielle Docker](https://docs.docker.com/engine/install/ubuntu/). Installer aussi Git et Caddy selon la [procédure officielle Caddy](https://caddyserver.com/docs/install#debian-ubuntu-raspbian).

Vérifications :

```bash
sudo docker version
sudo docker compose version
caddy version
```

Dans un répertoire appartenant à l’opérateur, récupérer le fork, puis figer le code vérifié :

```bash
git clone --branch BRANCH_CELLUNOVA https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge.git vericlaim
cd vericlaim
git checkout 08fef7d4d7f984dbaacf8e0905a5c5ed89744efc
```

Ce commit contient les courriers professionnels et la présentation métier. Sa [CI est réussie](https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/actions/runs/48834454788) : 52 tests runner, 52 tests Docker, évaluation 4/4 + 4/4 et trois parcours navigateur. Le guide peut être plus récent que ce commit ; le récupérer séparément si nécessaire, sans changer automatiquement la version applicative.

## 7. Transférer les modèles et configurer les secrets

Les poids ne sont pas dans Git. Depuis le PC, dans le dépôt local, transférer les répertoires nécessaires sur le canal SSH privé :

```powershell
scp -i C:\CHEMIN_PRIVE\cle-vericlaim -r .\models azureuser@IP_PUBLIQUE:~/vericlaim/
```

Adapter le chemin serveur si le dépôt n’a pas été cloné dans `~/vericlaim`. Vérifier avant le transfert que `models/` ne contient que les modèles souhaités ; ne pas envoyer de photos VehiDE, de données clients ou de sauvegardes de comptes.

Arborescence attendue :

```text
models/
  yolo/VeriClaim_YOLO_pilot/best.pt
  audio/faster-whisper-base/...
  e5/multilingual-e5-small-int8/onnx/...
  ocr/PP-OCRv5_mobile_det/...
  ocr/latin_PP-OCRv5_mobile_rec/...
```

Conserver les manifestes et vérifier les empreintes. Le SHA-256 du YOLO actuel est :

```text
218380b2044327a780173c1848d862d0845f6af96b2e35f7bb687e35edd9887d
```

Sur le serveur :

```bash
sha256sum models/yolo/VeriClaim_YOLO_pilot/best.pt
test -f .env || cp .env.example .env
chmod 600 .env
```

La commande de copie ci-dessus concerne une nouvelle installation : si `.env` existe déjà, le préserver. L’éditer localement sur le serveur. Ne pas afficher son contenu dans les logs ni le pousser dans Git.

Paramètres à renseigner :

```dotenv
APP_PROFILE=HACKATHON_AXA
APP_MODE=hybrid
GEMINI_MODEL=gemini-3.5-flash-lite
COOKIE_SECURE=true
APP_ORIGINS=https://NOM_DNS_PUBLIC
```

Ajouter `GEMINI_API_KEY` de manière privée, sans inclure sa valeur dans ce guide. `NOM_DNS_PUBLIC` doit être remplacé par le véritable nom DNS. Les overrides modèles définissent leurs chemins dans les conteneurs : ne pas réutiliser les chemins Windows sur Ubuntu. Le mot de passe gestionnaire initial peut être généré automatiquement ; aucun secret par défaut n’est à inventer dans les fichiers publics.

## 8. Démarrer les services et prévoir les redémarrages

Les fichiers locaux n’imposent pas une relance automatique après démarrage de la VM. Préparer le répertoire privé :

```bash
mkdir -p .runtime
chmod 700 .runtime
```

Puis créer `.runtime/compose.cloud-restart.yaml` :

```yaml
services:
  db:
    restart: unless-stopped
  api:
    restart: unless-stopped
  web:
    restart: unless-stopped
  ocr:
    restart: unless-stopped
```

Définir une fonction pratique dans le shell Ubuntu courant :

```bash
dc() {
  sudo docker compose \
    -f compose.yaml \
    -f compose.models.yaml \
    -f compose.audio.yaml \
    -f compose.e5.yaml \
    -f compose.ocr.yaml \
    -f .runtime/compose.cloud-restart.yaml "$@"
}
dc config --quiet
dc up --build -d --wait --wait-timeout 300
dc ps
curl --fail http://127.0.0.1:8000/health
```

Utiliser `config --quiet` pour vérifier sans afficher les secrets résolus. L’inférence est CPU et le premier chargement peut être plus lent. Vérifier mémoire et latence sur la VM choisie ; ne pas présenter les mesures du PC comme des mesures Azure.

Récupérer l’accès opérateur dans un emplacement privé :

```bash
mkdir -p .runtime
chmod 700 .runtime
dc cp api:/storage/manager-access.json .runtime/cloud-manager-access.json
chmod 600 .runtime/cloud-manager-access.json
```

Consulter ce fichier uniquement côté opérateur. Les comptes clients continuent à utiliser les sessions du portail ; le mot de passe jury décrit ci-dessous est une protection supplémentaire d’accès à la démonstration.

## 9. Activer HTTPS et l’accès jury

1. Associer le véritable nom DNS public à l’IP de la VM.
2. Vérifier qu’il résout depuis un réseau externe.
3. Configurer Caddy sur la VM, avec uniquement un relais vers `127.0.0.1:3000`.
4. Protéger l’entrée par un accès jury. Générer le hash de mot de passe avec `caddy hash-password` en saisie interactive ; ne pas mettre le mot de passe en clair dans une commande ou dans Git.

Exemple de `/etc/caddy/Caddyfile`, **à compléter**, pas à recopier avec les placeholders :

```caddyfile
NOM_DNS_PUBLIC {
    basic_auth {
        jury HASH_BCRYPT_A_GENERER
    }
    request_body {
        max_size 33MB
    }
    reverse_proxy 127.0.0.1:3000
}
```

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

Caddy peut obtenir automatiquement un certificat pour un nom DNS public dont il peut prouver le contrôle. Vérifier le certificat réel et l’accès en HTTPS ; ne pas utiliser l’adresse IP seule en supposant un certificat publiquement approuvé. [HTTPS Caddy](https://caddyserver.com/docs/automatic-https), [authentification Caddy](https://caddyserver.com/docs/caddyfile/directives/basic_auth).

Les limites de fichiers existent dans l’application et l’exemple limite la taille des requêtes. **Un limiteur de débit HTTP général n’est pas encore implémenté dans le dépôt.** Garder l’accès restreint au jury ; avant une inscription ouverte au public, ajouter et tester la limitation des tentatives de connexion, dépôts et analyses. Ce guide ne transforme pas le prototype en service d’assurance de production.

## 10. Recette obligatoire sur l’URL publique

Depuis un navigateur externe, après HTTPS :

- accéder avec la protection jury, créer un compte client et vérifier la connexion ;
- déposer les trois pièces de `TEST_CLIENT_VERICLAIM/PIECES_A_DEPOSER` avec les paramètres du guide de test local ;
- vérifier présence d’observations YOLO/Gemini, transcription horodatée, preuve OCR et recherche contractuelle ;
- vérifier le calcul 1 850 − 300 = 1 550 EUR, puis l’approbation du gestionnaire et le courrier professionnel ;
- retirer le devis depuis un nouveau dossier pour vérifier demande de complément, nouvelle version et nouvel examen ;
- vérifier qu’un autre client ne peut pas consulter les pièces ni la lettre ;
- vérifier qu’une absence de consentement distant garde les pièces locales et qu’une indisponibilité de prestataire ne fabrique pas de résultat ;
- redémarrer la VM, puis vérifier les quatre services, la base, les pièces et les validations conservées ;
- relever mémoire, durée et erreurs sur Azure, ainsi que le coût constaté.

Les contrôles existants sont synthétiques : un devis PNG et sa version PDF scannée, une image illisible, une voix générée et son bruitage, les exemples du kit. Ils ne prouvent pas la performance sur tous les devis réels. L’extraction financière actuelle vise surtout le total TTC en EUR ; les devis en MAD et toutes les mises en page ne sont pas pris en charge automatiquement.

## 11. Programmer le 30 décembre et contrôler les frais

**La date validée est le 30/12/2026, heure de Casablanca. Rien n’est encore programmé.**

Avant d’ouvrir au jury :

1. Définir l’heure exacte, vérifier sa conversion UTC et enregistrer ce paramètre dans l’exploitation.
2. Prévoir une action **ponctuelle de désallocation** de cette VM à cette date : par exemple un runbook Azure Automation avec identité managée, droits limités à VeriClaim et planification unique. Chiffrer aussi cette automatisation si nécessaire. Aucun secret LLM ne lui est nécessaire.
3. Tester une désallocation puis un redémarrage contrôlé avant de dépendre de cette programmation. Vérifier le résultat Azure `PowerState/deallocated` ; un simple `shutdown` dans Ubuntu n’est pas suffisant.
4. Si des démarrages quotidiens ont été ajoutés, les faire expirer avant tout redémarrage postérieur à l’arrêt final. L’arrêt quotidien de la page « Auto-shutdown » n’est pas à lui seul une programmation ponctuelle au 30 décembre.
5. Prévoir un contrôle opérateur après l’heure programmée. Ne pas dépendre uniquement d’une tâche sur le PC, qui pourrait être éteint.

Commande de désallocation, **dans Azure Cloud Shell**, avec les véritables paramètres de cette installation :

```bash
az account set --subscription ID_ABONNEMENT_VERIFIE
az vm deallocate --resource-group rg-vericlaim-cellunova-demo --name vm-vericlaim-demo
az vm get-instance-view --resource-group rg-vericlaim-cellunova-demo --name vm-vericlaim-demo --query 'instanceView.statuses[].code' --output tsv
```

Ces commandes ne sont pas exécutées par le présent guide. Vérifier le groupe et la VM avant l’action. La désallocation coupe le calcul facturé, **mais les disques et certaines ressources réseau peuvent rester facturés**. Sauvegarder les données nécessaires, puis décider séparément avec Cherif quelles ressources supprimer pour arrêter les frais résiduels. Ne pas supprimer de groupe, disque, IP ou volume sans cette décision ; ne jamais agir sur Digital COBIT.

Sources : [états et facturation Azure](https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing), [commande de désallocation](https://learn.microsoft.com/en-us/cli/azure/vm#az-vm-deallocate), [arrêt automatique](https://learn.microsoft.com/en-us/azure/virtual-machines/auto-shutdown-vm).

## 12. Prochaine action

**Rétablir l’accès Azure et obtenir le devis complet de la VM autorisée**, avec heure d’arrêt et plage de disponibilité. Le budget de 50 EUR et la date du 30 décembre sont déjà fournis : il n’est pas nécessaire de les redemander. Aucun nouvel abonnement LLM n’est requis ; seule la clé Gemini existante doit être provisionnée de manière privée pour conserver le mode hybride.
