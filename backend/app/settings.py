import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / '.env', override=False)
RULES = json.loads((ROOT/'config/HACKATHON_AXA.json').read_text())
if os.getenv('APP_PROFILE','HACKATHON_AXA') != 'HACKATHON_AXA':
    raise RuntimeError('Only HACKATHON_AXA is supported')
MODE = os.getenv('APP_MODE','local')
if MODE not in ('local','hybrid'):
    raise RuntimeError('Invalid APP_MODE')
DATA = ROOT/'data'
STORAGE = Path(os.getenv('STORAGE_PATH',str(ROOT/'.runtime')))
