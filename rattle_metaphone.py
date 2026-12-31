"""Batch Double Metaphone key pairs for lowercase ASCII words."""
import subprocess
from pathlib import Path


def _execute(payload):
    binary = Path(__file__).with_name('_rattle_metaphone_data') / 'worker'
    if not binary.is_file():
        raise RuntimeError('Build and install the package before using the worker')
    reply = subprocess.run([str(binary)], input=payload, capture_output=True, timeout=60)
    if reply.returncode == 2:
        raise ValueError('Input violates the worker contract')
    if reply.returncode:
        raise RuntimeError(f'Worker failed with exit status {reply.returncode}')
    return reply.stdout

def encode_many(words):
    """Encode a list or tuple of nonempty lowercase ASCII words in input order."""
    if type(words) not in (tuple, list):
        raise TypeError("Expected a list or tuple")
    if not words:
        return []
    if len(words)>100000 or any(type(w) is not str or not 1<=len(w)<=128 or not w.isascii() or not w.isalpha() or not w.islower() for w in words):
        raise ValueError("Expected at most 100000 lowercase ASCII words of 1 to 128 letters")
    data='\n'.join(words).encode('ascii')
    if len(data)>8000000:
        raise ValueError("Batch exceeds 8 MB")
    result=_execute(data).decode("ascii").split('\n')
    if len(result)!=len(words)+1 or result.pop()!='':
        raise RuntimeError("Corrupt response")
    return [tuple(pair.split('\t')) for pair in result]
