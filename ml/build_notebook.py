"""Generate a standalone notebook embedding the audited converter (no GitHub dependency)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
cells = []


def md(text):
    cells.append({'cell_type':'markdown','metadata':{},'source':text.splitlines(True)})


def code(text):
    cells.append({'cell_type':'code','execution_count':None,'metadata':{},'outputs':[],'source':text.splitlines(True)})


md('''# VeriClaim · CELLUNOVA · YOLO11n / VehiDE
Profil HACKATHON_AXA. Notebook autonome, sans clé dans les cellules ni les sorties.
Dans Colab : Exécution → Modifier le type d'exécution → GPU gratuit. Aucun achat.
Vérifier la licence réelle VehiDE sur [Kaggle](https://www.kaggle.com/datasets/hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection), les droits de traitement, et les conditions [Ultralytics](https://www.ultralytics.com/license) avant de continuer. Apache 2.0 annoncé par le kit, à confirmer. Ultralytics : AGPL-3.0 ou licence entreprise ; ne pas acheter automatiquement.
Les groupes véhicule doivent être vérifiés : l'empreinte exacte seule ne détecte pas plusieurs vues d'un même véhicule. Fournir un manifeste image → groupe, et revoir les quasi-doublons avant de l'approuver.
Les photos et poids restent privés. Aucun envoi à Gemini dans ce notebook. Les mesures ne sont produites qu'après une vraie exécution.''')
code('''%pip install -q ultralytics==8.4.14 pillow==12.1.1 matplotlib==3.10.8 kagglehub==0.4.3
''')
code('''import os, json, random, hashlib, platform, shutil, time
from pathlib import Path
import torch, numpy as np
SEED = 42
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
assert torch.cuda.is_available(), 'GPU gratuit indisponible : arrêter l’entraînement et continuer le prototype local.'
print({'python':platform.python_version(), 'torch':torch.__version__, 'gpu':torch.cuda.get_device_name(0), 'seed':SEED})
LICENSE_REVIEWED = False  # passer à True après lecture et vérification des droits
GROUPS_REVIEWED = False  # après inspection des véhicules et quasi-doublons
assert LICENSE_REVIEWED, 'Valider les licences et les droits avant téléchargement.'
''')
code('''# Authentification Kaggle via interface ou Colab Secrets seulement si demandée.
# Ne jamais afficher un secret ou uploader kaggle.json dans le dépôt.
import kagglehub
DATA_ROOT = Path(kagglehub.dataset_download('hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection'))
print('Runtime dataset:', DATA_ROOT)
print('Annotations disponibles:', [str(p.relative_to(DATA_ROOT)) for p in DATA_ROOT.rglob('*.json')][:40])
''')
code('''# ADAPTER après inspection, sans renommer les données originales.
IMAGE_ROOT = DATA_ROOT / 'image'
ANNOTATIONS = {'train': str(DATA_ROOT/'0Train_via_annos.json'), 'val': str(DATA_ROOT/'0Val_via_annos.json')}
# Ajouter test si fourni. Sinon 15 % des groupes train seront réservés avant réglage.
CLASS_KEY = 'damage'  # vérifier region_attributes dans les JSON réels
GROUPS_PATH = Path('/content/vehicle_groups.json')  # {"image.jpg":"vehicle-verified-01", ...}
OUTPUT = Path('/content/vericlaim_yolo')  # répertoire neuf / vide
PRIVATE_BACKUP = Path('/content/drive/MyDrive/VeriClaim-private')
# Monter Drive privé avant entraînement pour sauvegarder les checkpoints à chaque époque.
from google.colab import drive
drive.mount('/content/drive')
PRIVATE_BACKUP.mkdir(parents=True, exist_ok=True)
''')
code("# Convertisseur embarqué, testé localement\n" + (ROOT/'convert_via.py').read_text(encoding='utf-8').split("if __name__ == '__main__':")[0])
code('''# Inspection réelle des clés, classes, types de formes et fichiers absents.
from collections import Counter
raw_rows = [r for p in ANNOTATIONS.values() for r in records(p)]
print('Exemple de structure:', raw_rows[0] if raw_rows else 'vide')
shapes, values, missing = Counter(), Counter(), []
for row in raw_rows:
    if not (IMAGE_ROOT/row['filename']).is_file(): missing.append(row['filename'])
    regions = row.get('regions', [])
    if isinstance(regions, dict): regions = list(regions.values())
    for r in regions:
        shapes[r['shape_attributes']['name']] += 1
        label = r['region_attributes'].get(CLASS_KEY)
        if isinstance(label, dict):
            selected = [k for k,v in label.items() if v]
            assert len(selected)==1, 'Classe ambiguë'
            label = selected[0]
        assert isinstance(label,str) and label, 'Adapter CLASS_KEY après inspection'
        values[label] += 1
print({'shapes':dict(shapes),'classes':dict(values),'missing_count':len(missing)})
assert not missing, 'Images manquantes : corriger les chemins'
CLASSES = sorted(values)
assert GROUPS_REVIEWED and GROUPS_PATH.is_file(), 'Fournir et vérifier les groupes véhicule/duplicats avant partitionnement'
manifest = convert(IMAGE_ROOT, ANNOTATIONS, OUTPUT, CLASSES, json.loads(GROUPS_PATH.read_text()), CLASS_KEY, SEED)
print(Counter(r['split'] for r in manifest))
''')
code('''# Au moins 20 superpositions aléatoires à examiner AVANT tout entraînement.
import matplotlib.pyplot as plt
import matplotlib.patches as patches
assert len(manifest)>=20, '20 exemples minimum pour inspection'
sample = random.Random(SEED).sample(manifest,20)
fig, axes = plt.subplots(5,4,figsize=(16,20))
for ax,row in zip(axes.flat,sample):
    path = OUTPUT/row['target']
    im = Image.open(path); w,h=im.size
    ax.imshow(im); ax.set_title(row['split']); ax.axis('off')
    label_path = OUTPUT/'labels'/row['split']/(path.stem+'.txt')
    for line in label_path.read_text().splitlines():
        if not line.strip(): continue
        c,x,y,bw,bh=map(float,line.split())
        ax.add_patch(patches.Rectangle(((x-bw/2)*w,(y-bh/2)*h),bw*w,bh*h,fill=False,color='red'))
        ax.text(x*w,y*h,CLASSES[int(c)],color='red')
plt.tight_layout(); plt.show()
OVERLAYS_APPROVED = False  # passer à True après inspection
''')
code('''# Sous-ensemble représentatif jusqu'à 3000 images TRAIN uniquement.
# Sélection par classe, ordre aléatoire fixe. Validation/test restent intacts.
assert OVERLAYS_APPROVED, 'Inspecter les 20 superpositions'
train_rows=[r for r in manifest if r['split']=='train']
random.Random(SEED).shuffle(train_rows)
selected={}
for class_id in range(len(CLASSES)):
    matching=[r for r in train_rows if any(l.startswith(str(class_id)+' ') for l in (OUTPUT/'labels/train'/(Path(r['target']).stem+'.txt')).read_text().splitlines())]
    for r in matching[:max(1,1000//len(CLASSES))]: selected[r['target']]=r
for r in train_rows:
    if len(selected)>=min(3000,len(train_rows)): break
    selected[r['target']]=r
train_list=OUTPUT/'train-selected.txt'
train_list.write_text('\\n'.join(str(OUTPUT/r) for r in selected)+'\\n')
cfg=json.loads((OUTPUT/'data.yaml').read_text()); cfg['train']=str(train_list)
(OUTPUT/'selected.yaml').write_text(json.dumps(cfg))
smoke=OUTPUT/'train-smoke.txt'
smoke.write_text('\\n'.join(str(OUTPUT/r) for r in list(selected)[:32])+'\\n')
smoke_cfg=cfg|{'train':str(smoke)}
(OUTPUT/'smoke.yaml').write_text(json.dumps(smoke_cfg))
PARAMS={'seed':SEED,'imgsz':640,'batch':8,'epochs':30,'patience':7,'workers':2,'device':0,'deterministic':True}
(PRIVATE_BACKUP/'parameters.json').write_text(json.dumps(PARAMS|{'classes':CLASSES,'train_count':len(selected),'license_reviewed':True},indent=2))
shutil.copy2(OUTPUT/'manifest.json',PRIVATE_BACKUP/'manifest.json')
from ultralytics import YOLO
model=YOLO('yolo11n.pt')
model.train(data=str(OUTPUT/'smoke.yaml'),epochs=1,imgsz=640,batch=8,workers=2,device=0,seed=SEED,project=str(PRIVATE_BACKUP),name='smoke')
''')
code('''# En cas de mémoire insuffisante : réduire batch à 4 puis 2 et relancer, sans achat.
model=YOLO('yolo11n.pt')
model.train(data=str(OUTPUT/'selected.yaml'),project=str(PRIVATE_BACKUP),name='train',save=True,save_period=1,**PARAMS)
best=PRIVATE_BACKUP/'train/weights/best.pt'
assert best.is_file(), 'Entraînement non terminé / poids absents'
''')
code('''# Test isolé une seule fois, après sélection sur validation. Ne pas régler sur ces résultats.
trained=YOLO(str(best))
metrics=trained.val(data=str(OUTPUT/'data.yaml'),split='test',device=0,plots=True,project=str(PRIVATE_BACKUP),name='test')
test_images=list((OUTPUT/'images/test').glob('*'))
trained.predict(str(test_images[0]),verbose=False,device=0)  # warm-up
latencies=[]
for p in test_images:
    torch.cuda.synchronize(); start=time.perf_counter()
    trained.predict(str(p),verbose=False,device=0)
    torch.cuda.synchronize(); latencies.append((time.perf_counter()-start)*1000)
report={'precision':float(metrics.box.mp),'recall':float(metrics.box.mr),'mAP50':float(metrics.box.map50),'mAP50_95':float(metrics.box.map),'test_n':len(test_images),'latency_mean_ms':float(np.mean(latencies)),'latency_p95_ms':float(np.percentile(latencies,95)),'weights_sha256':hashlib.sha256(best.read_bytes()).hexdigest(),'params':PARAMS,'classes':CLASSES,'status':'measured_colab'}
(PRIVATE_BACKUP/'metrics.json').write_text(json.dumps(report,indent=2))
print(report)
print('Transmettre best.pt et metrics.json par canal privé autorisé. Ne pas publier les photos ou sorties sensibles.')
''')
md('''## Retour au prototype
Configurer YOLO_WEIGHTS_PATH, YOLO_WEIGHTS_SHA256 et YOLO_ORIGIN_APPROVED=true seulement après vérification de l'origine. Le score de détection ne représente ni coût, ni fraude, ni couverture. Comparaison YOLO/Gemini/combinaison à faire séparément sur les mêmes images dont les droits d'envoi sont établis. Aucun chiffre photo n'est disponible tant que ces cellules ne sont pas exécutées et vérifiées.''')
notebook={'cells':cells,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'},'colab':{'provenance':[]},'accelerator':'GPU'},'nbformat':4,'nbformat_minor':5}
(ROOT/'train_yolo.ipynb').write_text(json.dumps(notebook,ensure_ascii=False,indent=1),encoding='utf-8')
print('Notebook autonome généré, sorties vides.')
