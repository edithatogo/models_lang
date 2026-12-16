"""Resolve only PyPI metadata against observed exact pins; never install packages."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]
ROOTS = ['transformers', 'accelerate', 'safetensors', 'pydantic', 'jinja2',
         'einops', 'huggingface-hub', 'torch', 'torchvision', 'torchaudio']
CACHE = {}


def image_owned(name):
    return name in {'torch', 'triton'} or name.startswith('nvidia-')


def fetch(item):
    name, version = item
    key = (name, version)
    if key not in CACHE:
        url = f'https://pypi.org/pypi/{name}/{version}/json'
        with urlopen(url, timeout=30) as response:
            data = json.load(response)
        CACHE[key] = (url, data)
    return key, CACHE[key]


def applies(requirement, extras):
    if requirement.marker is None:
        return True
    for version in ['3.11', '3.12']:
        env = default_environment()
        env.update(python_version=version, python_full_version=version+'.0',
                   sys_platform='linux', platform_system='Linux', platform_machine='x86_64',
                   implementation_name='cpython', platform_python_implementation='CPython')
        for extra in extras | {''}:
            if requirement.marker.evaluate({**env, 'extra': extra}):
                return True
    return False


def compatible(filename):
    try:
        tags = parse_wheel_filename(filename)[3]
    except ValueError:
        return False
    return any((tag.interpreter in {'py3', 'py311', 'py312', 'cp311', 'cp312'} or
                (tag.abi == 'abi3' and tag.interpreter.startswith('cp3') and int(tag.interpreter[2:]) <= 312))
               and (tag.platform == 'any' or ('linux' in tag.platform and tag.platform.endswith('x86_64')))
               for tag in tags)


def resolve(model, observed):
    pins = {canonicalize_name(k): v.split('+', 1)[0] for k, v in observed['packages'].items()}
    wanted = {name: set() for name in ROOTS}
    checked = set()
    while True:
        pending = [(name, pins[name]) for name in wanted if (name, tuple(sorted(wanted[name]))) not in checked]
        if not pending:
            break
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(fetch, pending))
        for name, version in pending:
            checked.add((name, tuple(sorted(wanted[name]))))
            _, data = CACHE[(name, version)]
            for raw in data['info'].get('requires_dist') or []:
                req = Requirement(raw)
                if not applies(req, wanted[name]):
                    continue
                dep = canonicalize_name(req.name)
                if dep not in pins or Version(pins[dep]) not in req.specifier:
                    raise ValueError(f'Observed pin does not satisfy {name}: {raw}; pin={pins.get(dep)}')
                wanted.setdefault(dep, set()).update(req.extras)
    packages, lines = [], []
    for name in sorted(wanted):
        url, data = CACHE[(name, pins[name])]
        wheels = sorted(({'filename': row['filename'], 'sha256': row['digests']['sha256']}
                         for row in data['urls'] if row['packagetype']=='bdist_wheel'
                         and not row.get('yanked') and compatible(row['filename'])), key=lambda row: row['filename'])
        item = {'name': name, 'version': pins[name], 'metadata_url': url,
                'requires_dist': data['info'].get('requires_dist') or [],
                'selected_extras': sorted(wanted[name]), 'image_owned': image_owned(name), 'wheels': wheels}
        packages.append(item)
        if not image_owned(name):
            if not wheels:
                raise ValueError('No compatible wheel: '+name)
            hashes = sorted({row['sha256'] for row in wheels})
            lines.append(name+'=='+pins[name]+' \\\n'+' \\\n'.join('    --hash=sha256:'+digest for digest in hashes))
    body = '# Exact metadata closure of observed pins; CPython3.11/3.12 Linux x86_64.\n'
    body += '# Torch/CUDA packages are supplied by the separately pinned image.\n'+'\n'.join(lines)+'\n'
    out = ROOT/'jobs'/model
    out.mkdir(parents=True, exist_ok=True)
    (out/'requirements.lock').write_text(body)
    receipt = {'schema_version': 1, 'metadata_only': True, 'packages_installed': False,
               'metadata_checked_at_utc': datetime.now(timezone.utc).isoformat(),
               'target': 'CPython 3.11 or 3.12; Linux x86_64', 'roots': ROOTS, 'packages': packages,
               'requirements_sha256': hashlib.sha256(body.encode()).hexdigest()}
    (out/'dependency-metadata.json').write_text(json.dumps(receipt, indent=2)+'\n')
    return {'model': model, 'install_packages': sum(not x['image_owned'] for x in packages),
            'image_owned_packages': sum(x['image_owned'] for x in packages),
            'requirements_sha256': receipt['requirements_sha256']}


if __name__ == '__main__':
    values = json.loads((ROOT/'research/frozen-platform-environments.json').read_text())
    for model in ['elephant', 'nemotron']:
        print(json.dumps(resolve(model, values[model])), flush=True)
    import shutil
    (ROOT/'jobs/mammoth').mkdir(exist_ok=True)
    for filename in ['requirements.lock', 'dependency-metadata.json']:
        shutil.copyfile(ROOT/'jobs/elephant'/filename, ROOT/'jobs/mammoth'/filename)
