"""Small rule-based emotion hints; never changes the actual answer text."""
import re

def classify(text: str) -> str:
    t=(text or '').lower()
    if re.search(r'\b(maaf|berduka|kehilangan|bahaya|serius|khawatir)\b',t): return 'calm'
    if re.search(r'\b(haha|wkwk|lucu|hehe)\b',t): return 'happy'
    if re.search(r'\b(hebat|berhasil|selamat|keren|mantap)\b',t): return 'excited'
    return 'neutral'
