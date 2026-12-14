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
            from tkinter import ttk
            settings_tabs=next(child for child in app.settings_page.winfo_children()
                               if isinstance(child,ttk.Notebook))
            assert [settings_tabs.tab(tab,'text') for tab in settings_tabs.tabs()]==['Focus','Audio','Pet','App']
            assert ttk.Style(app.root).lookup('Readable.Treeview','font')=='{Segoe UI} -18'
            report['checks'].append('Focused settings pages and larger task-table type load in the desktop build')
            import ctypes as C
            import time
            from ctypes import wintypes as W
            window_rect=app.pet_layer.user.GetWindowRect
            window_rect.argtypes=[W.HWND,C.POINTER(W.RECT)]
            def desktop_position():
                rect=W.RECT()
                assert window_rect(app.pet_layer.hwnd,C.byref(rect))
                return rect.left,rect.top
            assert not app.pet_layer.visible
            app.open_tutorial();guide=app.tutorial
            assert guide.signal.get()=='[ NO SIGNAL ]'
            app.root.update_idletasks()
            assert app.pet_layer.cinema[0]=='arrival'
            incoming=desktop_position()
            app.pet_layer.cinema=('arrival',time.monotonic()-1.54)
            app.pet_layer.render_current()
            assert incoming!=desktop_position() and app.pet_layer.draw_rect[2]>app.pet_layer.size
            guide.finish_arrival(False)
            assert app.pet_layer.visible and app.state.imp.tutorial_step==0
            guide.name.set('Grimwick')
            assert app.tutorial_event('squish') and app.state.imp.tutorial_step==1
            assert app.blabbing and app.manual_line
            app.open_pet_menu()
            assert app.quick_menu is None
            app.cancel_performance()
            assert not app.blabbing and app.state.imp.tutorial_step==2
            for event in ('squish','resize','rightclick','dial'):assert app.tutorial_event(event)
            from .ban_manager import BanManager
            def press(caption):
                def find(parent):
                    for w in parent.winfo_children():
                        if getattr(w,'caption',None)==caption:return w
                        found=find(w)
                        if found is not None:return found
                btn=find(guide.body)
                assert btn is not None,caption
                btn.invoke()
            assert guide.stage==0
            press('Practise grouping')
            sample=next(w for w in guide.winfo_children() if isinstance(w,BanManager))
            sample.geometry('820x510')
            sample.update_idletasks()
            def buttons(parent):
                for child in parent.winfo_children():
                    if isinstance(child,ttk.Button):yield child
                    yield from buttons(child)
            actions={b.cget('text'):b for b in buttons(sample)}
            for label in ('New group…','Add from Steam…','Enable / disable','Save changes'):
                btn=actions[label]
                assert btn.winfo_ismapped() and btn.winfo_height()>=25,label
            actions['New group…'].invoke()
            actions['Add from Steam…'].invoke()
            assert sample.paths() and sample.groups[0].enabled
            actions['Enable / disable'].invoke()
            actions['Save changes'].invoke()
            assert not app.state.settings.app_groups and guide.stage==1
            press('Focus on a sample task');press('Complete task');press('Try reminders')
            press('Check time');press('Try an alarm');press('3 pm');press('2:30 pm');press('Find Calendar')
            assert guide.stage is None and not app.state.tasks
            guide.advance();assert app.tutorial is None and app.state.imp.tutorial_step==7
            assert app.state.imp.name=='Grimwick' and app.state.imp.adopted
            adopted_voice=app.state.imp.voice_seed;assert adopted_voice==guide.voice_seed
            report['checks'].append('Pet adoption, generated identity and seven hands-on tutorial steps persist without task rewards')
            identity=app.state.imp.id
            app.open_tutorial()
            assert app.tutorial is None
            assert app.state.imp.id==identity and app.state.imp.tutorial_step==7
            with (patch('foul_imp.app.messagebox.askyesno',return_value=True),
                  patch.object(app.sfx,'cue'),patch.object(app.voice,'speak') as farewell_voice):
                app.abandon_imp()
                farewell=app.farewell
                assert farewell.caption.get()=='Wait.'
                assert farewell_voice.call_args.kwargs['gain']<1
                farewell.after_cancel(farewell.job)
                farewell.frame(1)
                assert farewell_voice.call_args.kwargs['gain']>1
                app.pet_layer.cinema=('farewell',time.monotonic()-4.24)
                app.pet_layer.render_current()
                assert desktop_position()[1]>app.pet_layer.y and app.pet_layer.draw_rect[2]<app.pet_layer.size
                farewell.after_cancel(farewell.job)
                farewell.frame(3)
                assert farewell.state()=='withdrawn' and not app.pet_layer.visible
                assert app.curse_cancel is None
                app.cancel_performance()
                assert app.farewell is None and app.state.imp.id==identity
                assert app.pet_layer.visible
                assert desktop_position()==(app.pet_layer.x,app.pet_layer.y)
                app.panel.withdraw()
            report['checks'].append('Arrival and farewell move and deform the actual desktop pet, with native tutorial highlights and a reversible exit')
            from .curse import static_wav
            import io,wave
            with wave.open(io.BytesIO(static_wav(volume=0))) as curse:
                assert curse.getnframes()==60*curse.getframerate()
                assert not any(curse.readframes(curse.getnframes()))
            report['checks'].append('The 60-second farewell curse respects mute and cancellation leaves the same profile')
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
                from .agent_ui import provision
                agent_profile=Path(native_env['LOCALAPPDATA'])/'FoulImp'
                agent_exe=provision(agent_profile,ROOT)
                agent_state=State()
                agent_store=StateStore(agent_profile)
                agent_store.save(agent_state)
                def agent_call(*args,packet=None):
                    p=subprocess.run([str(agent_exe),*args],input=packet,capture_output=True,
                                     env=native_env,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
                    assert p.returncode==0,p.stderr
                    return native_json.loads(p.stdout)
                assert agent_call('status')['tools']==[]
                agent_state.settings.agent_read=agent_state.settings.agent_add=True
                agent_store.save(agent_state)
                assert agent_call('add_task','--title','Sample parcel','--day','tomorrow')['result']=='added'
                request=dict(jsonrpc='2.0',method='tools/call',id=1,params=dict(name='agenda',arguments=dict(day='tomorrow')))
                answer=agent_call('mcp',packet=native_json.dumps(request).encode()+bytes([10]))
                assert 'Sample parcel' in answer['result']['content'][0]['text']
                app.open_agents()
                assert not app.agent_window.add.get() and not app.agent_window.read.get()
                app.agent_window.destroy()
                report['checks'].append('Bundled local agent CLI and MCP read and add only with opt-in access')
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
            for px,py,command in ((.85,.50,'imp_calendar'),(.825,.785,'pet_dial'),(.328,.204,'pet_flame')):
                x,y=round(left+px*width),round(top+py*height)
                pet.pointer_down(x,y,100,100)
                pet.pointer_up(x,y)
                assert app.commands.get_nowait()==command
            report['checks'].append('The brown panel opens Imp Calendar, the dial opens the pet menu, and the flames cancel')
            for size in (128,256,512):
                pet.update('neutral',size,pet.x,pet.y,True,False,20)
                pet.render()
                left,top,width,height=pet.draw_rect
                gap_x,gap_y=left+round(130*width/256),top+round(14*height/256)
                clear_x=left+round(96*width/256)
                bits=pet.surface[-1].value
                def pixel_alpha(x,y):
                    return C.c_ubyte.from_address(bits+4*(y*pet.dimension+x)+3).value
                assert 0<pixel_alpha(gap_x,gap_y)<=8
                assert pixel_alpha(clear_x,gap_y)==0
                pet.pointer_down(gap_x,gap_y,100,100)
                pet.pointer_up(gap_x,gap_y)
                assert app.commands.get_nowait()=='pet_flame'
            app.present()
            report['checks'].append('Originally transparent flame gaps receive cancellation while surrounding clear pixels stay click-through at three sizes')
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
            app.dialogue_size.set('Extra large');app.apply_dialogue_appearance()
            assert bubble_font_size()==round((standard-1)*1.5)+1
            check_bubble_alpha()
            assert pet.alpha_byte<255 and not app.voice.is_speaking
            app.manual_until=0;app.present()
            assert app.bubble_window.state()=='withdrawn'
            report['checks'].append('Corner drag changes the expression live, saves the size and draws the initial spring frame on release in either direction')
            report['checks'].append('Compact bold dialogue uses 10/14/27 px at 128/256/512 px, scales during drag and follows Windows opacity')
            from .core import AppGroup
            with patch.object(app,'open_imp_calendar') as open_calendar:
                app.desktop_command('new_task')
                open_calendar.assert_called_once()
                assert app.panel.state()=='withdrawn'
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
            def click_control(parent,label):
                widgets=list(parent.winfo_children())
                parent.update()
                for widget in widgets:
                    widgets.extend(widget.winfo_children())
                    if 'text' in widget.keys() and widget.cget('text')==label:
                        assert widget.winfo_ismapped(),label
                        for event in ('<Enter>','<ButtonPress-1>','<ButtonRelease-1>'):
                            widget.event_generate(event,x=6,y=6)
                        return
                raise AssertionError(label)
            click_control(manager,'Block now')
            assert manager.rule.get()=='Block now'
            click_control(manager,'Save changes')
            assert len(app.state.settings.selected_apps())==2
            assert app.store.load().settings.block_apps_now and app.enabled.get() and not app.preview.get()
            now=utcnow()
            assert app.engine.policy(now,now,binaries[0]).action=='restrict'
            assert app.engine.policy(now,now).action=='allow'
            app.open_ban_manager()
            click_control(app.ban_manager,'Off')
            click_control(app.ban_manager,'Save changes')
            assert not app.enabled.get() and not app.state.settings.block_apps_now
            report['checks'].append('EZ Ban Manager button clicks save Block now and Off without a focus task')
            report['checks'].append('EZ Ban Manager scans a disposable Steam library, adds multiple matched games and saves the reviewed group')
            report['checks'].append('Tray commands open quick task and EZ Ban Manager with the Control Room closed')
            app.open_browser_controls()
            site_window=app.browser_window
            controls=list(site_window.winfo_children())
            for control in controls:controls.extend(control.winfo_children())
            site_entry=next(c for c in controls if c.winfo_class()=='TEntry')
            site_entry.insert(0,'https://Example.org/news?discard=1')
            next(c for c in controls if getattr(c,'caption','')=='Save sites').invoke()
            assert app.store.load().settings.browser_targets==['example.org','*.example.org']
            site_window.destroy()
            app.state.settings.browser_targets=[]
            report['checks'].append('Custom website entry saves only the domain and optional subdomains')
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
            app.desktop_command('unmute');app.update_audio_menu();assert app.menu.entrycget(0,'label')=='Mute'
            app.desktop_command('mute');app.update_audio_menu();assert app.menu.entrycget(0,'label')=='Unmute'
            from .behaviors import talk_pose
            for expression in app.images:
                pet=app.pet_layer;pet.expression=expression;pet.talking=True;pet.talk_started=0
                assert pet._pose(.31)==talk_pose(.31,expression)
                pet.render(*pet._pose(.31))
            pet.set_talking(False);pet.expression='neutral'
            report['checks'].append('Right-click mute/unmute updates persisted controls; ten distinct subtle speaking transforms render')
            credits=app.state.credits;satisfaction=app.state.satisfaction
            def invite(kind):
                app.pending_challenge=kind
                app.challenge_until=__import__('time').monotonic()+20
                with patch.object(app.engine,'paused',return_value=False):app.challenge_squish()
                app.challenge_prompt.accept()
            app.start_arcade('rps')
            assert app.arcade_window is None
            invite('rps');window=app.arcade_window
            for _ in range(3):window.game._committed='rock';window.throw('paper')
            assert window.game.status=='won';window.close()
            invite('snake');window=app.arcade_window;window.toggle_snake()
            assert window.running and window.tick_job is not None
            window.pause_snake();assert window.tick_job is None and not window.running
            window.toggle_snake();window.after_cancel(window.tick_job);window.tick_job=None
            window.game.player=[(4,5),(3,5),(2,5)];window.game.imp=[(6,5),(7,5),(8,5)]
            with patch.object(window.game,'_imp_turn',return_value='left'):window.snake_tick()
            assert window.game.status=='draw' and window.tick_job is None and not window.running
            window.close()
            assert app.state.arcade.played==2 and app.state.arcade.draws==1
            assert app.state.credits==credits and app.state.satisfaction==satisfaction
            report['checks'].append('Both ASCII games, Snake start/pause/finish timer cleanup and cosmetic draw results')
            for kind in ('rpg','fuses','drop','volts','ratings','dial'):
                invite(kind)
                duel=app.arcade_window
                if kind=='rpg':
                    assert duel.game.boss in range(4) and duel.game.hint()
                if kind=="dial":duel.game.station=99;duel.game.rng.choice=lambda probes:probes[0]
                duel.throw(0)
                assert duel.game.history
                duel.close()
            assert app.state.arcade.played==2
            report['checks'].append('Midnight Matinee and five bonus games accept input without scoring unfinished matches')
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
            app.stop_audio()
            app.behaviors.next_chatter=float('inf')
            app.behaviors.next_gesture=float('inf')
            app.behaviors.next_challenge=float('inf')
            app.manual_until=0
            app.reactions.current=None
            pet.gesture_until=0
            pet.release_at=None
            app.present()
            with patch.object(app,'react'):
                wait_for(lambda:pet.animation_id is None and pet.draw_rect[2]==pet.size,2)
            report['checks'].append('A native corner release draws a visibly wider spring frame and settles at the saved size')
            app.quit();app=None
            restored=StateStore(profile).load()
            assert restored.credits==15 and restored.completed_count==1
            assert restored.arcade.wins==1 and restored.arcade.draws==1 and restored.arcade.played==2
            assert restored.settings.sound_overrides['complete']=='cartoon_13'
            assert restored.imp.name=='Grimwick' and restored.imp.tutorial_step==7
            assert restored.imp.voice_seed==adopted_voice
            assert restored.pet.care_count==2
            assert sum(restored.focus_history.values())==2
            assert restored.settings.app_groups[0].name=='Steam games'
            assert restored.settings.dialogue_size=='Extra large' and restored.settings.dialogue_follows_opacity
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
                view.agendas[0][2].set("Rehearsal tomorrow at 5 pm")
                view.add_short(0)
                assert calendar_store.records()[0].clock=="17:00"
                view.undo_add()
                assert not calendar_store.records()
                view.agendas[0][2].set('Today entry')
                view.add_short(0)
                view.agendas[1][2].set('Tomorrow entry before 5 PM')
                assert '5:00 PM' in view.previews[1].cget('text')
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
            report['checks'].append('Imp Calendar practice saves nothing, and quick-add, deadline preview, search and task sharing work')
            from .imp_calendar import make_entry
            timed_profile=profile/'timed-focus-check'
            timed_store=CalendarStore(timed_profile)
            entry=make_entry('Disposable focus check','2030-06-14','5 PM',vital=True,cutoff='3 PM')
            timed_store.save(entry)
            warning,cutoff=entry.alarm_window()
            app=App(timed_profile)
            with (patch.object(app.adapter,'awake',return_value=True),
                  patch.object(app,'announce_task') as announce,patch('foul_imp.app.TimedFocusNotice') as notice):
                notice.return_value.winfo_exists.return_value=True
                app.sync_imp_calendar(warning)
                app.update_timed_focus(warning)
                assert notice.call_args.args[3] is False
                assert entry.title in announce.call_args.args[0]
                app.update_timed_focus(warning)
                assert notice.call_count==1
                app.update_timed_focus(cutoff)
                assert notice.call_args.args[3] is True
                notice.call_args.args[4]()
                app.update_timed_focus(cutoff)
                assert timed_store.records()[0].done and app.timed_focus_notice is None
            app.quit();app=None
            report['checks'].append('Timed calendar warning, cutoff, and Mark task done run through the real app and persistent calendar')
            from .audio_duck import NotificationMixer
            mixer=NotificationMixer(ROOT)
            mixer.warm()
            assert mixer.process is not None
            mixer_process=mixer.process
            try:
                import time
                time.sleep(1.5)
                assert mixer_process.poll() is None
                mixer_process.stdin.close()
                assert mixer_process.wait(timeout=8)==0
            finally:
                if mixer_process.poll() is None:
                    mixer_process.terminate()
            report['checks'].append('Windows notification mixer helper stays attached to its pipe and exits on parent EOF')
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
