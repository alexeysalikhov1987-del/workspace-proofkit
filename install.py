"""Install a private Linux workspace. Only explicit add-ons contact registries."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tarfile
import tempfile

src = Path(__file__).resolve().parent
PROFILES = ('docs', 'media', 'graph', 'audit', 'browser', 'montage', 'paper', 'guides')


def copy_new(path, content):
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f'Linked destination: {path.name}')
    if path.exists():
        if not path.is_file() or path.stat().st_nlink != 1 or path.read_bytes() != content:
            raise ValueError(f'Local conflict: {path.name}')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(content)


def seed():
    if dst.resolve() != dst or dst == src or dst in src.parents or src in dst.parents:
        raise ValueError('Use a separate, unlinked install directory')
    dst.mkdir(parents=True, exist_ok=True)
    marker = dst / '.proofkit-v1'
    if any(dst.iterdir()) and not marker.exists():
        raise ValueError('Unmanaged installation')
    if dst.stat().st_uid != os.getuid() or dst.stat().st_mode & 0o077:
        raise ValueError('Use a private directory owned by the current user (mode 0700)')
    copy_new(marker, b'Workspace Proofkit 1\n')
    files = ['env.sh', 'graph.py', 'pdf.py', 'verify.py', 'VERSION']
    files += ['bin/' + name for name in ('wpk-graph', 'wpk-pdf', 'wpk-plan', 'plugin-eval')]
    files += [f'skills/wpk-{name}/SKILL.md' for name in ('code','plan','media','audit','docs')]
    manifest = {}
    for rel in files:
        source = src / rel
        if source.resolve() != source:
            raise ValueError(f'Linked source: {rel}')
        content = source.read_bytes()
        manifest[rel] = hashlib.sha256(content).hexdigest()
        copy_new(dst / rel, content)
        if rel.startswith('bin/'):
            (dst / rel).chmod(0o700)
    copy_new(dst / 'core.json', json.dumps(manifest, sort_keys=True, indent=2).encode())


def run(*cmd, cwd=None, limit=420):
    sp.run(cmd, cwd=cwd or dst, check=True, env=env, timeout=limit)


def unlinked(path):
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f'Linked add-on path: {path.name}')
    return path


def npm(name, *packages):
    root = unlinked(dst / 'js' / name)
    unlinked(root / 'node_modules')
    unlinked(root / 'package-lock.json')
    deps = dict(item.rsplit('@', 1) for item in packages)
    copy_new(root / 'package.json', json.dumps({'private': True, 'dependencies': deps},
                                               indent=2).encode())
    run('npm', 'ci' if (root / 'package-lock.json').exists() else 'install',
        '--no-fund', '--no-audit', cwd=root)


def venv(name, *deps):
    root = unlinked(dst / 'py' / name)
    unlinked(root / 'bin')
    python = root / 'bin/python'
    if not python.exists():
        run(sys.executable, '-m', 'venv', root)
    run(python, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', *deps)
    run(python, '-m', 'pip', 'check')


def repo(name, project, rev):
    folder = unlinked(dst / 'refs' / name)
    if not folder.exists():
        folder.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
            path = Path(temp) / 'checkout'
            run('git', 'init', '-q', path)
            run('git', 'fetch', '--depth=1', 'https://github.com/' + project + '.git',
                rev, cwd=path)
            run('git', 'checkout', '-q', '--detach', 'FETCH_HEAD', cwd=path)
            path.rename(folder)
    if len(rev) == 40:
        current = sp.check_output(['git', 'rev-parse', 'HEAD'], cwd=folder, text=True)
        if current.strip() != rev:
            raise RuntimeError('Wrong revision')
    return folder


def agnix():
    arch = platform.machine()
    expected = {
        'x86_64': '743ebfc3c9686ce192c35669d526365c2a19d73de1d4d4e99d78b0a567e0cddb',
        'aarch64': 'c190461489c1d1880941a4465e4c847aa6dea7b6eb4ddb578c164bfd1498e730',
    }[arch]
    with tempfile.TemporaryDirectory(dir=dst) as temp:
        f = Path(temp) / 'archive.tar.gz'
        url = ('https://github.com/agent-sh/agnix/releases/download/v0.67.1/'
               f'agnix-{arch}-unknown-linux-gnu.tar.gz')
        run('curl', '-fsSL', '--max-time', '90', '--proto', '=https',
            '--proto-redir', '=https', url, '-o', f)
        if hashlib.sha256(f.read_bytes()).hexdigest() != expected:
            raise ValueError('Agnix SHA-256 mismatch')
        with tarfile.open(f) as tar:
            obj, = [m for m in tar if m.isfile() and Path(m.name).name == 'agnix']
            target = dst / 'bin/agnix'
            copy_new(target, tar.extractfile(obj).read())
            target.chmod(0o700)


def provision(name):
    if name == 'docs':
        venv('mark', 'markitdown[docx,xlsx,pptx,pdf]==0.1.10')
        venv('doc', 'docling-slim[format-pdf]==2.159.2', 'pandas',
             'docling-core==2.110.0', 'docling-parse==7.29.1', 'pdfplumber==0.11.11',
             'pypdfium2==5.16.0', 'Pillow')
    elif name == 'graph':
        venv('graph', 'graphifyy==0.9.133')
    elif name == 'media':
        venv('media', 'yt-dlp==2026.12.12', 'yt-dlp-ejs==0.9.0')
        npm('hf', 'hyperframes@0.10.74')
    elif name == 'browser':
        npm('tools', '@playwright/cli@0.1.27', 'playwright@1.62.1', 'skills@1.12.2')
        unlinked(dst / 'browsers')
        run(dst / 'js/tools/node_modules/.bin/playwright', 'install', 'chromium')
    elif name == 'audit':
        npm('echo', 'promptfoo@0.128.0', 'hono@4.13.23')
        agnix()
        repo('plugins', 'openai/plugins', 'e9ae26d8afef9899c8e7cf6b3d50b1755d337cf3')
    elif name == 'montage':
        root = repo('openmontage', 'OpenMontageInc/OpenMontage',
                    'cdf36a075870201b164c1d865c00dbf7243c9ac0')
        venv('om', '-r', root / 'requirements.txt')
        run('npm', 'ci', '--no-audit', '--no-fund', cwd=root / 'remotion-composer')
    elif name == 'paper':
        npm('paper', 'paperclipai@2026.1221.0')
    elif name == 'guides':
        repo('ponytail', 'DietrichGebert/ponytail', 'c01848810e995f356b91dfcf5d1d24fa8c5dda67')
        repo('superpowers', 'obra/superpowers', 'refs/tags/v7.1.0')


def install():
    global dst, env
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prefix', type=Path, default=Path.home() / '.local/share/workspace-proofkit')
    p.add_argument('--with', dest='extras', default='', help=', '.join(PROFILES))
    p.add_argument('--allow-network', action='store_true')
    p.add_argument('--dry-run', action='store_true')
    args = p.parse_args()
    if sys.platform != 'linux' or sys.version_info < (3, 11):
        p.error('Linux with Python 3.11 or later is required')
    dst = Path(os.path.abspath(args.prefix.expanduser()))
    extras = list(dict.fromkeys(args.extras.split(','))) if args.extras else []
    if not set(extras).issubset(PROFILES):
        p.error('Unknown profile. See --help')
    if args.dry_run:
        print(json.dumps({'core': True, 'profiles': extras, 'network_needed': bool(extras)}))
        return
    if extras and not args.allow_network:
        p.error('Optional downloads require --allow-network')
    os.umask(0o077)
    seed()
    env = dict(os.environ, DO_NOT_TRACK='1', DISABLE_TELEMETRY='1',
               npm_config_audit='false', npm_config_fund='false',
               npm_config_update_notifier='false', GIT_TERMINAL_PROMPT='0',
               PLAYWRIGHT_BROWSERS_PATH=str(dst / 'browsers'))
    report = {}
    for name in extras:
        try:
            provision(name)
            report[name] = 'installed'
        except (OSError, RuntimeError, KeyError, ValueError, sp.SubprocessError, tarfile.TarError) as err:
            report[name] = type(err).__name__
        with tempfile.NamedTemporaryFile('w', dir=dst, delete=False) as tmp:
            json.dump(report, tmp, indent=2)
        os.replace(tmp.name, dst / 'install.json')
    for name, folder, profile in (("yt-dlp", "media", "media"), ("markitdown", "mark", "docs")):
        if profile not in extras:
            continue
        exe = dst / "py" / folder / "bin" / name
        link = dst / "bin" / name
        if exe.is_file() and not (link.is_symlink() and link.resolve() == exe.resolve()):
            link.symlink_to(os.path.relpath(exe, link.parent))
    suites = ','.join(extras or ['core'])
    run(sys.executable, '-IB', dst / 'verify.py', '--suite', suites, limit=1200)
    if any(status != 'installed' for status in report.values()):
        sys.exit('Partial installation. Inspect install.json')


if __name__ == '__main__':
    try:
        install()
    except (OSError, ValueError, RuntimeError, sp.SubprocessError) as err:
        sys.exit(str(err))
