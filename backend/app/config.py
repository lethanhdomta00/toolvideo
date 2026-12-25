import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / os.getenv('STUDIO_DATA', 'data')
ASSETS = DATA / 'assets'
RAW = DATA / 'outputs/raw'
FRAMES = DATA / 'outputs/frames'
FINAL = DATA / 'outputs/final'
PROFILES = DATA / 'profiles'
WORKERS = max(1, min(2, int(os.getenv('MUSE_WORKERS', '2'))))
COOLDOWN = max(1, int(os.getenv('MUSE_COOLDOWN', '15')))
SIZES = {'16:9': '1280:720', '9:16': '720:1280', '1:1': '720:720'}
