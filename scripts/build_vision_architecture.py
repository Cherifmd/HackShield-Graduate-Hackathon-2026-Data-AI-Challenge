"""Reproduce the team's supplied vision diagram as a code-native SVG and PNG.

This is a faithful transcription of the diagram shared in the conversation,
not the original attached raster. No application behavior is changed.
"""
from pathlib import Path
from xml.sax.saxutils import escape
import math

from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/assets'
OUT.mkdir(exist_ok=True)
WIDTH,HEIGHT=948,1556
BACKGROUND='#000000'; FILL='#062a49'; BORDER='#234451'; TEXT='#9bcbf8'; ARROW='#aaaaaa'
image=Image.new('RGB',(WIDTH,HEIGHT),BACKGROUND)
draw=ImageDraw.Draw(image)
font_candidates=[Path('C:/Windows/Fonts/arialbd.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')]
font_path=next((p for p in font_candidates if p.is_file()),None)
font=ImageFont.truetype(str(font_path),28) if font_path else ImageFont.load_default(size=28)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
     '<title>Architecture de l’analyse visuelle — CELLUNOVA</title>',
     '<desc>Retranscription vectorielle du schéma fourni par CHERIF MADANI : contrôle qualité, YOLO et Gemini, observations distinctes, EvidenceStore, cohérence et décision ou revue humaine.</desc>',
     f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{BACKGROUND}"/>']


def line(points):
    draw.line(points,fill=ARROW,width=2,joint='curve')
    svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in points)+f'" fill="none" stroke="{ARROW}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    x,y=points[-1];px,py=points[-2];angle=math.atan2(y-py,x-px)
    head=[(x-10*math.cos(angle-.7),y-10*math.sin(angle-.7)),(x,y),(x-10*math.cos(angle+.7),y-10*math.sin(angle+.7))]
    draw.line(head,fill=ARROW,width=2)
    svg.append('<polyline points="'+' '.join(f'{a:.2f},{b:.2f}' for a,b in head)+f'" fill="none" stroke="{ARROW}" stroke-width="2"/>')


def box(x,y,w,h,label):
    assert draw.textlength(label,font=font)<=w-24,label
    draw.rounded_rectangle((x,y,x+w,y+h),radius=32,fill=FILL,outline=BORDER,width=2)
    draw.text((x+w/2,y+h/2),label,fill=TEXT,font=font,anchor='mm')
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="32" fill="{FILL}" stroke="{BORDER}" stroke-width="2"/>')
    svg.append(f'<text x="{x+w/2}" y="{y+h/2}" text-anchor="middle" dominant-baseline="central" font-family="Arial,DejaVu Sans,sans-serif" font-size="28" font-weight="bold" fill="{TEXT}">{escape(label)}</text>')


for points in [[(300,136),(300,200)],[(242,336),(242,400)],
               [(358,336),(358,360),(374,376),(728,376),(744,392),(744,404)],
               [(242,536),(242,600)],[(744,536),(744,600)],
               [(242,736),(242,800)],[(744,736),(744,760),(728,776),(416,776),(400,792),(400,804)],
               [(322,936),(322,1000)],[(322,1136),(322,1200)],[(322,1336),(322,1400)]]:
    line(points)
for args in [(112,16,375,120,'Photo du véhicule'),(125,216,350,120,'Contrôle qualité'),
             (49,416,385,120,'YOLO personnalisé'),(584,416,320,120,'Gemini Vision'),
             (16,616,451,120,'Détection et localisation'),(548,616,392,120,'Description visuelle'),
             (82,816,480,120,'Comparaison des résultats'),(160,1016,324,120,'EvidenceStore'),
             (104,1216,436,120,'Auditeur de cohérence'),(76,1416,491,120,'Décision ou revue humaine')]:
    box(*args)
svg.append('</svg>')
(OUT/'architecture-vision.svg').write_text('\n'.join(svg),encoding='utf-8')
image.save(OUT/'architecture-vision.png',optimize=True)
print('Vision diagram transcribed to docs/assets/architecture-vision.svg and .png')
