import ast
import json
from pathlib import Path


def test_notebook_syntax_and_no_outputs():
    root=Path(__file__).resolve().parents[2]
    notebook=json.loads((root/'ml/train_yolo.ipynb').read_text(encoding='utf-8'))
    assert notebook['nbformat']==4
    for cell in notebook['cells']:
        if cell['cell_type']=='code':
            assert cell['outputs']==[]
            source=''.join(line for line in cell['source'] if not line.lstrip().startswith('%'))
            ast.parse(source)
    assert 'GEMINI_API_KEY=' not in json.dumps(notebook)
