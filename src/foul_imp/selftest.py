"""Packaged-runtime validation. No screenshot capture, user data, or audio playback."""
from pathlib import Path
import json
import tempfile
import traceback
from hashlib import sha256


def run(report_path):
    from .app import App,ROOT
    from .core import State,utcnow
    from .storage import StateStore
    from .calendar_sync import FeedSecret
    from .sfx import scaled_wav
    from .windows import activate_existing
    from .app import activation_name
    from .pet_window import TV_CORNERS,RESIZE_SETTLE_SECONDS,resize_settle
    from unittest.mock import patch
    report={'passed':False,'resource_root_available':ROOT.is_dir(),'checks':[]}
    app=None
    try:
        with tempfile.TemporaryDirectory(prefix='FoulImp-packaged-test-') as tmp:
            initial=State();initial.settings.sfx_enabled=False;initial.settings.sound=False
            profile=Path(tmp);StateStore(profile).save(initial)
            app=App(profile);app.panel.withdraw();app.bubble_window.withdraw()
            app.open_tutorial();guide=app.tutorial;guide.name.set('Grimwick');guide.advance()
            for event in ('squish','resize','dial'):app.tutorial_event(event)
            app.cancel_performance();assert app.tutorial is None and app.state.imp.tutorial_step==5
            assert app.state.imp.name=='Grimwick' and app.state.imp.adopted
            adopted_voice=app.state.imp.voice_seed;assert adopted_voice==guide.voice_seed
            report['checks'].append('Pet adoption, generated identity and five event-driven tutorial steps persist without task rewards')
            from .voice import bundled_command,normalise_wav,colour_voice
            import subprocess,io,wave,os
            voice_env=dict(os.environ);voice_env['PATH']=str(Path(os.environ['WINDIR'])/'System32')
            result=subprocess.run(bundled_command(ROOT,'B',35,adopted_voice),input=b'I am Grimwick. Your tiny domestic tyrant.',capture_output=True,timeout=20,env=voice_env,creationflags=subprocess.CREATE_NO_WINDOW)
            assert result.returncode==0
            with wave.open(io.BytesIO(normalise_wav(result.stdout))) as audio:assert audio.getnframes()>1000
            with wave.open(io.BytesIO(colour_voice(result.stdout))) as audio:assert audio.getnframes()>1000
            report['checks'].append('Bundled eSpeak NG synthesizes a real PCM voice offline with only Windows on PATH; no audio played')
            assert len(app.images)==10 and len(app.sfx.manifest)==62
            assert sum(len(x['lines']) for x in app.reactions.rules.values())>=202
            assert (ROOT/'tools/speak.ps1').is_file() and (ROOT/'assets/audio/LICENSE.txt').is_file()
            assert (ROOT/'tools/install-shortcuts.ps1').is_file()
            for item in app.sfx.manifest.values():
                raw=(ROOT/'assets/audio/sfx'/item['file']).read_bytes()
                assert sha256(raw).hexdigest()==item['sha256'];scaled_wav(raw,25)
            report['checks'].append('Bundled Tk, icon, 10 expressions, 62 SFX, dialogue, speech helper and sound license load')
            if getattr(__import__('sys'),'frozen',False):
                import json as native_json, struct
                from .browser_control import ORIGIN, write_json, LEASE_MS
                native_env=dict(os.environ,LOCALAPPDATA=str(profile/'isolated-appdata'))
                policy_path=Path(native_env['LOCALAPPDATA'])/'FoulImp/browser/policy.json'
                from time import time as epoch_seconds
                now_ms=int(epoch_seconds()*1000)
                policy={'version':1,'revision':now_ms,'targets':['youtu.be'],'reason':'Test focus','expires':now_ms+LEASE_MS}
                write_json(policy_path,policy)
                command=b'{"command":"policy"}'
                packet=struct.pack('<I',len(command))+command
                bridge=ROOT/'browser_bundle/Foul Imp Browser Bridge.exe'
                native=subprocess.run([str(bridge),ORIGIN],input=packet,capture_output=True,env=native_env,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
                assert native.returncode==0 and native_json.loads(native.stdout[4:])=={'policy':policy}
                assert struct.unpack('<I',native.stdout[:4])[0]==len(native.stdout)-4
                assert (ROOT/'browser_bundle/extension/manifest.json').is_file()
                report['checks'].append('Packaged Chrome bridge replies over native messaging with a scoped policy lease')
            app.state.settings.sprite_size=200;app.place_pet();app.pet_layer.render(1.10,.78)
            app.pet_layer.set_talking(True);assert app.pet_layer.animation_id is not None
            app.pet_layer.set_resting(True);assert app.pet_layer.animation_id is None
            app.pet_layer.set_resting(False);app.pet_layer.set_talking(False)
            app.reactions.current=None;app.manual_until=0
            app.behaviors.next_chatter=0;app.behaviors.next_gesture=1e15;app.behaviors.next_challenge=1e15
            app.state.settings.active_start=app.state.settings.active_end=0
            before_care=(app.state.satisfaction,app.state.credits)
            app.care_for_pet('scratch');app.care_for_pet('snack');app.care_for_pet('scratch')
            assert app.state.pet.care_count==2 and (app.state.satisfaction,app.state.credits)==before_care
            app.behaviors.next_chatter=0
            app.manual_until=0
            from datetime import datetime
            import time
            app.pet_tick(time.monotonic(),utcnow(),datetime.now().astimezone(),True)
            assert app.reactions.current.line_id.startswith('idle_proud.')
            app.reactions.current=None;app.manual_until=time.monotonic()+10;app.manual_expression='smug';app.manual_line='Transparency check'
            import ctypes as C
            from ctypes import wintypes as W
            user=app.pet_layer.user
            user.GetAncestor.argtypes=[W.HWND,W.UINT];user.GetAncestor.restype=W.HWND
            user.GetLayeredWindowAttributes.argtypes=[W.HWND,C.POINTER(W.DWORD),C.POINTER(C.c_ubyte),C.POINTER(W.DWORD)]
            def check_bubble_alpha(expected=None):
                app.bubble_window.update_idletasks()
                hwnd=user.GetAncestor(app.bubble_window.winfo_id(),2)
                alpha=C.c_ubyte();flags=W.DWORD()
                assert user.GetLayeredWindowAttributes(hwnd,None,C.byref(alpha),C.byref(flags))
                assert flags.value&2 and alpha.value==(app.pet_layer.alpha_byte if expected is None else expected)
            app.opacity.set(50);app.apply_opacity();app.present()
            check_bubble_alpha()
            app.opacity.set(20);app.apply_opacity();check_bubble_alpha()
            app.pet_layer.set_resting(True);check_bubble_alpha()
            app.pet_layer.set_resting(False);check_bubble_alpha()
            def bubble_font_size():
                return abs(int(app.root.tk.splitlist(app.bubble.cget('font'))[1]))
            for size, pixels in ((128,10),(256,14),(512,27),(200,11)):
                app.state.settings.sprite_size=size
                app.present()
                assert bubble_font_size()==pixels
                assert app.root.tk.splitlist(app.bubble.cget('font'))[2]=='bold'
            font_before=bubble_font_size()
            report['checks'].append('Native alpha window and arbitrary-size squish rendering')
            report['checks'].append('Talking animation starts and dozing stops its timer')
            assert activate_existing(activation_name(profile))
            assert app.commands.get_nowait()=='open'
            report['checks'].append('Profile-specific Windows reopen message acknowledged without broadcast')
            pet=app.pet_layer
            left,top,width,height=pet.draw_rect
            x,y=round(left+.328*width),round(top+.204*height)
            pet.pointer_down(x,y,100,100)
            pet.pointer_up(x,y)
            assert app.commands.get_nowait()=='imp_calendar'
            report['checks'].append('The antenna opens Imp Calendar independently from the flame and dial')
            pet=app.pet_layer;pet.render();left,top,width,height=pet.draw_rect;cx,cy=TV_CORNERS['se']
            pet.pointer_down(round(left+cx*width),round(top+cy*height),100,100);assert pet.resizing=='se'
            pet.pointer_move(150,140);grown=pet.size;assert grown>200
            assert pet.expression in {'smug','gloating','jovial'}
            check_bubble_alpha()
            assert bubble_font_size()>font_before
            assert app.bubble.cget('text')=='Transparency check'
            app.present();assert pet.size==grown
            assert pet.expression in {'smug','gloating','jovial'}
            pet.pointer_up();event=app.commands.get_nowait();assert event[0]=='pet_resize'
            assert pet.resize_delta==grown-200 and pet.resize_settle_at is not None
            assert pet.draw_rect[2]>grown and pet._pose(pet.resize_settle_at+.06)[0]>1
            app.commit_pet_resize(*event[1:]);assert app.sprite_size.get()==grown
            pet.finish_resize(-50)
            assert pet.draw_rect[2]<grown and pet._pose(pet.resize_settle_at+.06)[0]<1
            assert resize_settle(RESIZE_SETTLE_SECONDS,-1)==(1.,1.)
            pet.resize_settle_at=None;pet.reduce_motion=True;pet.finish_resize(50)
            assert pet.resize_settle_at is None
            pet.reduce_motion=False
            app.preview_dialogue_appearance()
            standard=bubble_font_size()
            app.dialogue_size.set('Extra large');app.dialogue_follows.set(False);app.apply_dialogue_appearance()
            assert bubble_font_size()==round((standard-1)*1.5)+1
            check_bubble_alpha(255)
            assert pet.alpha_byte<255 and not app.voice.is_speaking
            app.manual_until=0;app.present()
            assert app.bubble_window.state()=='withdrawn'
            report['checks'].append('Corner drag changes the expression live, saves the size and draws the initial spring frame on release in either direction')
            report['checks'].append('Compact bold dialogue uses 10/14/27 px at 128/256/512 px, scales during drag and follows Windows opacity')
            from .core import AppGroup
            app.desktop_command('new_task')
            assert app.quick_window.winfo_exists() and app.panel.state()=='withdrawn'
            app.quick_window.destroy();app.quick_window=None
            app.desktop_command('ban_manager')
            manager=app.ban_manager
            manager.groups.append(AppGroup('Steam games'))
            manager.index=1
            library=profile/'Example Steam Library'
            steamapps=library/'steamapps'
            binaries=[]
            for number,name in enumerate(('Example One','Example Two','Missing Executable')):
                folder=steamapps/'common'/name
                folder.mkdir(parents=True)
                if number < 2:
                    executable=folder/(name+'.exe')
                    executable.touch()
                    binaries.append(str(executable))
                (steamapps/f'appmanifest_{number}.acf').write_text(
                    f'"AppState"\n{{\n"name" "{name}"\n"installdir" "{name}"\n}}',encoding='utf-8')
            with patch('foul_imp.ban_manager.steam_root',return_value=library):
                manager.steam()
                picker=manager.picker
                deadline=time.monotonic()+5
                while picker.wait_job is not None and time.monotonic()<deadline:
                    picker.update()
                    time.sleep(.02)
            assert len(picker.games)==3 and len(picker.matches)==2
            picker.select_all()
            assert len(picker.tree.selection())==2
            picker.add()
            manager.add_paths([binaries[0].upper(),r'C:\Windows\Tool.exe'])
            assert manager.paths()==binaries and not app.state.settings.app_groups
            manager.save()
            assert len(app.state.settings.selected_apps())==2
            report['checks'].append('EZ Ban Manager scans a disposable Steam library, adds multiple matched games and saves the reviewed group')
            report['checks'].append('Tray commands open quick task and EZ Ban Manager with the Control Room closed')
            task=app.engine.add_task('Isolated packaged runtime check',repeat='daily')
            app.engine.start_focus(task.id,25)
            now=utcnow();local=now.astimezone()
            from .windows import Foreground
            target=Foreground(123,456,binaries[0],False)
            settings=app.state.settings
            with patch.object(app.adapter,'foreground',return_value=target), \
                 patch.object(app.adapter,'minimize',return_value=True) as minimize, \
                 patch.object(app.adapter,'minimized',return_value=False) as minimized, \
                 patch.object(app,'react') as react:
                settings.enabled=True;settings.preview_only=True;settings.mode='strict'
                app.enforce(now,local,True)
                assert app.focus_notice is None and not minimize.called
                settings.preview_only=False
                app.enforce(now,local,True)
                app.enforce(now,local,True)
                assert app.focus_notice is None and minimize.call_count==1 and not react.called
                minimized.return_value=True
                app.enforce(now,local,True)
                assert app.focus_notice is not None and app.focus_notice.break_button.instate(['disabled'])
                assert app.focus_notice.overrideredirect()
                react.assert_called_once_with('denial',confirmed=True)
                app.enforce(now,local,False)
                assert app.focus_notice is None
                settings.mode='gentle';app.state.satisfaction=55
                app.enforce(now,local,True)
                assert app.notice_action=='warn' and app.focus_notice is not None and minimize.call_count==1
                app.focus_notice.close()
                app.enforce(now,local,True)
                assert app.focus_notice is None
                app.state.satisfaction=70
                settings.enabled=False;settings.preview_only=True;settings.mode='balanced'
            report['checks'].append('Preview stays quiet, confirmed minimization offers recovery, and live warnings are throttled without minimizing')
            app.engine.tick(2,now,local)
            assert app.state.focus_history[local.date().isoformat()]==2
            app.notebook.select(app.activity_page);app.refresh_activity()
            assert app.activity_table.item('0','values')[1]=='<1 min'
            report['checks'].append('Activity tab displays actual focus time and the profile keeps it on reload')
            app.refresh();app.tree.selection_set(task.id);app.complete();app.complete()
            assert app.state.credits==15 and len(app.state.tasks)==2
            app.state.settings.pet_opacity=50;app.place_pet()
            app.pause();assert app.engine.paused(utcnow()) and not app.state.settings.enabled
            app.desktop_command('unmute');app.update_audio_menu();assert app.menu.entrycget(1,'state')=='disabled'
            app.desktop_command('mute');app.update_audio_menu();assert app.menu.entrycget(0,'state')=='disabled'
            from .behaviors import talk_pose
            for expression in app.images:
                pet=app.pet_layer;pet.expression=expression;pet.talking=True;pet.talk_started=0
                assert pet._pose(.31)==talk_pose(.31,expression)
                pet.render(*pet._pose(.31))
            pet.set_talking(False);pet.expression='neutral'
            report['checks'].append('Right-click mute/unmute updates persisted controls; ten distinct subtle speaking transforms render')
            credits=app.state.credits;satisfaction=app.state.satisfaction
            app.start_arcade('signal');window=app.arcade_window
            window.guess_value.set(window.game.secret);window.guess();window.close()
            app.start_arcade('casket');window=app.arcade_window
            while window.game.status=='playing':window.move(window.game.remaining%4)
            window.close()
            assert app.state.arcade.wins==2 and app.state.credits==credits and app.state.satisfaction==satisfaction
            app.start_arcade('rps');window=app.arcade_window
            for _ in range(3):window.game._committed='rock';window.throw('paper')
            assert window.game.status=='won';window.close()
            app.start_arcade('snake');window=app.arcade_window;window.toggle_snake()
            assert window.running and window.tick_job is not None
            window.pause_snake();assert window.tick_job is None and not window.running
            window.toggle_snake();window.after_cancel(window.tick_job);window.tick_job=None
            window.game.player=[(4,5),(3,5),(2,5)];window.game.imp=[(6,5),(7,5),(8,5)]
            with patch.object(window.game,'_imp_turn',return_value='left'):window.snake_tick()
            assert window.game.status=='draw' and window.tick_job is None and not window.running
            window.close()
            assert app.state.arcade.played==4 and app.state.arcade.draws==1
            assert app.state.credits==credits and app.state.satisfaction==satisfaction
            report['checks'].append('All four ASCII games, Snake start/pause/finish timer cleanup and cosmetic draw results')
            app.open_sound_cabinet();cabinet=app.sound_cabinet
            cabinet.event.set('complete');cabinet.catalog.selection_clear(0,'end');cabinet.catalog.selection_set(cabinet.names.index('cartoon_13'));cabinet.assign();cabinet.close()
            assert app.sfx.resolve('complete')=='cartoon_13'
            from .pet_ui import HazardPrompt
            app.challenge_prompt=HazardPrompt(app.root,'RPS',lambda:app.start_arcade('rps'),app.defer_challenge,ROOT/'assets/icon/foul-imp.ico')
            prompt=app.challenge_prompt;before_cancel=app.state.to_dict();app.cancel_performance();prompt.accept()
            assert prompt.closed and app.challenge_prompt is None and app.arcade_window is None and app.state.to_dict()==before_cancel
            report['checks'].append('Sound cabinet saves routing; flame cancellation dismisses hazard invitations and invalidates stale acceptance')
            post=user.PostMessageW
            post.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
            def mouse(message,x,y):
                assert post(pet.hwnd,message,int(message!=0x202),(int(y)&65535)<<16|(int(x)&65535))
            def wait_for(condition,seconds):
                deadline=time.monotonic()+seconds
                while not condition() and time.monotonic()<deadline:
                    app.root.update()
                    time.sleep(.006)
                assert condition()
            with patch.object(pet,'pointer_up',wraps=pet.pointer_up) as released:
                for batch in range(10):
                    left,top,width,height=pet.draw_rect
                    for _ in range(24):
                        mouse(0x201,left+width*.51,top+height*.65)
                        mouse(0x202,left+width*.51,top+height*.65)
                    expected=(batch+1)*24
                    wait_for(lambda:released.call_count>=expected,4)
                    assert released.call_count==expected
            assert not pet.pressed and not pet.capturing
            report['checks'].append('240 rapid native squishes run through the Tk event loop without a crash or lost releases')
            pet.render()
            left,top,width,height=pet.draw_rect
            cx,cy=TV_CORNERS['se']
            x,y=round(left+cx*width),round(top+cy*height)
            mouse(0x201,x,y)
            wait_for(lambda:pet.resizing=='se',1)
            mouse(0x200,x+45,y+35)
            mouse(0x202,x+45,y+35)
            wait_for(lambda:pet.resize_settle_at is not None and pet.resize_speed>0,1)
            wait_for(lambda:pet.draw_rect[2]>=pet.size*1.05,1)
            wait_for(lambda:app.state.settings.sprite_size==pet.size,2)
            # Separate spring completion from the independent talking animation.
            app.manual_until=0
            app.reactions.current=None
            pet.gesture_until=0
            pet.release_at=None
            app.present()
            wait_for(lambda:pet.animation_id is None and pet.draw_rect[2]==pet.size,2)
            report['checks'].append('A native corner release draws a visibly wider spring frame and settles at the saved size')
            app.quit();app=None
            restored=StateStore(profile).load()
            assert restored.credits==15 and restored.completed_count==1
            assert restored.arcade.wins==3 and restored.arcade.draws==1 and restored.arcade.played==4
            assert restored.settings.sound_overrides['complete']=='cartoon_13'
            assert restored.imp.name=='Grimwick' and restored.imp.tutorial_step==5
            assert restored.imp.voice_seed==adopted_voice
            assert restored.pet.care_count==2
            assert sum(restored.focus_history.values())==2
            assert restored.settings.app_groups[0].name=='Steam games'
            assert restored.settings.dialogue_size=='Extra large' and not restored.settings.dialogue_follows_opacity
            report['checks'].append('Task, idempotent reward, recurrence, transparency, pause, save and reload')
            from .install import install_application,powershell_path,uninstall_plan
            folders={name:profile/'uninstall-test'/name for name in ('local','desktop','programs')}
            fake=profile/'Fixture executable.exe'
            fake.write_bytes(b'Disposable executable fixture')
            install_application(fake,ROOT,folders)
            fake.write_bytes(b'Second disposable executable fixture')
            installation=install_application(fake,ROOT,folders)
            plan=uninstall_plan(folders)
            assert len(plan['targets'])==2 and installation['uninstall_shortcut'] and installation['calendar_shortcut']
            notes=Path(plan['appRoot'])/'unrelated.txt'
            notes.write_text('Keep this file',encoding='utf-8')
            cleanup=subprocess.run([powershell_path(),'-NoProfile','-NonInteractive','-Command',
                                    (ROOT/'tools/uninstall.ps1').read_text(encoding='utf-8')],
                                   input=json.dumps({**plan,'quiet':True}).encode('utf-8'),
                                   capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
            assert cleanup.returncode==0,cleanup.stdout.decode(errors='replace')
            removed=plan['targets']+installation['shortcuts']+[installation['uninstall_shortcut'],installation['calendar_shortcut']]
            assert all(not Path(path).exists() for path in removed)
            assert notes.is_file() and StateStore(profile).load().imp.name=='Grimwick'
            report['checks'].append('Per-user uninstall removes two disposable installs and their shortcuts while keeping the profile and unrelated files')
            from .calendar_ui import ImpCalendar
            from .imp_calendar import CalendarStore,sync_tasks as sync_calendar
            from .core import Engine
            import tkinter as tk
            calendar_root=tk.Tk()
            calendar_root.withdraw()
            calendar_store=CalendarStore(profile/'calendar-check')
            view=ImpCalendar(calendar_root,calendar_store,ROOT/'assets/icon/foul-imp.ico')
            try:
                view.agendas[0][2].set('Today entry')
                view.add_short(0)
                view.agendas[1][2].set('Tomorrow entry before 5 PM')
                view.agendas[1][4].set(True)
                view.add_short(1)
                assert len(view.agendas[0][-1].get_children())==len(view.agendas[1][-1].get_children())==1
                view.query.set('tomorrow entry')
                assert len(view.events.get_children())==1
                view.go()
                assert view.day==view.tomorrow
                calendar_engine=Engine(State())
                assert sync_calendar(calendar_engine,calendar_store,utcnow())
                assert len(calendar_engine.state.tasks)==2 and calendar_engine.state.tasks[-1].ultra_vital
                assert calendar_store.records()[-1].clock=='17:00'
            finally:
                view.close()
            report['checks'].append('Imp Calendar quick-add, search, inline deadlines and sharing with Foul Imp work in the packaged app')
            secret=FeedSecret(profile/'synthetic.dpapi');value='https://example.invalid/synthetic.ics'
            secret.save(value);assert secret.load()==value;secret.clear()
            report['checks'].append('User-scoped credential encryption with synthetic data only')
            if getattr(__import__('sys'),'frozen',False):
                from zoneinfo import ZoneInfo
                assert ZoneInfo('America/New_York') is not None
                report['checks'].append('Bundled timezone database handles named Canvas/calendar timezones')
            report['passed']=True
    except Exception:
        report['error']=traceback.format_exc()
    finally:
        if app:
            try:app.quit()
            except Exception:pass
    target=Path(report_path);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if not report['passed']:raise SystemExit(1)
