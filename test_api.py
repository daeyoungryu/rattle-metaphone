"""Differential tests and repeatable end-to-end timings."""
import rattle_metaphone as api
import random, string
from itertools import groupby
SIZES=(16,4000)
A=string.ascii_lowercase
def inputs(n):
    r=random.Random(208)
    return ([''.join(r.choices(A,k=10)) for _ in range(n)],)
native=api.encode_many
import metaphone.metaphone as mp
from types import FunctionType
def reference(xs):return [mp.doublemetaphone(s) for s in xs]
class ASCII:
    start_index=2
    def __init__(self,s):
        self.upper=s.upper()
        self.buffer='--'+self.upper+'------'
        self.end_index=1+len(s)
        self.is_slavo_germanic='W' in self.upper or 'K' in self.upper or 'CZ' in self.upper
    def get_letters(self,start=0,end=None):return self.upper[start:end or start+1]

parse=FunctionType(mp.DoubleMetaphone.parse.__code__,dict(mp.DoubleMetaphone.parse.__globals__,Word=ASCII))
def specialized(xs):return [parse(mp.DoubleMetaphone(),s) for s in xs]

def checks():
    r=random.Random(11429)
    xs=list(A)+[x+y for x in A for y in A]+[x+y+z for x in A for y in A for z in A]
    xs.extend(['h'*128, 'x'*128, 'knight', 'smith','schmidt','sugar','caesar','danger','bacher','school','thomas','chore','shea','joel','rupert','robert','wright','archer','jose','eaux','eau','xavier','match','through','sight','ghost','cough','ciao','gloria','manager','knee','siren','pizza','cia','cx','cxh','alex','scholar','porter'])
    xs.extend(''.join(r.choices(A,k=r.randrange(1,65))) for _ in range(3000))
    for batch in ([], ['a'], tuple(xs[:50]), xs):
        truth=reference(batch)
        assert specialized(batch)==truth
        if 'peer' in globals():assert peer(batch)==truth
        got=native(batch)
        if got!=truth:
            raise AssertionError([(x,a,b) for x,a,b in zip(batch,truth,got) if a!=b][:10])
    for bad in ('x', [None],[''],['A'],['a b'],['a\nb'],['a0'],['é'],['x'*129],['a']*100001):
        try:native(bad)
        except (TypeError,ValueError):continue
        raise AssertionError('invalid input accepted')


import hashlib
import json
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns


def rust_runner(directory):
    src = Path(__file__).with_name('main.rt').read_text()
    rs = Path(directory) / 'main.rs'
    exe = Path(directory) / 'worker'
    rs.write_text('\n'.join(line for line in src.splitlines()
                            if not re.match(r'\s*(#!\[dialect\(|#\[total\]|ensures \{)', line)) + '\n')
    subprocess.run(['rustc', '--edition=2021', '-C', 'opt-level=3',
                    '-C', 'target-feature=+avx2', str(rs), '-o', str(exe)], check=True)

    def invoke(payload):
        run = subprocess.run([str(exe)], input=payload, capture_output=True, timeout=60)
        if run.returncode == 2:
            raise ValueError('Invalid request')
        run.check_returncode()
        return run.stdout
    return invoke


def exercise(timed):
    if not __debug__:
        raise RuntimeError('Run without -O to keep assertions enabled')
    normal = api._execute
    report = {'python': platform.python_version(), 'platform': platform.system(),
              'machine': platform.machine(), 'rustc': subprocess.check_output(
                  ['rustc', '--version'], text=True).strip(), 'cases': []}
    with tempfile.TemporaryDirectory() as tmp:
        rust = rust_runner(tmp)
        try:
            for engine in (rust, normal):
                api._execute = engine
                checks()
                for b in (b'', b'\xff', b'\xff'*13):
                    try:
                        engine(b)
                    except ValueError:
                        continue
                    raise AssertionError('corrupt request accepted')
            for n in SIZES:
                data = inputs(n)
                want = reference(*data)
                calls = {'upstream': reference, 'python': specialized,
                         'rust': native, 'rattle': native}

                def run(key):
                    api._execute = rust if key == 'rust' else normal
                    fn = calls[key]
                    start = perf_counter_ns()
                    got = fn(*data)
                    elapsed = perf_counter_ns() - start
                    assert got == want, (n, key)
                    return elapsed

                for key in calls:
                    run(key)
                if not timed:
                    continue
                samples = {k: [] for k in calls}
                # Two rounds, two independent four-sample blocks per round.
                sequences = ('0132', '1203', '2310', '3021')
                for order in (sequences, sequences[::-1], sequences[::-1], sequences):
                    for sequence in order:
                        for i in sequence:
                            key = tuple(calls)[int(i)]
                            samples[key].append(run(key))
                med = {k: round(median(s)/1e6, 4) for k, s in samples.items()}
                baseline, worker = [], []
                for block in range(0, 16, 4):
                    t = {k: median(v[block:block+4]) for k, v in samples.items()}
                    baseline.append(min(t['python'], t['upstream']))
                    worker.append(t['rattle'])
                ratio = min(x/y for x, y in zip(baseline, worker))
                saved = min(x-y for x, y in zip(baseline, worker))
                report['cases'].append({
                    'size': n, 'ns': samples, 'medians_ms': med,
                    'output_sha256': hashlib.sha256(repr(want).encode()).hexdigest(),
                    'block_min_ratio': ratio, 'block_min_saved_ms': saved/1e6,
                    'pass': ratio >= 2 and saved >= 10_000_000})
        finally:
            api._execute = normal
    if timed:
        print(json.dumps(report))
    else:
        print('Both workers matched the reference and passed the edge cases.')


if __name__ == '__main__':
    exercise('--bench' in sys.argv)
