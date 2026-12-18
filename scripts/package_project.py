"""Deterministic, explicitly enumerated source-only distribution. No data inclusion mode."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

ROOT=Path(__file__).resolve().parents[1]
ROOT_FILES={'README.md','AGENTS.md','run_pipeline.ps1','requirements.txt','.gitignore'}
RULES={'src':{'.py','.html'},'tests':{'.py'},'scripts':{'.py'},'config':{'.json'},
       'docs':{'.md','.txt','.csv'}}
BAD=re.compile(r'(?i)(?:\.local|\.env|\.venv|cache|credentials?|secret|token|password|\.tmp|backup|~)')
PRIVATE=re.compile(rb'(?im)-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|(?:password|api[_-]?key|access_token|NT10K_SEC_USER_AGENT)\s*[:=]\s*["\x27][^"\x27\n]{8,}["\x27]|(?:AKIA|ASIA)[A-Z0-9]{16}')


def members(root):
    allowed=json.loads((root/'config/package.json').read_text(encoding='utf8'))['source_files']
    if not ROOT_FILES.issubset(allowed) or len(set(k.casefold() for k in allowed))!=len(allowed):
        raise ValueError('Invalid package list')
    for name in sorted(allowed):
        p=PurePosixPath(name)
        if (BAD.search(name) or not re.fullmatch(r'[a-zA-Z0-9_./-]+',name) or p.is_absolute()
                or '..' in p.parts or p.as_posix()!=name or
                (name not in ROOT_FILES and p.suffix not in RULES.get(p.parts[0],set()))):
            raise ValueError('Disallowed source path')
        if p.suffix=='.csv' and name not in {'docs/literature.csv','docs/review56.csv','docs/literature_comparison.csv'}:
            raise ValueError('Unreviewed CSV')
        path=root/name
        if not path.is_file() or path.resolve()!=root.resolve()/name or path.is_symlink():
            raise ValueError(f'Missing or redirected source {name}')
        content=path.read_bytes()
        if len(content)>1024**2 or b'\0' in content or PRIVATE.search(content):
            raise ValueError(f'Unexpected content in {name}')
        content.decode('utf-8-sig')
        yield name,content


def build(root=ROOT):
    body=dict(members(root))
    hashes={p:sha256(v).hexdigest() for p,v in body.items()}
    body['PACKAGE_SHA256.json']=(json.dumps(hashes,indent=2,sort_keys=True)+'\n').encode()
    output=root/'output/package/NT10K_source.zip'
    output.parent.mkdir(exist_ok=True,parents=True)
    temp=output.with_suffix('.tmp')
    with zipfile.ZipFile(temp,'w') as z:
        for name,content in body.items():
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(temp) as z:
        if set(z.namelist())!=set(body) or any(z.read(k)!=v for k,v in body.items()):
            raise ValueError('Archive verification failed')
    temp.replace(output)
    print(output.name,len(body),'members',sha256(output.read_bytes()).hexdigest())
    return output


if __name__=='__main__':
    build()
