"""Versioned, validated, atomic JSON with last-known-good recovery."""
import json
import os
from pathlib import Path
import shutil
import tempfile
from datetime import datetime
from uuid import uuid4
from .core import State


class StateStore:
    def __init__(self, directory: Path):
        self.directory=directory
        self.path=directory/'state.json'
        self.backup=directory/'state.backup.json'
        self.status='New local profile. Enforcement starts disabled.'

    def _read(self,path):
        if path.stat().st_size>8*1024*1024:raise ValueError('State file is too large')
        return State.from_dict(json.loads(path.read_text(encoding='utf-8')))

    def load(self):
        if not self.path.exists() and not self.backup.exists():return State()
        try:
            result=self._read(self.path)
            self.status='Local profile loaded.'
            return result
        except (OSError,ValueError,TypeError,KeyError,OverflowError):
            try:
                state=self._read(self.backup)
                self.status='Recovered backup; enforcement disabled. Check your settings.'
            except (OSError,ValueError,TypeError,KeyError,OverflowError):
                state=State();self.status='Unreadable profile; using safe defaults. Original file retained until next save.'
            state.settings.enabled=False;state.settings.preview_only=True
            return state

    def save(self,state):
        raw=state.to_dict()
        State.from_dict(raw)  # validate before touching the last valid state
        self.directory.mkdir(parents=True,exist_ok=True)
        fd,temp=tempfile.mkstemp(prefix='state-',suffix='.tmp',dir=self.directory)
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as stream:
                json.dump(raw,stream,ensure_ascii=False,indent=2,allow_nan=False)
                stream.flush();os.fsync(stream.fileno())
            if self.path.exists():
                try:self._read(self.path)
                except (OSError,ValueError,TypeError,KeyError,OverflowError):pass
                else:shutil.copy2(self.path,self.backup)
            os.replace(temp,self.path)
        finally:
            if os.path.exists(temp):os.unlink(temp)


def archive_and_reset(profile,expected_identity):
    """Publish a fresh profile as a directory and retain the old one intact."""
    if profile.is_symlink() or not profile.is_dir():
        raise ValueError('The current profile is unavailable.')
    store=StateStore(profile)
    if store.load().imp.id!=expected_identity:
        raise ValueError('The Imp changed before the reset. The profile was kept.')
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S')
    archive=profile.with_name(f'{profile.name}-abandoned-{stamp}-{uuid4().hex[:8]}')
    staged=Path(tempfile.mkdtemp(prefix=f'.{profile.name}-new-',dir=profile.parent))
    try:
        StateStore(staged).save(State())
        profile.rename(archive)
        try:
            staged.rename(profile)
        except OSError:
            archive.rename(profile)
            raise
        return archive
    finally:
        if staged.exists():
            (staged/'state.json').unlink(missing_ok=True)
            staged.rmdir()
