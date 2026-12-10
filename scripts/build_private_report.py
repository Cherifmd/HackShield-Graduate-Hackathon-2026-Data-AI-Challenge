"""Add a private team cover to the public report, never to the public Git branch."""
import io
import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

from pypdf import PdfReader, PdfWriter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'results/private'
source=folder/'team.json'
if not source.is_file():
    raise SystemExit('Compléter results/private/team.json depuis docs/team-template.json ; ne pas publier ce fichier.')
team=json.loads(source.read_text(encoding='utf-8-sig'))
if team.get('squad')!='CELLUNOVA' or not team.get('private_delivery_channel') or not team.get('members'):
    raise SystemExit('Squad, canal privé et membres requis ; aucun PDF nominatif généré.')
if any(not m.get('name','').strip() or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',m.get('email','')) for m in team['members']):
    raise SystemExit('Coordonnées incomplètes ; aucune donnée affichée.')
styles=getSampleStyleSheet();buffer=io.BytesIO()
story=[Paragraph('VeriClaim / CELLUNOVA',styles['Title']),Spacer(1,25),Paragraph('Version organisateurs — coordonnées privées',styles['Heading2'])]
for member in team['members']:
    story.append(Paragraph(escape(member['name'])+' — '+escape(member['email']),styles['BodyText']))
    story.append(Spacer(1,12))
story.append(Spacer(1,20));story.append(Paragraph('Canal privé retenu : '+escape(team['private_delivery_channel']),styles['BodyText']))
SimpleDocTemplate(buffer).build(story)
writer=PdfWriter()
for document in [PdfReader(buffer),PdfReader(ROOT/'docs/VeriClaim_CELLUNOVA_rapport_public.pdf')]:
    for page in document.pages:writer.add_page(page)
destination=folder/'VeriClaim_CELLUNOVA_rapport_organisateurs.pdf'
with destination.open('wb') as output:writer.write(output)
print('Rapport organisateurs généré dans results/private/ ; aucun envoi effectué.')
