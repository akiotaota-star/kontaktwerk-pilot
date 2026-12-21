"""Install a private macOS Pilot and a project-scoped Freefall MCP bridge."""
import argparse, json, os, platform, shutil, subprocess, sys
from pathlib import Path
from settings import defaults
PIN = '67d375713405aab12cea4bc5eadab121d822af71'
SOURCE = 'https://github.com/walidboulanouar/freefall.git'
src = Path(__file__).resolve().parent

def run(*cmd, cwd=None):
    subprocess.run(list(map(str,cmd)), cwd=cwd, check=True)

def install():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--config', type=Path, help='Private JSON outside the checkout')
    a = parser.parse_args()
    if sys.platform!='darwin' or platform.machine()!='arm64' or sys.version_info[:2]!=(3,12):
        parser.error('Use native Python 3.12 on Apple Silicon')
    os.umask(0o077)
    root=a.destination.absolute()
    if root.exists() or root!=root.resolve() or root.is_relative_to(src) or not root.parent.is_dir():
        parser.error('Choose a new private folder outside the checkout, under an existing directory')
    cfg=defaults()
    if a.config:
        private=a.config.resolve(strict=True)
        if private.is_relative_to(src):parser.error('Keep private JSON outside the repository')
        cfg.update(json.loads(private.read_text()))
    cfg.update(workspace=str(root),guide=True)
    if type(cfg['browser'])!=bool or type(cfg['drafts'])!=bool:parser.error('Use JSON booleans')
    if cfg['browser'] and not (Path(cfg['claude']).is_absolute() and os.access(cfg['claude'],os.X_OK)):
        parser.error('Provide the absolute path of an executable Claude Code launcher')
    root.mkdir(mode=0o700)
    lib=root/'work/freefall'
    lib.mkdir(parents=True)
    for name in ('tmp','home','cache'):(lib/name).mkdir()
    os.environ.update(TMPDIR=str(lib/'tmp'),TMP=str(lib/'tmp'),TEMP=str(lib/'tmp'),
                      XDG_CACHE_HOME=str(lib/'cache'),PIP_DISABLE_PIP_VERSION_CHECK='1',
                      PYTHONDONTWRITEBYTECODE='1')
    os.environ.setdefault('PIP_CACHE_DIR',str(lib/'cache'))
    upstream=lib/'upstream'
    print('1/4  Fetch pinned Freefall',flush=True)
    run('git','init','-q',upstream)
    run('git','fetch','--depth=1',SOURCE,PIN,cwd=upstream)
    run('git','checkout','--detach','-q',PIN,cwd=upstream)
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=upstream,text=True).strip()!=PIN:
        raise SystemExit('Freefall revision mismatch')
    print('2/4  Verify and install locked wheels',flush=True)
    run(sys.executable,'-B','-m','pip','install','--no-compile','--require-hashes','--only-binary=:all:',
        '--target',lib/'deps','-r',upstream/'scripts/brain-lock.txt')
    print('3/4  Build Pilot',flush=True)
    settings=lib/'build.json'
    settings.write_text(json.dumps(cfg))
    try: run(sys.executable,'-B',src/'build.py',settings)
    finally: settings.unlink(missing_ok=True)
    print('4/4  Create Claude Code project and check the MCP tools',flush=True)
    project=root/'Kontaktwerk Guide'
    project.mkdir()
    for name in ('guide.py','followup.py','smoke.py'):shutil.copyfile(src/name,lib/name)
    shutil.copyfile(src/'GUIDE.md',project/'CLAUDE.md')
    (project/'.claude').mkdir()
    (project/'.claude/settings.json').write_text(json.dumps({'model':'claude-sonnet-5-6'}))
    runtime=dict(command=sys.executable,args=['-I','-B',str(lib/'guide.py')])
    (project/'.mcp.json').write_text(json.dumps({'mcpServers':{'pilot-guide':runtime}},indent=2))
    run(sys.executable,'-I','-B',lib/'smoke.py',cwd=lib)
    print('Open in Claude Desktop → Code → Local:',project)

if __name__=='__main__':install()
