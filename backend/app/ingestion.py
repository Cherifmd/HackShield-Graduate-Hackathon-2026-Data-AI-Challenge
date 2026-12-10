"""Bounded format validation before any parser/provider sees a document."""
import hashlib
import io
import re
from pathlib import Path

from defusedxml import ElementTree as ET
from PIL import Image
from pypdf import PdfReader

from .settings import RULES


class InputError(ValueError):
    pass


def resolve_allowed(base: Path, reference: str, allowed: Path) -> Path:
    if not reference or '\x00' in reference or '://' in reference:
        raise InputError('invalid_input: chemin interdit')
    candidate = (base/reference).resolve()
    if not candidate.is_relative_to(allowed.resolve()) or not candidate.is_file():
        raise InputError('invalid_input: pièce absente ou chemin interdit')
    return candidate


SVG_TAGS = {'svg','g','rect','path','circle','ellipse','polygon','polyline','line','text','tspan','title','desc','defs','clipPath','linearGradient','radialGradient','stop'}


def sanitize_svg(raw: bytes) -> bytes:
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper() or b'<?xml-stylesheet' in raw.lower():
        raise InputError('invalid_input: SVG externe interdit')
    root = ET.fromstring(raw)
    if root.tag.split('}')[-1] != 'svg':
        raise InputError('invalid_input: signature SVG')
    for node in root.iter():
        if node.tag.split('}')[-1] not in SVG_TAGS:
            raise InputError('invalid_input: élément SVG interdit')
        for key,value in node.attrib.items():
            local = key.split('}')[-1].lower()
            if local.startswith('on') or local in ('href','src','style') or 'url(' in value.lower() or '://' in value.lower():
                raise InputError('invalid_input: ressource SVG externe interdite')
    # Remove all text that could leak an answer, including visible labels.
    for parent in root.iter():
        for child in list(parent):
            if child.tag.split('}')[-1] in ('title','desc','text','tspan'):
                parent.remove(child)
        parent.attrib.pop('aria-labelledby',None)
    import xml.etree.ElementTree as StdET
    return StdET.tostring(root)


def inspect_file(path: Path) -> dict:
    if path.stat().st_size>RULES['max_file_bytes']:
        raise InputError('invalid_input: pièce trop volumineuse')
    raw = path.read_bytes()
    ext = path.suffix.lower()
    result = {'sha256':hashlib.sha256(raw).hexdigest(),'size':len(raw),'original_format':ext.lstrip('.')}
    if ext == '.txt':
        text = raw.decode('utf-8-sig')
        if '\x00' in text:
            raise InputError('invalid_input: texte binaire')
        result.update(category='document',text=text)
    elif ext == '.pdf':
        if not raw.startswith(b'%PDF-'):
            raise InputError('invalid_input: signature PDF')
        reader = PdfReader(io.BytesIO(raw),strict=True)
        if reader.is_encrypted or len(reader.pages)>RULES['max_pdf_pages']:
            raise InputError('invalid_input: PDF chiffré ou trop long')
        pages = [p.extract_text() or '' for p in reader.pages]
        if sum(len(p) for p in pages)>200000:
            raise InputError('invalid_input: texte PDF trop long')
        result.update(category='document',text='\n'.join(pages),pages=pages)
    elif ext == '.svg':
        clean = sanitize_svg(raw)
        root = ET.fromstring(clean)
        dims=[]
        for key in ('width','height'):
            match=re.fullmatch(r'(\d+(?:\.\d+)?)(?:px)?',root.get(key,''))
            if not match:
                raise InputError('invalid_input: dimensions SVG explicites requises')
            dims.append(float(match[1]))
        if min(dims)<16 or dims[0]*dims[1]>RULES['max_image_pixels']:
            raise InputError('invalid_input: dimensions SVG')
        result.update(category='vehicle_image',sanitized_svg=clean,width=dims[0],height=dims[1])
    elif ext in ('.png','.jpg','.jpeg'):
        expected='PNG' if ext=='.png' else 'JPEG'
        with Image.open(io.BytesIO(raw)) as im:
            if im.format != expected:
                raise InputError('invalid_input: signature image incompatible')
            if min(im.size)<16 or im.width*im.height>RULES['max_image_pixels']:
                raise InputError('invalid_input: dimensions image')
            result.update(category='unclassified_image',width=im.width,height=im.height)
            im.verify()
    elif ext in ('.wav','.mp3','.m4a'):
        valid=(ext=='.wav' and raw[:4]==b'RIFF' and raw[8:12]==b'WAVE') or (ext=='.mp3' and (raw[:3]==b'ID3' or raw[:2] in (b'\xff\xfb',b'\xff\xf3',b'\xff\xf2'))) or (ext=='.m4a' and raw[4:8]==b'ftyp')
        if not valid:
            raise InputError('invalid_input: signature audio')
        result.update(category='audio')
    else:
        raise InputError('invalid_input: format non supporté')
    return result
