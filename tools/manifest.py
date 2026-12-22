#!/usr/bin/env python3
"""Write SHA256SUMS for tracked files only, after staging the release inputs."""
import hashlib
from pathlib import Path
import subprocess

if __name__=='__main__':
    paths=subprocess.check_output(['git','ls-files','-z']).decode('utf-8').split('\0')
    items=[]
    for name in sorted(paths):
        if not name or name=='SHA256SUMS':
            continue
        path=Path(name)
        if not path.is_file() or any(ch in name for ch in ('\n','\r','\\')):
            raise ValueError(name)
        with path.open('rb') as stream:
            digest=hashlib.file_digest(stream,'sha256').hexdigest()
        items.append(f'{digest}  {name}\n')
    Path('SHA256SUMS').write_text(''.join(items))
    print('Indexed',len(items),'tracked files.')
