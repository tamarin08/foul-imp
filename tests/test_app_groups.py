from datetime import datetime,timezone
from pathlib import Path
import sys,tempfile,unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.core import AppGroup,Engine,State
from foul_imp.steam_library import scan_library


class AppGroups(unittest.TestCase):
    def test_enabled_groups_union_with_ungrouped_and_preserve_protections(self):
        game=r'D:\Steam\Game\Game.exe'
        editor=r'C:\Apps\Editor.exe'
        state=State()
        settings=state.settings
        settings.enabled=True
        settings.active_start=settings.active_end=0
        settings.mode='strict'
        settings.app_groups=[AppGroup('Steam games',True,[game]),AppGroup('Weekend',False,[editor])]
        engine=Engine(state)
        engine.start_focus(engine.add_task('Study').id,25)
        now=datetime.now(timezone.utc)
        self.assertEqual(engine.policy(now,now,game.upper()).action,'restrict')
        self.assertEqual(engine.policy(now,now,editor).action,'allow')
        settings.app_groups[0].enabled=False
        self.assertEqual(engine.policy(now,now,game).action,'allow')
        settings.targets.append(game)
        self.assertEqual(engine.policy(now,now,game).action,'restrict')
        settings.app_groups[1].paths.append(r'C:\Apps\chrome.exe')
        settings.app_groups[1].enabled=True
        self.assertEqual(engine.policy(now,now,r'C:\Apps\chrome.exe').action,'allow')

    def test_migration_and_validation(self):
        raw=State().to_dict()
        raw['settings'].pop('app_groups')
        raw['settings']['targets']=[r'C:\Apps\Game.exe']
        migrated=State.from_dict(raw)
        self.assertEqual(migrated.settings.app_groups,[])
        self.assertEqual(len(migrated.settings.selected_apps()),1)
        raw['settings']['app_groups']=[{'name':'Games','paths':[r'D:\Games\Game.exe'],'enabled':True}]
        self.assertEqual(State.from_dict(raw).settings.app_groups,[AppGroup('Games',True,[r'D:\Games\Game.exe'])])
        for bad in ([{'name':'Games'},{'name':'games'}],[{'name':'Games','paths':[r'C:\Windows\tool.exe']}],[{'name':'Games','paths':['relative.exe']}]):
            raw['settings']['app_groups']=bad
            with self.assertRaises(ValueError):
                State.from_dict(raw)

    def test_steam_scan_finds_multiple_libraries_and_ranks_shipping_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'Steam'
            other=Path(tmp)/'Library'
            apps=root/'steamapps'
            apps.mkdir(parents=True)
            escaped=str(other).replace('\\','\\\\')
            (apps/'libraryfolders.vdf').write_text(f'"libraryfolders"\n{{\n "1"\n {{\n "path" "{escaped}"\n }}\n}}',encoding='utf-8')
            folder=other/'steamapps/common/Example'
            binaries=folder/'Binaries/Win64'
            binaries.mkdir(parents=True)
            for name,location in [('ExampleLauncher.exe',folder),('Example-Win64-Shipping.exe',binaries),('UnityCrashHandler.exe',folder),('chrome.exe',folder)]:
                (location/name).touch()
            (other/'steamapps/appmanifest_123.acf').write_text('"AppState"\n{\n"name" "Example"\n"installdir" "Example"\n}',encoding='utf-8')
            (other/'steamapps/appmanifest_456.acf').write_text('"AppState"\n{\n"name" "Bad"\n"installdir" "../Example"\n}',encoding='utf-8')
            games=scan_library(root)
            self.assertEqual([game.name for game in games],['Example'])
            self.assertEqual([path.name for path in games[0].executables],['Example-Win64-Shipping.exe','ExampleLauncher.exe'])
