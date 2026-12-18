"""Optional reference-only archive. Machine-specific settings never leave data/reference."""
import json
import os
from pathlib import Path


def locations(root):
    base = root/'data/reference'
    settings = json.loads((root/'config/archive.json').read_text(encoding='utf-8-sig'))
    override = base/'archive.local.json'
    if override.is_file():
        settings.update(json.loads(override.read_text(encoding='utf-8-sig')))
    if os.getenv('NT10K_ARCHIVE'):
        settings['canonical']=os.environ['NT10K_ARCHIVE']
    # Historical overrides may belong to a different machine. Never traverse them
    # outside the permitted project, even to check for a missing file.
    base_root = root.resolve()
    def local(value):
        path = Path(os.path.abspath(root / value))
        if not path.is_relative_to(base_root) or path == base_root:
            return None
        resolved = path.resolve()
        return resolved if resolved.is_relative_to(base_root) and resolved != base_root else None
    defaults = json.loads((root/'config/archive.json').read_text(encoding='utf-8-sig'))
    for name in ['canonical','reference','mirror']:
        path = local(settings[name])
        if path is None:
            print(f"Skipped out-of-workspace {name} override. Using project-local archive defaults.")
            path = local(defaults[name])
        if path is None:
            raise ValueError("Archive defaults must be in the project directory")
        settings[name]=str(path)
    settings['alternate_scripts']=[str(p) for x in settings.get('alternate_scripts',[]) if (p:=local(x))]
    return settings
