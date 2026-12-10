import io
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

from .arbiter import validate_citations


def letter_pdf(result):
    decision=result['decision']
    validate_citations(decision,result['snapshot'])
    route=decision['route']
    if route not in ('automatic','human_review','fraud_review'):
        raise ValueError('invalid_input: route')
    env=Environment(loader=FileSystemLoader(Path(__file__).parent/'templates'),undefined=StrictUndefined,autoescape=False)
    amount=Decimal(str(decision['eligible_amount_eur'])).quantize(Decimal('.01')) if decision['eligible_amount_eur'] is not None else None
    text=env.get_template(route+'.txt.j2').render(decision=decision,amount=amount)
    if amount is not None and f'{amount} EUR' not in text:
        raise ValueError('citation_invalid: montant de lettre altéré')
    buf=io.BytesIO()
    doc=SimpleDocTemplate(buf)
    styles=getSampleStyleSheet()
    story=[]
    for line in text.splitlines():
        story.extend([Paragraph(escape(line),styles['BodyText']),Spacer(1,10)])
    doc.build(story)
    return buf.getvalue()
