"""Chrome native messaging entry point with a small, fixed command set."""
import json
import struct
import sys
import time
from pathlib import Path
from hashlib import sha256
from foul_imp.browser_control import ORIGIN, browser_folder, read_policy
from foul_imp.windows import activate_existing


def serve(source, sink, folder, origin):
    if origin != ORIGIN:
        return
    while header := source.read(4):
        if len(header) != 4:
            return
        size, = struct.unpack('<I', header)
        if not 0 < size <= 512:
            return
        raw = source.read(size)
        if len(raw) != size:
            return
        try:
            request = json.loads(raw)
        except (ValueError, RecursionError):
            return
        if request == {'command': 'policy'}:
            response = {'policy': read_policy(folder / 'policy.json', int(time.time()*1000))}
        elif request == {'command': 'open'}:
            profile = folder.parent.resolve()
            name = 'FoulImp.Activate.' + sha256(str(profile).casefold().encode()).hexdigest()[:20]
            response = {'opened': activate_existing(name)}
        else:
            return
        payload = json.dumps(response).encode('utf-8')
        sink.write(struct.pack('<I', len(payload)) + payload)
        sink.flush()


if __name__ == '__main__':
    serve(sys.stdin.buffer, sys.stdout.buffer, browser_folder(), sys.argv[1] if len(sys.argv)>1 else '')
