from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.update import EXECUTABLE, MANIFEST, read_update, version_parts


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temporary=TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory=Path(temporary.name)
        self.bundle=self.directory/'release.zip'
        self.payload=b'Fixture release'
        self.metadata={'format':1,'product':'Foul Imp','version':'0.18.0',
                       'bytes':len(self.payload),'sha256':sha256(self.payload).hexdigest()}

    def write_bundle(self,extra=None):
        with ZipFile(self.bundle,'w') as bundle:
            bundle.writestr(MANIFEST,json.dumps(self.metadata))
            bundle.writestr(EXECUTABLE,self.payload)
            if extra:
                bundle.writestr(extra,b'outside')

    def test_rejects_corrupt_and_unexpected_entries(self):
        self.write_bundle(extra='../outside')
        with self.assertRaisesRegex(ValueError,'original contents'),read_update(self.bundle):
            self.fail('Unexpected ZIP member accepted')
        self.metadata['sha256']='0'*64
        self.write_bundle()
        with self.assertRaisesRegex(ValueError,'checksum does not match'),read_update(self.bundle):
            self.fail('Invalid hash accepted')

    def test_checks_exe_version_then_installed_version(self):
        self.write_bundle()
        with patch('foul_imp.update.executable_identity',return_value=('Foul Imp','0.17.0')):
            with self.assertRaisesRegex(ValueError,'product or version'),read_update(self.bundle):
                self.fail('Different embedded version accepted')
        with patch('foul_imp.update.executable_identity',return_value=('Foul Imp','0.18.0')),read_update(self.bundle) as update:
            marker=self.directory/'Programs/Foul Imp/foul-imp-install.json'
            marker.parent.mkdir(parents=True)
            marker.write_text(json.dumps({'app':'Foul Imp','version':'0.19.0'}),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'newer'),update.install(self.directory,{'local':self.directory},current='0.16.0'):
                pass

    def test_versions_compare_numerically(self):
        self.assertGreater(version_parts('0.20.0'),version_parts('0.9.9'))
        with self.assertRaises(ValueError):
            version_parts('../0.18.0')
