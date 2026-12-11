import io

import pytest
from pypdf import PdfReader

from app.letters import letter_pdf
from app.pipeline import analyze,load_example


@pytest.mark.parametrize('identifier,subject,body',[
    ('CLM-SYN-001','Prise en charge de votre sinistre','1 550,00 EUR'),
    ('CLM-SYN-002','Poursuite de l’instruction de votre dossier','Votre dossier est en cours'),
    ('CLM-SYN-003','Examen complémentaire de votre dossier','Elle ne préjuge pas'),
    ('CLM-SYN-004','Examen des garanties et non-prise en charge','panne mécanique sans collision assurée'),
])
def test_business_correspondence_preserves_routing_and_is_neutral(identifier,subject,body):
    result=analyze(*load_example(identifier),mode='local')
    pdf=letter_pdf(result)
    reader=PdfReader(io.BytesIO(pdf))
    text=' '.join(' '.join(page.extract_text() for page in reader.pages).split())
    assert len(reader.pages)==1
    assert subject in text and body in text
    assert 'Madame, Monsieur' in text and 'salutations distinguées' in text
    assert 'Projet de courrier' in text
    assert 'Environnement de démonstration' in text
    assert all(clause in text for clause in result['decision']['clauses'])
    assert 'DONNÉES FICTIVES' not in text and 'YOLO' not in text and 'Gemini' not in text
    if identifier=='CLM-SYN-003':assert 'fraude' not in text.casefold()
