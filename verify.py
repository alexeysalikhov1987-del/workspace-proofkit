"""Run local fixtures. Report check names and booleans without paths or command output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SUITES = ('core', 'docs', 'media', 'graph', 'audit', 'browser', 'montage',
          'paper', 'guides', 'ffmpeg')
SKILLS = ('code', 'plan', 'media', 'docs', 'audit')


def run_checks(suites, tmp):
    results = {}
    env = dict(HOME=str(tmp), PATH=os.environ['PATH'], LANG='C.UTF-8',
               PLAYWRIGHT_BROWSERS_PATH=str(ROOT / 'browsers'), CI='1',
               DISABLE_TELEMETRY='1', DO_NOT_TRACK='1', NPM_CONFIG_OFFLINE='true',
               PROMPTFOO_DISABLE_TELEMETRY='1', PROMPTFOO_DISABLE_UPDATE='1',
               PROMPTFOO_DISABLE_SHARING='1', PROMPTFOO_DISABLE_REMOTE_GENERATION='1',
               HYPERFRAMES_NO_TELEMETRY='1', REMOTION_DISABLE_TELEMETRY='1',
               PAPERCLIP_TELEMETRY_DISABLED='1')

    def check(label, cmd, match=None, cwd=tmp, timeout=75, *, exact=None):
        try:
            proc = sp.run(cmd, cwd=cwd, timeout=timeout, env=env, stdout=sp.PIPE,
                          stderr=sp.DEVNULL, text=True, errors='replace')
            results[label] = proc.returncode == 0 and (match is None or match in proc.stdout)
            if exact is not None:
                results[label] &= proc.stdout.strip() == exact
        except (OSError, sp.TimeoutExpired):
            results[label] = False

    def tool(label):
        return ROOT / 'bin' / label

    def js(folder, name):
        return ROOT / 'js' / folder / 'node_modules/.bin' / name

    files = ['env.sh', 'graph.py', 'pdf.py', 'verify.py', 'VERSION']
    files += ['bin/' + key for key in ('wpk-graph', 'wpk-pdf', 'wpk-plan', 'plugin-eval')]
    files += [f'skills/wpk-{key}/SKILL.md' for key in SKILLS]
    try:
        recorded = json.loads((ROOT / 'core.json').read_text())
    except (OSError, ValueError):
        recorded = {}
    results['manifest'] = isinstance(recorded, dict) and set(recorded) == set(files)
    for rel in files:
        f = ROOT / rel
        valid = f.is_file() and f.resolve() == f
        results[rel] = (valid and results['manifest'] and
                        hashlib.sha256(f.read_bytes()).hexdigest() == recorded[rel])
        if rel.startswith('bin/'):
            results[rel] &= os.access(f, os.X_OK)
        if rel.endswith('SKILL.md') and valid:
            header = f.read_text(errors='replace').split('---', 2)
            results[rel] &= (len(header) == 3 and not header[0] and
                             f'name: {f.parent.name}' in header[1].splitlines() and
                             'description: ' in header[1] and bool(header[2].strip()))
    if not all(results.values()):
        return results

    check('shell', ['bash', '-ec', 'WPK_CORE_CHECK=1 source "$1"; command -v wpk-plan', 'kit', ROOT / 'env.sh'],
          'wpk-plan')
    check('plan', [tool('wpk-plan')], 'workspace-proofkit')
    if 'graph' in suites:
        project = tmp / 'project'
        project.mkdir()
        (project / 'sample.py').write_text('def example(value):\n    return value * 2\n')
        check('graph', [tool('wpk-graph'), 'example'], 'example', cwd=project, timeout=630)
    if 'docs' in suites:
        check('ocr-eng', ['tesseract', '--list-langs'], 'eng')
        (tmp / 'example.html').write_text('<p>WPK-OK</p>')
        check('markitdown', [tool('markitdown'), 'example.html'], 'WPK-OK')
        script = ("from PIL import Image,ImageDraw; im=Image.new('RGB',(800,240),'white'); "
                  "ImageDraw.Draw(im).text((40,60),'SAMPLE 123',fill='black',font_size=52); "
                  "im.save('sample.pdf')")
        check('pdf-create', [ROOT / 'py/doc/bin/python', '-c', script])
        check('docling-ocr', [tool('wpk-pdf'), 'sample.pdf', 'pdf-output', '--ocr'], 'OCR')
        output = tmp / 'pdf-output/sample.md'
        results['ocr-content'] = output.is_file() and '123' in output.read_text()
    if 'media' in suites:
        check('yt-dlp', [tool('yt-dlp'), '--ignore-config', '--version'])
        check('hyperframes', [js('hf', 'hyperframes'), '--version'])
    if {'media', 'ffmpeg'} & suites:
        # Resolve relative PATH entries as the child processes see them.
        path = os.pathsep.join(str(tmp / entry) for entry in os.get_exec_path(env))
        for name in ('ffmpeg', 'ffprobe'):
            results[name + '-on-path'] = shutil.which(name, path=path) is not None
        check('generate', ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                           'color=blue:s=320x240:r=25:d=1', '-c:v', 'mpeg4', 'test.mp4'])
        check('probe', ['ffprobe', '-v', 'error', '-show_entries', 'stream=nb_frames',
                        '-of', 'csv=p=0', 'test.mp4'], exact='25')
        check('decode', ['ffmpeg', '-v', 'error', '-xerror', '-i', 'test.mp4', '-f', 'null', '-'])
    if 'audit' in suites:
        for name in SKILLS:
            skill = ROOT / 'skills' / ('wpk-' + name)
            check('lint-' + name, [tool('agnix'), '--target', 'codex', '--format', 'json', skill])
            check('eval-' + name, [tool('plugin-eval'), 'analyze', skill, '--format', 'json'], '"score"')
        (tmp / 'echo.yaml').write_text("sharing: false\nproviders: [echo]\nprompts: ['WPK']\n"
                                       "tests:\n  - assert: [{type: equals, value: 'WPK'}]\n")
        check('echo', [js('echo', 'promptfoo'), 'eval', '-c', 'echo.yaml', '--no-cache',
                       '--no-write', '--max-concurrency', '1'])
    if 'browser' in suites:
        for name in ('skills', 'playwright-cli'):
            check(name, [js('tools', name), '--version'])
        script = """(async () => {
          const {chromium} = require('./node_modules/playwright');
          const browser = await chromium.launch();
          try {
            const page = await browser.newPage({offline: true});
            await page.setContent('<title>Proofkit</title>');
            if (await page.title() !== 'Proofkit') throw Error('title');
          } finally { await browser.close(); }
        })().catch(() => process.exit(1))"""
        check('browser', ['node', '-e', script], cwd=ROOT / 'js/tools')
    if 'montage' in suites:
        om = ROOT / 'refs/openmontage'
        check('OpenMontage', [ROOT / 'py/om/bin/python', '-c',
              'from tools.video.video_compose import VideoCompose;from backlot.server import app'], cwd=om)
        check('Remotion', ['node', '-e', "require('remotion');require.resolve('@remotion/cli')"],
              cwd=om / 'remotion-composer')
    if 'paper' in suites:
        check('paperclip-package', ['node', '-e',
              "if(!require('./node_modules/paperclipai/package.json').version)process.exit(1)"],
              cwd=ROOT / 'js/paper')
    if 'guides' in suites:
        for name, skill in [('ponytail', 'ponytail'), ('superpowers', 'systematic-debugging')]:
            results[name] = (ROOT / 'refs' / name / 'skills' / skill / 'SKILL.md').is_file()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', default='core', help=', '.join(SUITES))
    args = parser.parse_args()
    suites = {'core', *args.suite.split(',')}
    if not suites.issubset(SUITES):
        parser.error('Unknown suite')
    with tempfile.TemporaryDirectory() as work:
        results = run_checks(suites, Path(work))
    ok = all(results.values())
    print(json.dumps({'ok': ok, 'suites': sorted(suites), 'checks': results}, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
