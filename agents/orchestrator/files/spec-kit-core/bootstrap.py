"""Install the bundled core files without overwriting project files (Python 3.11+)."""
from pathlib import Path
import argparse, json, hashlib, sys

def main():
    p=argparse.ArgumentParser(); p.add_argument('--project',required=True); a=p.parse_args()
    root=Path(a.project).expanduser().resolve()
    if not root.is_dir(): p.error('Create or select the approved project directory first')
    if root == Path(root.anchor) or root == Path.home().resolve(): p.error('Use a dedicated project directory')
    target=root/'.specify'; source=Path(__file__).resolve().parent/'payload'
    report={'project_root':str(root),'created':[],'unchanged':[],'different_preserved':[]}
    if not source.is_dir(): p.error('Bundled payload missing')
    # Preflight all paths, including symlinks, before writing anything.
    for folder in [target, target/'memory',target/'openbot']:
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()): p.error(f'Unsafe directory: {folder}')
    files=sorted(x for x in source.rglob('*') if x.is_file())
    for item in files:
        rel=item.relative_to(source); dest=target/rel
        for path in [target,*[target.joinpath(*rel.parts[:i]) for i in range(1,len(rel.parts)+1)]]:
            if path.is_symlink(): p.error(f'Symlink refused: {path}')
        if not dest.resolve().is_relative_to(root): p.error(f'Outside project: {dest}')
        if dest.exists() and not dest.is_file(): p.error(f'Not a file: {dest}')
    for item in files:
        rel=item.relative_to(source); dest=target/rel; data=item.read_bytes()
        if dest.exists():
            report['unchanged' if dest.read_bytes()==data else 'different_preserved'].append(str(rel)); continue
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f: f.write(data)
        report['created'].append(str(rel))
    for folder in [target/'memory',target/'openbot']:
        if folder.is_symlink(): p.error(f'Symlink refused: {folder}')
        folder.mkdir(exist_ok=True)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0
if __name__=='__main__': sys.exit(main())
