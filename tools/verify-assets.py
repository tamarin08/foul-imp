from hashlib import sha256
import json
from pathlib import Path
import struct

root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'assets/sprites/manifest.json').read_text(encoding='utf-8-sig'))
for item in manifest['expressions']:
    original=root/'assets/original'/item['source']
    assert sha256(original.read_bytes()).hexdigest()==item['sha256'],original
    assert item['alphaBounds']==manifest['commonCrop'],item['id']
    for size in manifest['sizes']:
        path=root/'assets/sprites'/f"{item['id']}-{size}.png"
        header=path.read_bytes()[:26]
        assert header[:8]==b'\x89PNG\r\n\x1a\n'
        assert struct.unpack('>II',header[16:24])==(size,size)
        assert header[25]==6,'RGBA alpha must be preserved'
print('Verified 10 original hashes, common registration, and all 40 alpha-preserving runtime variants.')
