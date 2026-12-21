"""Build from a clean checkout into an external, private workspace."""
import os, json, plistlib, shutil, subprocess, sys, re
from pathlib import Path
from settings import config, check_storage, src
os.umask(0o077)
if len(sys.argv)!=2:sys.exit("build.py WORKSPACE_OR_PRIVATE_JSON")
target=Path(sys.argv[1]).resolve(strict=True)
if target.is_relative_to(src):sys.exit("Choose a directory outside the checkout")
if target.is_file():config.update(json.loads(target.read_text()))
else:config["workspace"]=str(target)
root=Path(config["workspace"])
if root.is_relative_to(src):sys.exit("Workspace must be private")
if config["browser"] or config["drafts"]:
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+/index\.php\?page=",config["base"]):sys.exit("Invalid endpoint")
    if not Path(config["claude"]).is_absolute():sys.exit("Absolute Claude launcher required")
if config["drafts"]:
    if not config["browser"] or any(not config[k].strip() or not config[k].isprintable() for k in ("owner","sender","company","signature","contact")):sys.exit("Missing profile")
check_storage()
app=root/"Kontaktwerk Pilot.app"
if app.exists():sys.exit("Move the previous build before rebuilding")
res=app/"Contents/Resources"
exe=app/"Contents/MacOS"
tmp=root/"work/desktop18/tmp"
os.environ.update(TMPDIR=str(tmp),TEMP=str(tmp),TMP=str(tmp),CLANG_MODULE_CACHE_PATH=str(tmp/"clang"))
subprocess.run(["swiftc","-target",os.uname().machine+"-apple-macosx14.0","-module-cache-path",str(tmp/"swift"),str(src/"Pilot.swift"),"-o",str(tmp/"Pilot")],check=True)
res.mkdir(parents=True)
exe.mkdir()
shutil.copy2(tmp/"Pilot",exe/"Pilot")
for n in ["example.txt","lifecycle.py","contact.py","operations.py","activity.py","sonnet.py","settings.py","narrow.py","engine.py","auto.py","receipt.py","pilot.py","editor.py","trim.py","run.py"]:
    shutil.copyfile(src/n,res/n)
(res/"private.plist").write_bytes(plistlib.dumps(config))
(app/"Contents/Info.plist").write_bytes(plistlib.dumps(dict(CFBundleName="Kontaktwerk Pilot",CFBundleIdentifier="local.kontaktwerk.pilot",CFBundleExecutable="Pilot",CFBundlePackageType="APPL",CFBundleVersion="20",CFBundleShortVersionString="2.0",LSMinimumSystemVersion="14.0",NSHighResolutionCapable=True)))
subprocess.run(["codesign","--force","--sign","-","--timestamp=none",str(app)],check=True)
subprocess.run(["codesign","--verify","--strict",str(app)],check=True)
print(app)
