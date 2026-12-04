"""地名の日本語表記。data/kana.txt（原綴り|カナ）を引く。綴りは正規化して比べる"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gaz import key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = {}
for line in open(ROOT + '/data/kana.txt', encoding='utf-8') if os.path.exists(ROOT + '/data/kana.txt') else []:
    if line.strip() and not line.startswith('#') and '|' in line:
        a, b = line.rstrip('\n').split('|')[:2]
        K[key(a)] = b


def ja_place(n):
    return K.get(key(n))
