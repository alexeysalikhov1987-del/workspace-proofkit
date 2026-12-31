"""Private per-project Graphify index. Run only from a selected code root."""
from pathlib import Path
import fcntl, hashlib, json, os, re, shutil, stat, subprocess, sys
from importlib.metadata import version
if len(sys.argv) != 2 or not sys.argv[1].strip() or len(sys.argv[1]) > 160:
    sys.exit('wpk-graph "symbol or module" | --refresh | --status')
term = sys.argv[1].strip().casefold()
root = Path.cwd()
home = Path.home()
blocked = [home, Path('/workspace'), Path('/workspaces'), Path('/projects'), Path('/tmp'), Path('/mnt/data')]
if root in blocked or root in home.parents or len(root.parts) < 3 or (Path(__file__).resolve().parent in (root, *root.parents)):
    sys.exit('Select a single code project.')
if version('graphifyy') != '0.9.133':
    sys.exit('Check Graphify version and ignore API before reuse.')
base = home / '.cache/workspace-proofkit/graph'
work = base / hashlib.sha256(os.fsencode(root)).hexdigest()
if work.resolve() != work or root == base or base in root.parents or (root in work.parents):
    sys.exit('Unsafe cache path.')
work.mkdir(parents=True, exist_ok=True, mode=0o700)
os.chdir(work)
lock = open('lock', 'a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
os.environ['HOME'] = str(work)
from graphify.detect import _is_ignored, _parse_gitignore_line, CODE_EXTENSIONS
out = work / 'graphify-out'
graph = out / 'graph.json'
stamp = work / 'checked.json'
stage = work / 'src'
skip = set('node_modules vendor venv env virtualenv build dist target out coverage bin obj deps packages-cache tmp temp cache caches backups backup logs __pycache__ graphify-out bower_components deriveddata pods site-packages'.split())
sensitive = re.compile('passw(?:or)?d|passwd|secret|token|creds?|credential|cookie|api[-_.]?key|private[-_.]?key|keychain|session[-_.]?key|(?:^|[-_.])(auth|login|oauth|key|keys|cert|config|settings|env|backup|bak|tmp|temp|cache|min|bundle|generated)(?:[-_.]|$)', re.I)
secret = re.compile(b'-----BEGIN [^-\\r\\n]*PRIVATE KEY|(?:password|passwd|pwd|token|api[_-]?key|access[_-]?key|client[_-]?secret|secret|cookie|authorization|auth)\\b[\\x22\\x27\\s]*[:=]\\s*[^\\s]|bearer\\s+\\S+|(?:gh[pousr]_|github_pat_|sk-|AKIA|AIza|xox[baprs]-)[\\w-]{10,}|://[^/\\s]+:[^/\\s]+@', re.I)
allowed = CODE_EXTENSIONS - set('.json .yaml .yml .tfvars .hcl .sln .slnx .csproj .vbproj .fsproj .xaml .razor .cshtml .trigger'.split())

def read(p):
    with open(p, 'rb', opener=lambda name, flags: os.open(name, flags | os.O_NOFOLLOW | os.O_NONBLOCK)) as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError('Non-regular input')
        return f.read()

def files(d, groups=([], [])):
    rules = []
    for group, name in zip(groups, ('.gitignore', '.graphifyignore')):
        p = d / name
        if p.is_symlink():
            raise ValueError('Unsafe ignore file')
        lines = read(p).decode().splitlines() if p.is_file() else []
        rules.append(group + [(d, s) for raw in lines if (s := _parse_gitignore_line(raw))])
    for p in d.iterdir():
        n = p.name.casefold()
        if n.startswith('.') or n in skip or sensitive.search(n) or p.is_symlink() or p.is_mount() or any((ord(c) < 32 for c in n)):
            continue
        if any((_is_ignored(p, root, r) for r in rules)):
            continue
        if p.is_dir():
            if not (p / '.git').exists() and (not (p / '.proofkit-v1').exists()):
                yield from files(p, rules)
        elif p.suffix.lower() in allowed and p.is_file():
            s = p.stat()
            if s.st_nlink == 1 and s.st_size <= 2000000:
                yield (str(p.relative_to(root)), [s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns])

def safe(rel):
    p = root / rel
    if p.resolve() != p:
        raise ValueError('Source path changed')
    data = read(p)
    if b'\x00' in data or secret.search(data):
        return None
    try:
        data.decode('utf8')
    except UnicodeError:
        return None
    return data
state = json.loads(stamp.read_text()) if stamp.exists() else {}
old = state.get('files', {})
if stage.exists():
    shutil.rmtree(stage)
current = dict(files(root))
fingerprint = hashlib.sha256(json.dumps(current, sort_keys=True).encode()).hexdigest()
if fingerprint != state.get('fingerprint') or not graph.is_file():
    if term == '--status':
        sys.exit('STALE / MISSING')
    stage.mkdir()
    try:
        for rel in list(current):
            data = safe(rel)
            if data is None:
                del current[rel]
                continue
            dest = stage / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            os.utime(dest, ns=(current[rel][2], current[rel][2]))
        if old.keys() - current.keys() or not stamp.exists():
            if out.exists():
                shutil.rmtree(out)
        if not current:
            sys.exit('No eligible code.')
        if current != old or not graph.is_file() or (not stamp.exists()):
            stamp.unlink(missing_ok=True)
            result = subprocess.run([sys.executable, '-IB', '-m', 'graphify', 'extract', '.', '--out', str(work), '--code-only', '--max-workers', '2'], cwd=stage, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
            if result.returncode or not graph.is_file():
                sys.exit('Graphify extraction failed.')
            print('INCREMENTAL' if 'incremental scan' in result.stdout else 'BUILT', len(current))
        stamp.write_text(json.dumps(dict(files=current, fingerprint=fingerprint)))
    finally:
        shutil.rmtree(stage)
else:
    print('CURRENT', len(old))
if term in ('--refresh', '--status'):
    sys.exit()
g = json.loads(graph.read_text())
nodes = {n['id']: n for n in g['nodes']}

def label(i):
    n = nodes.get(i, {})
    return f"{n.get('source_file', '')} {n.get('label', i)}"[:180]
hits = {i for i in nodes if term in label(i).casefold()}
for i in list(sorted(hits))[:8]:
    print(label(i))
count = 0
for e in g.get('links', g.get('edges', [])):
    a, b = (e['source'], e['target'])
    if a in hits or b in hits:
        print(label(a), '--', e.get('relation', e.get('type', '?')), '-->', label(b))
        count += 1
        if count >= 16:
            break
