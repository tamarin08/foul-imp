"""Controller/UI integration smoke test with disposable data; no input injection."""
from pathlib import Path
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from foul_imp.app import App
from foul_imp.core import State,utcnow
from foul_imp.storage import StateStore
import ctypes
from unittest.mock import patch
from foul_imp.pet_window import TV_CORNERS
from foul_imp.pet_ui import HazardPrompt
from foul_imp.behaviors import talk_pose

with tempfile.TemporaryDirectory(prefix='foul-imp-ui-') as tmp:
    initial=State();initial.settings.sfx_enabled=False;initial.settings.sound=False
    StateStore(Path(tmp)).save(initial)
    app=App(Path(tmp))
    try:
        app.panel.withdraw();app.root.withdraw()
        assert len(app.images)==len(app.thumbs)==10
        assert not app.panel.winfo_viewable(),'The pet should start without the full control room'
        app.open_tutorial();guide=app.tutorial;guide.name.set('Doctor Grub');guide.advance()
        adopted_voice=app.state.imp.voice_seed;assert adopted_voice==guide.voice_seed
        assert app.state.imp.name=='Doctor Grub' and app.state.imp.adopted and app.state.imp.tutorial_step==1
        app.tutorial_event('squish');assert app.state.imp.tutorial_step==2
        app.tutorial_event('resize');assert app.state.imp.tutorial_step==3
        app.tutorial_event('dial');assert app.state.imp.tutorial_step==4
        before_lesson=(app.state.satisfaction,app.state.credits,len(app.state.tasks))
        app.cancel_performance();assert app.tutorial is None and app.state.imp.tutorial_step==5
        assert before_lesson==(app.state.satisfaction,app.state.credits,len(app.state.tasks))
        before_care=(app.state.satisfaction,app.state.credits,len(app.state.tasks))
        app.care_for_pet('scratch');app.care_for_pet('snack');app.care_for_pet('scratch')
        assert app.state.pet.care_count==2 and app.state.pet.bond==12
        assert before_care==(app.state.satisfaction,app.state.credits,len(app.state.tasks))
        app.reactions.current=None;app.manual_until=0
        app.behaviors.next_chatter=0;app.behaviors.next_gesture=1e15;app.behaviors.next_challenge=1e15
        app.state.settings.active_start=app.state.settings.active_end=0
        app.pet_tick(__import__('time').monotonic(),utcnow(),__import__('datetime').datetime.now().astimezone(),True)
        assert app.reactions.current.line_id.startswith('idle_proud.')
        app.reactions.current=None
        for opacity in (20,50,100):
            app.state.settings.pet_opacity=opacity
            app.manual_until=__import__('time').monotonic()+2;app.manual_expression='smug';app.manual_line='Transparency check'
            app.present();assert abs(float(app.bubble_window.attributes('-alpha'))-opacity/100)<.01
        fonts=[]
        for size in (128,256,512):
            app.state.settings.sprite_size=size;app.place_pet();app.manual_until=__import__('time').monotonic()+2
            app.present();app.root.update_idletasks()
            font=__import__('tkinter.font',fromlist=['Font']).Font(root=app.root,font=app.bubble.cget('font'));fonts.append(abs(font.cget('size')))
            pet=app.pet_layer;left,top,width,height=pet.draw_rect
            expected=pet.x+left+width/2
            center=app.bubble_window.winfo_x()+app.bubble_window.winfo_width()/2
            assert abs(expected-center)<2,'Dialogue must be centered above the pet'
        assert fonts[0]<fonts[1]<fonts[2]
        app.state.settings.sprite_size=256;app.place_pet()
        app.manual_until=0;app.present()
        quick=app.quick_add_task('Disposable pet-side task','daily',True)
        assert app.state.focus_task==quick.id and quick.repeat=='daily'
        app.quick_complete();assert quick.status=='completed'
        app.state.tasks.clear();app.state.satisfaction=70;app.state.credits=0;app.state.completed_count=0
        for size in (128,200,384,768):
            app.state.settings.sprite_size=size;app.place_pet()
            assert app.pet_layer.dimension==int(size*1.26)
        app.state.settings.sprite_size=256;app.place_pet()
        app.pet_layer.render(1.1,.78)
        surface=app.pet_layer.surface;pixels=ctypes.string_at(surface[-1],app.pet_layer.dimension**2*4)
        assert any(0<a<255 for a in pixels[3::4]),'Expected soft alpha edges'
        assert all(pixels[i]<=pixels[i+3] and pixels[i+1]<=pixels[i+3] and pixels[i+2]<=pixels[i+3] for i in range(0,len(pixels),4)),'Expected premultiplied alpha; a chroma fringe must not be introduced'
        app.pet_layer.render()
        app.pet_layer.set_talking(True);assert app.pet_layer.animation_id is not None
        app.pet_layer.set_resting(True);assert app.pet_layer.animation_id is None
        app.pet_layer.set_resting(False);app.pet_layer.set_talking(False)
        for expression in app.images:
            pet=app.pet_layer;pet.expression=expression;pet.talking=True;pet.talk_started=0
            assert pet._pose(.31)==talk_pose(.31,expression)
            pet.render(*pet._pose(.31))
        pet.set_talking(False);pet.expression='neutral';pet.render()
        for corner,(cx,cy) in TV_CORNERS.items():
            app.state.settings.sprite_size=256;app.place_pet();app.pet_layer.render()
            pet=app.pet_layer;left,top,width,height=pet.draw_rect
            px=round(left+cx*width);py=round(top+cy*height)
            pet.pointer_down(px,py,100,100);assert pet.resizing==corner
            pet.pointer_move(100+(-45 if 'w' in corner else 45),100+(-30 if 'n' in corner else 30))
            grown=pet.size;assert grown>256
            assert pet.expression in {'smug','jovial','gloating'},'Growth must change the face before release'
            app.present();assert pet.size==grown,'Periodic presentation must not reset an active resize'
            assert pet.expression in {'smug','jovial','gloating'},'Presentation must preserve live resize faces'
            pet.pointer_up();event=app.commands.get_nowait();assert event[0]=='pet_resize'
            app.commit_pet_resize(*event[1:]);assert app.state.settings.sprite_size==grown and app.sprite_size.get()==grown
        task=app.engine.add_task('Disposable controller smoke task','medium')
        app.refresh();app.tree.selection_set(task.id)
        app.complete();assert (app.state.satisfaction,app.state.credits)==(90,15)
        app.complete();assert (app.state.satisfaction,app.state.credits)==(90,15)
        app.redeem_minutes.set('5');app.redeem();assert app.state.credits==10
        app.pause();assert app.engine.paused(utcnow())
        app.disable();assert not app.state.settings.enabled
        original=app.state.to_dict()
        preview_lines=[]
        for _ in range(6):
            app.react('denial',preview=True);preview_lines.append(app.preview_reaction.line)
        assert all(item not in preview_lines[max(0,i-3):i] for i,item in enumerate(preview_lines))
        assert app.state.to_dict()==original,'Previews must not alter gameplay or permissions'
        assert app.preview_line_label.cget('text').startswith('denial.')
        with patch.object(app.voice,'stop') as voice_stop,patch.object(app.sfx,'stop') as effects_stop:
            app.change_volume('voice','0');app.change_volume('effects','0')
            assert voice_stop.called and effects_stop.called
        assert app.state.settings.volume==app.state.settings.sfx_volume==0
        before_games=(app.state.satisfaction,app.state.credits,app.state.completed_count)
        app.start_arcade('signal');window=app.arcade_window
        window.guess_value.set(window.game.secret);window.guess()
        assert window.game.status=='won' and window.screen.get('1.0','end').isascii()
        app.arcade_finished(window.game);assert app.state.arcade.wins==1
        window.close();app.start_arcade('casket');window=app.arcade_window
        while window.game.status=='playing':window.move(window.game.remaining%4)
        assert window.game.status=='won' and app.state.arcade.wins==2
        window.close();assert app.arcade_window is None
        app.start_arcade('rps');window=app.arcade_window
        for _ in range(3):window.game._committed='rock';window.throw('paper')
        assert window.game.status=='won' and app.state.arcade.wins==3;window.close()
        app.start_arcade('snake');window=app.arcade_window
        window.toggle_snake();assert window.running and window.tick_job is not None
        with patch.object(window,'focus_displayof',return_value=None):window.pause_if_unfocused()
        assert not window.running and window.tick_job is None
        window.toggle_snake();window.after_cancel(window.tick_job);window.tick_job=None
        window.game.player=[(4,5),(3,5),(2,5)];window.game.imp=[(6,5),(7,5),(8,5)]
        with patch.object(window.game,'_imp_turn',return_value='left'):window.snake_tick()
        assert window.game.status=='draw' and app.state.arcade.draws==1
        assert window.tick_job is None and not window.running and window.screen.get('1.0','end').isascii()
        app.arcade_finished(window.game);assert app.state.arcade.played==4
        window.close();app.start_arcade('snake');window=app.arcade_window;window.toggle_snake();window.close()
        assert window.tick_job is None and window.focus_job is None and not window.running
        assert (app.state.satisfaction,app.state.credits,app.state.completed_count)==before_games
        app.open_sound_cabinet();cabinet=app.sound_cabinet
        cabinet.event.set('squish_proud');cabinet.catalog.selection_clear(0,'end');cabinet.catalog.selection_set(cabinet.names.index('cartoon_13'));cabinet.assign()
        assert app.state.settings.sound_overrides['squish_proud']=='cartoon_13'
        cabinet.catalog.selection_clear(0,'end');cabinet.catalog.selection_set(cabinet.names.index('cartoon_07'));cabinet.assign()
        assert app.state.settings.sound_overrides['squish_proud']=='cartoon_13','Long previews must not replace reaction sounds'
        cabinet.close()
        before_cancel=app.state.to_dict();app.challenge_until=__import__('time').monotonic()+20;app.pending_challenge='rps'
        app.challenge_prompt=HazardPrompt(app.root,'RPS',lambda:app.start_arcade('rps'),app.defer_challenge,root/'assets/icon/foul-imp.ico')
        prompt=app.challenge_prompt
        app.pet_layer.play_gesture('tippy',20);pet=app.pet_layer;pet.render()
        left,top,width,height=pet.draw_rect
        pet.pointer_down(round(left+.5*width),round(top+.1*height),100,100);pet.pointer_up()
        assert app.commands.get_nowait()=='pet_flame' and app.commands.empty()
        app.cancel_performance()
        assert app.state.to_dict()==before_cancel and app.challenge_until==0 and app.pending_challenge is None
        assert pet.gesture_until==0 and not pet.talking
        app.update_audio_menu();assert app.menu.entrycget(1,'state')=='normal'
        app.unmute_all();app.update_audio_menu()
        assert app.menu.entrycget(0,'state')=='normal' and app.menu.entrycget(1,'state')=='disabled'
        app.mute_all();app.update_audio_menu();assert app.menu.entrycget(0,'state')=='disabled'
        app.unmute_all()
        assert prompt.closed and app.challenge_prompt is None
        prompt.accept();assert app.arcade_window is None,'Dismissed invitations cannot launch stale games'
        State.from_dict(app.state.to_dict())
        assert app.state.settings.canvas_base_url==''
        assert not app.bubble_window.winfo_viewable(),'No idle click-to-open header'
        print('Desktop controller smoke passed: all 10 sprites, task completion, idempotency, redemption, pause, disable and save validation.')
        print('Native alpha check passed: arbitrary sizing, squish transform, premultiplied soft edges, and no idle header.')
        print('Dialogue preview isolation, stable IDs and immediate zero-volume cancellation passed.')
        print('All four corner-resize controllers, all four ASCII games, Snake pause/focus/close timers and draw persistence passed; task rewards unchanged.')
        print('Native flame click cancels challenge performance without changing mood, task state or arcade totals.')
        print('Sound cabinet assignment, long-clip rejection and flame dismissal of a real nonmodal invitation passed.')
        print('All mood-specific speaking transforms rendered, and right-click mute/unmute reflects saved audio state.')
    finally:app.quit()
    loaded=StateStore(Path(tmp)).load()
    assert loaded.credits==10 and loaded.completed_count==1 and not loaded.settings.enabled
    assert loaded.arcade.wins==3 and loaded.arcade.played==4 and loaded.arcade.draws==1
    assert loaded.settings.sound_overrides['squish_proud']=='cartoon_13'
    assert loaded.imp.name=='Doctor Grub' and loaded.imp.tutorial_step==5
    assert loaded.imp.voice_seed==adopted_voice
    assert loaded.pet.care_count==2 and loaded.pet.bond==12
    assert loaded.settings.sound and loaded.settings.sfx_enabled
    print('Controller state survived restart; enforcement remains disabled.')
