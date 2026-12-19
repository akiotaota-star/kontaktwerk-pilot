"""Machine settings stay in the local app bundle, outside Git."""
import os, plistlib, subprocess, shutil
from pathlib import Path
src=Path(__file__).resolve().parent
def defaults():
    return dict(workspace=str(Path.cwd()),claude=shutil.which("claude") or "claude",
                base="https://example.invalid/index.php?page=",owner="Demo",browser=False,drafts=False)
file=src/"private.plist"
config=plistlib.loads(file.read_bytes()) if file.exists() else defaults()

def check_storage():
    root=Path(config["workspace"])
    if not root.is_absolute() or root.resolve()!=root or not os.access(root,os.W_OK):
        raise ValueError("Arbeitsordner prüfen")
    if config.get("external"):
        vol=Path(config["external"])
        mount=Path(config["mount"])
        disk=plistlib.loads(subprocess.check_output(["diskutil","info","-plist",str(vol)]))
        images=plistlib.loads(subprocess.check_output(["hdiutil","info","-plist"]))["images"]
        if not (disk["VolumeUUID"]==config["uuid"] and disk["Writable"] and not disk["Internal"] and disk["MountPoint"]==str(vol) and root.is_relative_to(mount) and root.stat().st_dev==mount.stat().st_dev and any(Path(i["image-path"]).resolve(strict=True).is_relative_to(vol) and any(t.get("mount-point")==str(mount) for t in i["system-entities"]) for i in images)):
            raise ValueError("Externes Volume prüfen")
    for d in ["work","work/desktop18","work/auto18","work/desktop18/tmp","work/desktop18/cache"]:
        p=root/d
        if p.resolve()!=p or p.parent.stat().st_dev!=root.stat().st_dev:
            raise ValueError("Arbeitsordner prüfen")
        p.mkdir(mode=0o700,exist_ok=True)
        if p.stat().st_dev!=root.stat().st_dev:raise ValueError("Volume prüfen")
