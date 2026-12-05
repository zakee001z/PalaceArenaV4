"""Music crossfades, weapon/element effects and generic fictional character vocals."""
import json
from pathlib import Path
import pygame
from roster import ROSTER

class AudioDirector:
    def __init__(self,folder,settings_path=None):
        self.folder=Path(folder);self.settings_path=Path(settings_path) if settings_path else None
        self.master_muted=False;self.music_enabled=True;self.effects_enabled=True;self.music_volume=.32;self.effects_volume=.65
        self.scene=None;self.paused=False;self.ending=False;self.next_channel=0;self.sounds={};self.tracks={};self.steps=[0.,0.]
        if self.settings_path and self.settings_path.exists():
            try:
                data=json.loads(self.settings_path.read_text())
                for name in ['master_muted','music_enabled','effects_enabled']:
                    if isinstance(data.get(name),bool):setattr(self,name,data[name])
            except (OSError,ValueError):pass
        self.available=bool(pygame.mixer.get_init())
        if self.available:
            pygame.mixer.set_num_channels(20);pygame.mixer.set_reserved(2)
            self.tracks={name:pygame.mixer.Sound(str(self.folder/(name+'_theme.wav'))) for name in ['menu','battle']}
            self.sounds={p.stem:pygame.mixer.Sound(str(p)) for p in self.folder.glob('*.wav') if not p.stem.endswith('_theme')}
        self.refresh()
    def refresh(self):
        if not self.available:return
        music=self.music_volume if self.music_enabled and not self.master_muted else 0
        music*=.38 if self.paused else .55 if self.ending else 1
        for track in self.tracks.values():track.set_volume(music)
        for sound in self.sounds.values():sound.set_volume(self.effects_volume if self.effects_enabled and not self.master_muted else 0)
    def toggle(self,kind='master'):
        name={'master':'master_muted','music':'music_enabled','effects':'effects_enabled'}[kind];setattr(self,name,not getattr(self,name));self.refresh()
        if self.settings_path:
            self.settings_path.parent.mkdir(parents=True,exist_ok=True)
            self.settings_path.write_text(json.dumps({n:getattr(self,n) for n in ['master_muted','music_enabled','effects_enabled']},indent=2))
    def set_scene(self,scene):
        if scene==self.scene:return
        self.scene=scene;self.ending=False
        if self.available:
            active=self.next_channel;pygame.mixer.Channel(1-active).fadeout(650)
            pygame.mixer.Channel(active).play(self.tracks[scene],loops=-1,fade_ms=650);self.next_channel=1-active
        self.refresh()
    def set_paused(self,paused):
        if paused!=self.paused:self.paused=paused;self.refresh()
    def play(self,name,side=None,volume=1):
        if not self.available or self.master_muted or not self.effects_enabled:return
        sound=self.sounds.get(name)
        if sound is None:return
        channel=next((pygame.mixer.Channel(i) for i in range(2,20) if not pygame.mixer.Channel(i).get_busy()),None)
        if channel is None and volume>=.8:channel=pygame.mixer.Channel(19)
        if channel:
            channel.set_volume(volume*(.65 if side==1 else 1),volume*(.65 if side==0 else 1));channel.play(sound)
    def material(self,index):
        role=ROSTER[index]['style']
        return {'Fire':'fire','Iron':'metal','Poison':'poison','Electric':'electric','Wind':'wind','Sword':'blade','Assassin':'blade','Daggers':'blade','Throwing':'blade','Whip':'whip'}.get(role,'fist')
    def attack(self,index,move,side=0):
        material=self.material(index);self.play(material if material!='fist' else ('kick' if move in [1,5,6] else 'fist'),side,.75)
        if move in [1,3,6,7,8]:self.play(f'exert_{index}',side,.48)
    def impact(self,index,victim,side,blocked=False,level='mid'):
        self.play('guard' if blocked else 'poison' if level=='poison' else 'metal' if self.material(index) in ['metal','blade'] else 'impact',side,.85 if level!='poison' else .24)
        if not blocked and level!='poison':self.play(f'hurt_{victim}',1-side,.48)
    def footstep(self,side,now):
        if now>=self.steps[side]:self.play('step',side,.18);self.steps[side]=now+.30
    def finish(self,winner):
        self.ending=True;self.refresh();self.play('round' if winner is None else 'win' if winner==0 else 'lose',volume=.9)
    def begin_round(self):
        self.set_scene('battle');self.ending=False;self.paused=False;self.steps=[0.,0.];self.refresh();self.play('round',volume=.8)
