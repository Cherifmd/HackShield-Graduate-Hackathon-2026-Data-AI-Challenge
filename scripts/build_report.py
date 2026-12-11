"""Rebuild the submission PDF from measured results and approved team attribution."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image

ROOT=Path(__file__).resolve().parents[1]
METRICS=json.loads((ROOT/'results/metrics.json').read_text(encoding='utf-8'))
VISION_ARCHITECTURE=ROOT/'docs/assets/architecture-vision.png'
TEAL=colors.HexColor('#17665c'); INK=colors.HexColor('#233c3c'); PALE=colors.HexColor('#eef4e9')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle('Cover',fontName='Times-Roman',fontSize=40,leading=44,textColor=INK,spaceAfter=20))
styles.add(ParagraphStyle('Kicker',fontSize=9,leading=14,textColor=TEAL,spaceAfter=15))
styles['Heading1'].textColor=TEAL; styles['Heading1'].fontSize=22
styles['Heading2'].textColor=INK; styles['Heading2'].fontSize=13
styles['BodyText'].fontSize=10; styles['BodyText'].leading=16; styles['BodyText'].spaceAfter=9
styles.add(ParagraphStyle('Caption',fontSize=8,leading=12,textColor=colors.HexColor('#71817c')))
story=[]


def p(text,style='BodyText'):
    story.append(Paragraph(escape(text),styles[style]))


def table(rows,widths=None):
    wrapped=[[Paragraph(escape(str(v)),styles['BodyText']) for v in row] for row in rows]
    obj=Table(wrapped,colWidths=widths,repeatRows=1,hAlign='LEFT')
    obj.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),PALE),('TEXTCOLOR',(0,0),(-1,0),TEAL),('LINEBELOW',(0,0),(-1,0),.7,TEAL),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#dfe4df')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),9),('LEFTPADDING',(0,0),(-1,-1),9)]))
    story.append(obj); story.append(Spacer(1,12))


p('CELLUNOVA · HACKSHIELD GRADUATE HACKATHON 2026','Kicker')
p('VeriClaim','Cover')
p('Des décisions qui s’expliquent.','Heading1')
p('Rapport technique et résultats — HackShield 2026','Heading2')
p('Équipe CELLUNOVA — CHERIF MADANI et FAYCAL NABIL','Heading2')
p('Profil exclusif HACKATHON_AXA. Prototype de traitement de sinistres automobiles fictifs, avec preuves structurées, clauses vérifiables et intervention humaine sur les cas ambigus.')
p('Fork : github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge')
p('Branche : BRANCH_CELLUNOVA. Hébergement cible sur VPS ; configuration et recette distante réalisées séparément.')
p('Résultat fonctionnel','Heading2')
table([['Dossier public','Décision / route','Calcul / justification'],['001','covered / automatic','1 850 − 300 = 1 550 EUR ; C-01 et C-05'],['002','undetermined / human_review','Devis absent ; C-03 ; risque inconnu'],['003','undetermined / fraud_review','Dates et montants contradictoires ; C-01 et C-04'],['004','not_covered / automatic','Panne sans collision assurée ; C-02']], [2.4*cm,6*cm,8*cm])
p('Membres : CHERIF MADANI et FAYCAL NABIL. Les adresses e-mail et les accès opérateur restent privés.','Caption')
story.append(PageBreak())
p('01 / Une chaîne déterministe et traçable','Heading1')
p('Architecture et isolation','Heading2')
drawing=Drawing(460,215)
boxes=[(0,160,140,40,'Pièces / formulaire'),(160,160,140,40,'Extraction bornée'),(320,160,140,40,'EvidenceStore validé'),(0,80,140,40,'Contrat C-01 à C-05'),(160,80,140,40,'Cohérence / risque'),(320,80,140,40,'Arbitre pur'),(320,0,140,40,'Décision / projet PDF')]
for x,y,w,h,label in boxes:
    drawing.add(Rect(x,y,w,h,rx=5,ry=5,fillColor=PALE,strokeColor=colors.HexColor('#cad9cb')))
    drawing.add(String(x+w/2,y+16,label,fontName='Helvetica',fontSize=9,textAnchor='middle',fillColor=INK))
for x1,y1,x2,y2 in [(140,180,160,180),(300,180,320,180),(390,160,390,120),(140,100,160,100),(300,100,320,100),(390,80,390,40)]: drawing.add(Line(x1,y1,x2,y2,strokeColor=TEAL))
story.append(drawing)
p('FastAPI et Pydantic reçoivent les deux formats du kit. Les pièces brutes restent sur un volume distinct ; PostgreSQL et pgvector restent sur un réseau interne. Next.js présente sources, preuves et décision. La migration et le chargement des exemples sont idempotents.')
p('L’orchestrateur fixe le graphe et les délais : concurrence 2, processus terminables, une seule reprise transitoire. Chaque agent expose modèle, version, durée et erreurs. L’arbitre reçoit uniquement un snapshot validé ; un test avec audit interdisant fichiers, réseau et base reproduit la même décision.')
p('Recherche et règles','Heading2')
p('Le contrat est découpé en cinq sections versionnées par SHA-256. BM25 fonctionne sans clé ; un adaptateur E5 local ajoute la recherche dense et une fusion RRF. Le repli lexical conserve toutes les conditions et exclusions. Les citations sont contrôlées en existence, applicabilité et soutien du calcul.')
p('La franchise est calculée avec Decimal et plancher zéro. Les pièces manquantes ne prouvent pas une fraude. Le risque utilise le maximum des poids des contradictions liées, sans addition de signaux corrélés. La disponibilité est explicite ; les scores inconnus sont exclus des moyennes et du routage.')
story.append(PageBreak())
if not VISION_ARCHITECTURE.is_file():
    raise SystemExit('Image requise : docs/assets/architecture-vision.png. Fournir le schéma approuvé avant de reconstruire le rapport.')
p('02 / Architecture de l’analyse visuelle','Heading1')
p('Schéma de l’équipe CELLUNOVA — retranscription vectorielle','Heading2')
p('Le contrôle de qualité précède les observations du pilote YOLO et de Gemini Vision. Les sorties des deux modèles restent distinctes et traçables dans l’EvidenceStore.')
image_width,image_height=ImageReader(str(VISION_ARCHITECTURE)).getSize()
image_scale=min(470/image_width,510/image_height)
vision_image=Image(str(VISION_ARCHITECTURE),width=image_width*image_scale,height=image_height*image_scale)
vision_image.hAlign='CENTER'
story.append(vision_image)
story.append(Spacer(1,10))
p('Lecture du schéma : « comparaison des résultats » désigne l’examen des observations distinctes, sans fusion apprise ni accord chiffré entre modèles. Gemini nécessite le mode hybride et l’autorisation de transmission ; le contrôle de qualité reste heuristique. L’auditeur confronte les preuves du dossier, puis l’arbitre aveugle propose une décision ou une revue. La vision ne détermine ni coût, ni garantie, ni fraude.','Caption')
story.append(PageBreak())
p('03 / Mesurer ce qui a été exécuté','Heading1')
pub=METRICS['public']; held=METRICS['heldout']
table([['Mesure','Effectif / résultat','Limite'],['Décision publique',f"{pub['n']} cas ; {pub['decision_accuracy']*100:.0f} %",'Régression publique ; pas de généralisation'],['Routage public',f"{pub['routing_accuracy']*100:.0f} %",'Référence officielle fournie'],['Variantes séparées',f"{held['n']} cas ; {held['accuracy']*100:.0f} %",'Construits avant règles ; désormais publiés'],['Citations existantes',f"{pub['valid_citations']} ; {pub['citation_validity_rate']*100:.0f} %",'Pertinence déterministe ; audit humain indépendant à faire'],['Latence moyenne / p95',f"{pub['latency_mean_ms']:.1f} / {pub['latency_p95_ms']:.1f} ms",'Une exécution par dossier ; matériel/runtime précisés dans JSON'],['Extraction TTC','3/3 références au même devis','Un seul document synthétique indépendant']], [4.2*cm,5.2*cm,7*cm])
comparison_path=ROOT/'results/mode-comparison.json'
if comparison_path.is_file():
    comparison=json.loads(comparison_path.read_text(encoding='utf-8'))
    summary=' ; '.join(name+' : '+str(round(row['mean_ms']))+' ms' for name,row in comparison['modes'].items())
    p('Moyennes sur les quatre cas synthétiques publics, par exécutions séparées : '+summary+'. Ces relevés ne permettent pas de déduire un gain de vitesse ou de précision photo en combinant les modèles.')
p('Tests de robustesse','Heading2')
p('Cas normal puis devis retiré, date modifiée, doublon, fichier illisible, indisponibilité fournisseur, instruction malveillante dans un document, citation inventée et vraie clause hors sujet. Réception incomplète, accès aux sources et correction humaine sans écrasement sont testés. Le navigateur vérifie lettre PDF, revue humaine, revue spécialisée et largeur mobile.')
p('Écarts documentés','Heading2')
p('Sample-claim : la police intégrée ne donne aucune date de validité ; le moteur s’abstient plutôt que de les inventer. Cas 004 : le devis de carrosserie est potentiellement hors sujet pour une panne moteur, et ne produit pas un faux signal financier ; une variante avec devis moteur pertinent est évaluée séparément.')
p('Aucun label de fraude avérée : précision, rappel, PR-AUC et taux de faux positifs de fraude non calculables. La comparaison véhicule/zone exacte peut nécessiter une revue de synonymes ou de variantes. Les règles 0,65 / seuil 0,60 sont explicites et non calibrées.')
story.append(PageBreak())
p('04 / Modèles, données et limites','Heading1')
table([['Composant','État réel','Conditions'],['TXT / PDF texte','Extraction locale vérifiée','Formulaire et document opérationnels'],['Gemini Flash-Lite','Appels synthétiques réels réussis','gemini-3.5-flash-lite ; aucune performance photo déduite'],['YOLO11n / VehiDE','Pilote intégré, sept classes et SHA vérifiés','Validation modeste, aucun test photo indépendant fourni'],['OCR / audio / E5','Inférences locales réelles sur contrôles synthétiques','Paddle mobile latin, Whisper Base, E5 int8 ; aucun téléchargement au démarrage']], [4.2*cm,5.6*cm,6.6*cm])
p('VehiDE est annoncé Apache 2.0 par le kit ; licence et droits de redistribution à confirmer dans le runtime Kaggle. Ultralytics propose AGPL-3.0 et licence entreprise selon les conditions d’usage. Aucun achat de licence, ni publication de photos ou de poids sans vérification. Sources : docs.ultralytics.com/models/yolo11 ; ultralytics.com/license ; page Kaggle VehiDE ; aistudio.google.com/docs/models et /pricing.')
p('Le notebook fixe graine, versions, GPU, chemins, validation des groupes et des partitions ; affiche 20 superpositions ; prévoit une époque de contrôle puis 30 époques maximum ; conserve checkpoints privés, métriques de test, latence et empreinte des poids. La comparaison YOLO/Gemini/combinaison sur photos autorisées reste non mesurée sans les sorties vérifiées.')
p('Coûts et reproductibilité','Heading2')
p('Le mode local n’appelle aucun fournisseur : coût API nul ; CPU et électricité non mesurés. En hybride, les tokens sont consignés, le coût final du palier du compte reste inconnu. Le socle Compose comprend web, API et base ; un quatrième service OCR local privé complète la configuration multimodale. Les tests ne dépendent pas d’un fournisseur externe. Secrets exclus de Git, du contexte Docker et des journaux.')
p('Exécution : docker compose up --build -d ; ouvrir http://localhost:3000. Vérification : docker compose exec -T api python -m pytest -q ; docker compose exec -T api python -m app.evaluate --output /results. Aucun workflow de déploiement.')
p('Améliorations : test photo indépendant avec groupes véhicules vérifiés ; benchmark sur voix et documents réels autorisés ; normalisation sémantique des véhicules/zones ; SSO, organisations et durcissement Internet ; calibration et évaluation sur une population pertinente. Les comptes, sessions, droits par propriétaire et validations existent dans la démonstration locale.')
p('Fin de périmètre vérifié : préparation locale et GitHub, écarts explicités. Le VPS est configuré séparément ; aucune disponibilité publique ni recette distante n’est attestée ici. Aucun envoi réel de courrier.','Caption')


story.append(PageBreak())
p('05 / Pilote YOLO et remplacement des poids','Heading1')
p('Le premier modèle YOLO11n ajusté sur VehiDE a été fourni par Cherif. Les fichiers privés ne sont ni copiés dans Git ni intégrés aux images Docker ; un volume en lecture seule expose les poids vérifiés.')
p('Sept classes brutes : be_den, mat_bo_phan, mop_lom, rach, thung, tray_son, vo_kinh. Leur vocabulaire est comparé au checkpoint avant inférence ; les libellés sont conservés sans traduction incertaine.')
table([['Source des métriques','Précision','Rappel','mAP50 / mAP50-95'],['Résumé fourni par Cherif','31,6 %','28,0 %','25,6 % / 12,5 %'],['CSV de validation, époque 27','30,985 %','28,366 %','25,636 % / 12,494 %']], [6.1*cm,3*cm,3*cm,4.3*cm])
p('Le manifeste contient 1 098 images train et 156 val, aucun test indépendant ni groupe véhicule. Les chiffres sont donc présentés comme validation ; la séparation des véhicules et quasi-doublons ne peut pas être certifiée avec ces seuls artefacts. Les écarts entre résumé utilisateur et CSV restent explicitement attribués à leurs sources.')
p('Précision et rappel modestes impliquent faux positifs et dommages manqués. Une absence de boîte ne prouve pas une absence de dommage. Les détections restent exploratoires et n’alimentent aucun calcul de coût, de fraude ou de couverture.')
smoke_path=ROOT/'results/yolo-smoke.json'
if smoke_path.is_file():
    smoke=json.loads(smoke_path.read_text(encoding='utf-8'))
    p('Inférence réelle vérifiée sur pixels synthétiques : '+smoke['status']+'. Premier appel : '+str(smoke['first_inference_ms'])+' ms ; appel chaud : '+str(smoke['warm_inference_ms'])+' ms. Ces contrôles ne sont pas un benchmark photo.')
p('L’EvidenceStore enregistre identifiant et version du modèle, SHA-256, classes, seuil, dimensions originales, boîtes xyxy en pixels et scores. Gemini et YOLO produisent des preuves distinctes ; un échec d’un fournisseur ne supprime pas les observations indépendantes de l’autre.')
p('Pour le modèle v2 : ajouter un modèle dans config/vision-models.json, conserver v1, sélectionner YOLO_MODEL_ID et fournir un nouveau chemin privé et son empreinte. Le vocabulaire est contrôlé avant chargement. Les snapshots passés conservent leur modèle et empreinte ; les règles contractuelles ne changent pas.')
p('SHA-256 pilote : 218380b2044327a780173c1848d862d0845f6af96b2e35f7bb687e35edd9887d','Caption')

story.append(PageBreak())
p('06 / Du client au PDF validé','Heading1')
p('Extension locale du 11 décembre 2026','Heading2')
p('Un compte client sélectionne une police fictive du registre, indépendante de sa déclaration. Le gestionnaire demande un complément ; le client ajoute les pièces ; une nouvelle révision préserve les informations initiales. Après analyse, le gestionnaire approuve une proposition déterminée. Le PDF est lié au run et à cette validation immuable. Une proposition indéterminée ne peut pas être approuvée ; aucune lettre réelle n’est envoyée.')
p('Sessions serveur, cookie HttpOnly SameSite Strict, mots de passe scrypt, vérification du propriétaire et contrôle d’origine. Les accès opérateur sont dans un fichier privé. Toute révision nécessite un nouveau consentement pour une transmission distante ; les pièces ajoutées à un exemple du kit n’héritent pas de son autorisation. Les données de tiers ne sont pas envoyées sans droits.')
p('File persistante à un worker, pièces en deux processus au maximum, déduplication des soumissions et reprise bornée après redémarrage. La progression présente les événements observés ; le suivi opérationnel distingue file, exécution, échecs, tentatives, latences et tokens. Coût facturé non supposé.')
p('Contrôles de modèles réels','Heading2')
audio_path=ROOT/'results/audio-smoke.json'
ocr_path=ROOT/'results/ocr-smoke.json'
e5_path=ROOT/'results/e5-smoke.json'
rows=[['Contrôle','Observation','Limite']]
if audio_path.is_file():
    audio=json.loads(audio_path.read_text(encoding='utf-8'))
    rows.append(['Whisper Base CPU int8',f"WER clair {audio['samples'][0]['wer']:.3f}, bruité {audio['samples'][1]['wer']:.3f} ; silence sans transcription",'Une phrase et une voix synthétique Hortense, aucune généralisation'])
if ocr_path.is_file():
    ocr=json.loads(ocr_path.read_text(encoding='utf-8'))
    rows.append(['PaddleOCR mobile latin','Devis PNG et PDF image : 1 850 EUR extraits ; image blanche en revue humaine','Un devis généré, pas un benchmark documentaire indépendant'])
if e5_path.is_file():
    e5=json.loads(e5_path.read_text(encoding='utf-8'))
    rows.append(['E5 int8 + BM25 / RRF',f"Accord top-1 {e5['top1_agreement']:.0%} sur {len(e5['queries'])} requêtes synthétiques ; 384 dimensions",'Pertinence assignée par les auteurs, cinq clauses toujours examinées'])
table(rows,[4.2*cm,6.1*cm,6.1*cm])
complete_path=ROOT/'results/complete-journey.json'
if complete_path.is_file():
    complete=json.loads(complete_path.read_text(encoding='utf-8'))
    p(f"Dossier multimodal réel : {complete['piece_count']} pièces fictives, audio horodaté, devis photographié via OCR, YOLO et {complete['gemini_successful_observations']} observation(s) Gemini, contrat E5/BM25, calcul 1 550 EUR, validation et PDF client. Contrôle unique en {complete['seconds']:.1f} s ; ce n’est pas une mesure représentative de latence. Relevé : results/complete-journey.json.")
p('Paddle est un service interne séparé pour isoler ses contraintes NumPy. Les poids restent montés en lecture seule et leurs empreintes sont vérifiées. L’audio est plafonné à 180 secondes ; ses faits explicites restent des hypothèses à confirmer et ne remplacent pas un devis. Une différence audio/formulaire demande une revue humaine sans score acoustique de fraude.')
p('Une seule famille contractuelle HACKATHON_AXA est supportée. L’import arbitraire de contrats, les contradictions narratives générales, la performance de terrain, le SSO et le déploiement ne sont pas revendiqués. Le modèle YOLO reste le pilote v1 jusqu’à annonce d’une nouvelle version par Cherif.','Caption')


def footer(canvas,doc):
    canvas.setStrokeColor(colors.HexColor('#dfe4df'));canvas.line(42,43,553,43)
    canvas.setFont('Helvetica',8);canvas.setFillColor(TEAL)
    canvas.drawString(42,29,'VeriClaim / CELLUNOVA · Rapport public · Données fictives')
    canvas.drawRightString(553,29,str(doc.page))


path=ROOT/'docs/VeriClaim_CELLUNOVA_rapport_public.pdf'
doc=SimpleDocTemplate(str(path),topMargin=42,bottomMargin=60,leftMargin=42,rightMargin=42,title='VeriClaim - CELLUNOVA - Rapport technique',author='CHERIF MADANI et FAYCAL NABIL - CELLUNOVA')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(str(path))
