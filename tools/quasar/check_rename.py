"""Undoes the renaming in memory and compares every file with the commit before it: check_rename.py BEFORE AFTER

BEFORE is a Strata commit, AFTER the same version renamed.  Only links to the repository may differ; anything else is damage done by the script."""
import subprocess, sys, re, difflib
old, new = sys.argv[1], sys.argv[2]
git = lambda *a: subprocess.run(['git', *a], capture_output=True, check=True).stdout
back = lambda b: re.sub(rb'quasar', lambda m: b'strata', b).replace(b'Quasar', b'Strata').replace(b'QUASAR', b'STRATA')
tree = lambda c: {p.decode(): (m.split()[2]) for m, p in (l.split(b'\t', 1) for l in git('ls-tree', '-r', '-z', c).split(b'\0') if l)}
a, b = tree(old), tree(new); name = lambda p: p.replace('quasar', 'strata').replace('Quasar', 'Strata').replace('QUASAR', 'STRATA')
bn = {}
for p in b: bn.setdefault(name(p), p)
pairs = [(p, bn[name(p)]) for p in a if name(p) in bn and a[p] != b[bn[name(p)]]]
print(len(a), 'files before,', len(b), 'after,', len(pairs), 'changed; missing after:', [p for p in a if name(p) not in bn][:8])
proc = subprocess.Popen(['git', 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
def blob(h):
    proc.stdin.write(h + b'\n'); proc.stdin.flush(); n = int(proc.stdout.readline().split()[2]); d = proc.stdout.read(n); proc.stdout.read(1); return d
bad = 0
for p, q in pairs:
    x, y = back(blob(a[p])), back(blob(b[q]))
    if x == y: continue
    bad += 1; xs, ys = x.split(b'\n'), y.split(b'\n')
    if len(xs) == len(ys): d = [(i + 1, u, v) for i, (u, v) in enumerate(zip(xs, ys)) if u != v]
    else: d = [(0, b'%d lines' % len(xs), b'%d lines' % len(ys))]
    print(f'{q}: {len(d)} lines; {d[0][0]}: {d[0][1][:110]!r} -> {d[0][2][:110]!r}')
print('files with other differences:', bad)
