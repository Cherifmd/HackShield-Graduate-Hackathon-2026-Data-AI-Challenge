"""VIA -> YOLO with explicit class/group manifests and split leakage rejection."""
import argparse
import hashlib
import json
import math
import random
import shutil
from pathlib import Path

from PIL import Image


def box(shape, width, height):
    name = shape.get('name')
    if name in ('polygon', 'polyline'):
        xs, ys = shape['all_points_x'], shape['all_points_y']
        if len(xs) != len(ys) or len(xs) < 3:
            raise ValueError('Invalid polygon')
        x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
    elif name == 'rect':
        x1, y1 = shape['x'], shape['y']
        x2, y2 = x1 + shape['width'], y1 + shape['height']
    elif name in ('circle', 'ellipse'):
        rx = shape.get('rx', shape.get('r'))
        ry = shape.get('ry', shape.get('r'))
        if rx is None or ry is None:
            raise ValueError('Missing radii')
        x1, x2 = shape['cx'] - rx, shape['cx'] + rx
        y1, y2 = shape['cy'] - ry, shape['cy'] + ry
    else:
        raise ValueError(f'Unsupported VIA shape: {name}')
    if not all(math.isfinite(float(v)) for v in (x1, x2, y1, y2)):
        raise ValueError('Non finite coordinates')
    if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
        raise ValueError('Coordinates outside image or empty box')
    return ((x1+x2)/2/width, (y1+y2)/2/height, (x2-x1)/width, (y2-y1)/height)


def records(path):
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    raw = raw.get('_via_img_metadata', raw)
    return list(raw.values()) if isinstance(raw, dict) else raw


def convert(images, annotations, output, classes, groups, class_key='damage', seed=42):
    """annotations maps official train/val[/test] names to VIA files.

    groups maps every relative image path to a verified vehicle/duplicate group.
    An absent test is reserved by group from train before any tuning.
    """
    images, output = Path(images).resolve(), Path(output).resolve()
    rows, group_owner, digest_owner, pixel_owner = [], {}, {}, {}
    if len(classes) != len(set(classes)) or not classes:
        raise ValueError('Classes must be unique and non empty')
    for split, file in annotations.items():
        if split not in ('train','val','test'):
            raise ValueError('Unknown split')
        for record in records(file):
            name = record['filename']
            source = (images / name).resolve()
            if not source.is_relative_to(images) or not source.is_file():
                raise ValueError(f'Missing or unsafe image: {name}')
            group = groups.get(name)
            if not group:
                raise ValueError(f'Verified vehicle/duplicate group required: {name}')
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            with Image.open(source) as image:
                image.load()
                width, height = image.size
                pixel_digest = hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()
            for mapping, key in ((group_owner,group),(digest_owner,digest),(pixel_owner,pixel_digest)):
                if key in mapping and mapping[key] != split:
                    raise ValueError(f'Cross split leakage: {name}')
                mapping[key] = split
            regions = record.get('regions', [])
            if isinstance(regions, dict):
                regions = list(regions.values())
            labels = []
            for region in regions:
                label = region['region_attributes'].get(class_key)
                if isinstance(label, dict):
                    selected = [k for k,v in label.items() if v]
                    if len(selected) != 1:
                        raise ValueError('Ambiguous class')
                    label = selected[0]
                if label not in classes:
                    raise ValueError(f'Unknown class {label!r}; inspect actual annotations')
                coords = box(region['shape_attributes'],width,height)
                labels.append(str(classes.index(label))+' '+' '.join(f'{v:.8f}' for v in coords))
            rows.append(dict(source=source,name=name,split=split,group=group,digest=digest,pixels=pixel_digest,labels=labels))
    if 'test' not in annotations:
        # Merge verified groups connected by exact decoded duplicates before reserving test.
        train_groups = sorted({r['group'] for r in rows if r['split']=='train'})
        random.Random(seed).shuffle(train_groups)
        if len(train_groups) < 3:
            raise ValueError('At least three independent train groups required to reserve test')
        reserved = set(train_groups[:max(1, round(len(train_groups)*.15))])
        reserved_pixels = {r['pixels'] for r in rows if r['group'] in reserved}
        while True:
            expanded = reserved | {r['group'] for r in rows if r['pixels'] in reserved_pixels}
            if expanded == reserved:
                break
            reserved = expanded
            reserved_pixels |= {r['pixels'] for r in rows if r['group'] in reserved}
        for row in rows:
            if row['group'] in reserved:
                row['split'] = 'test'
    if any(not any(r['split']==s for r in rows) for s in ('train','val','test')):
        raise ValueError('Empty partition')
    if output.exists() and any(output.iterdir()):
        raise ValueError('Output must be empty to prevent stale split leakage')
    manifest = []
    seen = set()
    for row in rows:
        if row['digest'] in seen:
            continue
        seen.add(row['digest'])
        split = row['split']
        stem = row['digest'][:24]
        dest = output/'images'/split/(stem+row['source'].suffix.lower())
        labels = output/'labels'/split/(stem+'.txt')
        dest.parent.mkdir(parents=True,exist_ok=True)
        labels.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(row['source'],dest)
        labels.write_text('\n'.join(row['labels'])+'\n',encoding='utf-8')
        manifest.append({k:v for k,v in row.items() if k not in ('source','labels')} | {'target':str(dest.relative_to(output))})
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    config = {'path':str(output),'train':'images/train','val':'images/val','test':'images/test','names':dict(enumerate(classes))}
    # JSON is a YAML subset accepted by Ultralytics.
    (output/'data.yaml').write_text(json.dumps(config,indent=2),encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('config', type=Path)
    cfg = json.loads(parser.parse_args().config.read_text())
    print(json.dumps(convert(**cfg),indent=2))
