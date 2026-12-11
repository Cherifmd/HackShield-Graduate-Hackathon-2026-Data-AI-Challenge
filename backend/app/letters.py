import io
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .arbiter import validate_citations


def euro_text(amount):
    return f'{amount:,.2f}'.replace(',',' ').replace('.',',')


def letter_pdf(result,approval=None):
    decision=result['decision']
    validate_citations(decision,result['snapshot'])
    route=decision['route']
    if route not in ('automatic','human_review','fraud_review'):
        raise ValueError('invalid_input: route')
    if approval and (approval['run_id']!=result['run_id'] or approval['decision']!=decision):
        raise ValueError('citation_invalid: approbation différente de la décision')
    approved=approval is not None
    amount=Decimal(str(decision['eligible_amount_eur'])).quantize(Decimal('.01')) if decision['eligible_amount_eur'] is not None else None
    formatted=euro_text(amount) if amount is not None else None
    env=Environment(loader=FileSystemLoader(Path(__file__).parent/'templates'),undefined=StrictUndefined,autoescape=False,trim_blocks=True,lstrip_blocks=True)
    text=env.get_template(route+'.txt.j2').render(decision=decision,amount=formatted,approved=approved)
    if amount is not None and f'{formatted} EUR' not in text:
        raise ValueError('citation_invalid: montant de lettre altéré')
    if route=='automatic':
        subject='Prise en charge de votre sinistre' if decision['decision']=='covered' else 'Examen des garanties et non-prise en charge'
    elif route=='human_review':subject='Poursuite de l’instruction de votre dossier'
    else:subject='Examen complémentaire de votre dossier'
    evidences=result['snapshot']['evidences']
    policy=next((e['attributes'] for e in evidences if e['attributes'].get('kind')=='policy'),{})
    declaration=next((e['attributes'] for e in evidences if e['attributes'].get('kind')=='declaration'),{})
    issued=approval['approved_at'] if approved else result.get('analyzed_at',datetime.now(timezone.utc).isoformat())
    issued_date=datetime.fromisoformat(issued).strftime('%d/%m/%Y')
    incident=declaration.get('incident_date')
    incident_date=datetime.fromisoformat(incident).strftime('%d/%m/%Y') if incident else 'À préciser'
    teal=colors.HexColor('#17665c');ink=colors.HexColor('#233c3c');muted=colors.HexColor('#71817c')
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle('LetterBrand',fontName='Helvetica-Bold',fontSize=23,leading=28,textColor=teal))
    styles.add(ParagraphStyle('LetterMeta',fontName='Helvetica',fontSize=9,leading=14,textColor=muted))
    styles.add(ParagraphStyle('LetterStatus',parent=styles['LetterMeta'],alignment=TA_RIGHT))
    styles.add(ParagraphStyle('LetterSubject',fontName='Helvetica-Bold',fontSize=12,leading=18,textColor=ink))
    styles.add(ParagraphStyle('LetterBody',fontName='Helvetica',fontSize=10.5,leading=16,textColor=ink))
    styles.add(ParagraphStyle('LetterAmount',parent=styles['LetterBody'],fontName='Helvetica-Bold',fontSize=12,textColor=teal))
    para=lambda value,style='LetterBody':Paragraph(escape(str(value)).replace('\n','<br/>'),styles[style])
    buf=io.BytesIO()
    document=SimpleDocTemplate(buf,pagesize=A4,leftMargin=24*mm,rightMargin=24*mm,topMargin=20*mm,bottomMargin=24*mm,title=subject+' — '+decision['claim_id'],author='VeriClaim · Gestion des sinistres',subject='Références documentaires : '+', '.join(decision['citations']))
    width=A4[0]-48*mm
    status='Décision validée' if approved else 'Projet de courrier · À valider'
    header=Table([[para('VeriClaim','LetterBrand'),para(status,'LetterStatus')],[para('Gestion des sinistres automobiles','LetterMeta'),para(issued_date,'LetterStatus')]],colWidths=[width*.58,width*.42])
    header.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),0)]))
    story=[header,Spacer(1,7*mm),HRFlowable(width='100%',thickness=.7,color=teal),Spacer(1,6*mm)]
    for label,value in [('Référence du dossier',decision['claim_id']),('Contrat',policy.get('policy_id') or 'À préciser'),('Date du sinistre',incident_date)]:
        story.append(para(label+' : '+str(value),'LetterMeta'))
    story.extend([Spacer(1,5*mm),para('Objet : '+subject,'LetterSubject'),Spacer(1,6*mm)])
    for block in text.split('\n\n'):
        if block.strip():story.extend([para(block.strip(),'LetterAmount' if block.strip().startswith('Montant ') else 'LetterBody'),Spacer(1,3*mm)])
    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor('#dfe4df'));canvas.line(24*mm,21*mm,A4[0]-24*mm,21*mm)
        canvas.setFillColor(muted);canvas.setFont('Helvetica',7)
        revision=approval['revision'] if approved else result.get('revision',1)
        reference='Validation : '+approval['review_id'] if approved else 'Projet en attente de validation'
        canvas.drawString(24*mm,16*mm,f'Révision {revision} · {reference}')
        canvas.drawString(24*mm,12*mm,'Environnement de démonstration · Document sans valeur contractuelle')
        canvas.drawRightString(A4[0]-24*mm,12*mm,f'{doc.page}')
    document.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()
