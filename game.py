"""Fullscreen arcade game. Dataset management and training live in AI Lab."""
import math,random,subprocess,sys,textwrap,time
from pathlib import Path
import pygame
from engine import Arena,MOVES,legal,move_stats,move_name,attack_timing,cancel_open,contact_reach
from roster import ROSTER
from inputs import CommandBuffer,COMBOS
from fighter_art import FighterArt
from sprite_loader import load_fighter_portrait
from simulate import policy
from ml_models import load_model_bundle,choose_action,UntrainedPolicy
from audio import AudioDirector
from records import Recorder
ROOT=Path(__file__).parent
W,H=1600,900
BG=(9,13,22);PANEL=(22,29,43);WHITE=(239,235,226);MUTED=(157,171,191);GOLD=(237,191,111);TEAL=(90,210,189);RED=(226,97,109)
MODE_INFO={
 'Explorer':'A data-collection opponent. It uses movement and reach checks, with 25% random exploration to try varied legal actions. It does not train itself while fighting.',
 'Rules':'A programmed opponent. It checks distance, incoming attacks and attack damage per recovery time. Its decisions come from rules, not a learned model.',
 'Random':'Chooses randomly from currently legal actions. It can waste moves or retreat. This is a simple baseline and does not learn.',
 'Untrained':'Zero training matches and no fitted classifier. All actions receive probability 0.5, then feasible actions are chosen randomly. It shares the trained models\' reach checks and reaction interval. This is the zero-data comparison policy.',
 'Easy':'The lowest-scoring trained model in the saved policy trials. See AI Lab for the model, score and sample size. Labels are provisional; different matchups may feel different.',
 'Medium':'The middle-scoring trained model in the saved policy trials. Its classifier scores actions associated with successful short exchanges. Reach and movement checks are programmed.',
 'Hard':'The highest-scoring trained model in the saved policy trials. It has the same reaction interval and combat rules as the other models. Higher difficulty does not mean extra health or damage.'}

class Game:
    def __init__(self,headless=False,data_root=None):
        pygame.mixer.pre_init(22050,-16,2,512)
        pygame.init();self.headless=headless;self.fullscreen=not headless;self.screen=pygame.Surface((W,H));self.clock=pygame.time.Clock()
        settings=(Path(data_root)/'audio_settings.json') if data_root else ROOT/'audio_settings.json'
        self.audio=AudioDirector(ROOT/'assets/audio',settings);self.audio.set_scene('menu')
        self.window=pygame.display.set_mode((W,H) if headless else pygame.display.get_desktop_sizes()[0],0 if headless else pygame.FULLSCREEN)
        pygame.display.set_caption('Oathbound: Tempest Arena')
        self.fonts={n:pygame.font.SysFont('bahnschrift',n,bold=n>=24) for n in [14,16,18,20,24,28,34,44,58,76]}
        self.stages={name:pygame.transform.smoothscale(pygame.image.load(ROOT/'assets'/file).convert(),(W,H)) for name,file in [('Storm Palace','royal_palace.png'),('Original Shrine','woodland_shrine_concept.png'),('Rooftop Dojo','stage.png'),('Moonlit Bamboo','bamboo.png'),('Eclipse Forge','volcano.png')]}
        self.stage_name='Storm Palace';self.page='home';self.chosen=0;self.rival=1;self.target='player';self.mode='Explorer';self.source='simulation';self.bundle=None
        self.debug_boxes=False;self.buttons=[];self.info=None;self.rng=random.Random();self.portraits={};self.art=FighterArt(ROOT/'assets');self.running=True
        self.data_root=Path(data_root) if data_root else ROOT/'player_data';self.recording=None;self.paused=False;self.help_open=False;self.result='';self.pending=None;self.notice='';self.load_models()
        if self.bundle:self.mode='Medium'
    def load_models(self):
        self.bundle=load_model_bundle(ROOT/('sim_models' if self.source=='simulation' else 'player_models')/'model.joblib')
    def text(self,s,x,y,size=20,color=WHITE):self.screen.blit(self.fonts[size].render(str(s),True,color),(x,y))
    def panel(self,rect,color=PANEL,border=None):
        pygame.draw.rect(self.screen,color,rect,border_radius=10)
        if border:pygame.draw.rect(self.screen,border,rect,2,border_radius=10)
    def mouse(self,pos=None):
        x,y=pos or pygame.mouse.get_pos();v=self.viewport();return (x-v.x)*W/v.w,(y-v.y)*H/v.h
    def viewport(self):
        ww,hh=self.window.get_size();s=min(ww/W,hh/H);return pygame.Rect((ww-W*s)/2,(hh-H*s)/2,W*s,H*s)
    def button(self,label,rect,fn,active=False,enabled=True,small=False):
        r=pygame.Rect(rect);color=(135,83,42) if active else (32,43,62)
        if enabled and r.collidepoint(self.mouse()):color=tuple(min(255,c+20) for c in color)
        self.panel(r,color if enabled else (22,27,37),GOLD if active else None);size=16 if small else 20;image=self.fonts[size].render(label,True,WHITE if enabled else (101,112,128));self.screen.blit(image,image.get_rect(center=r.center))
        if enabled:self.buttons.append((r,fn))
    def background(self,dark=0):
        self.screen.blit(self.stages[self.stage_name],(0,0))
        if dark:
            veil=pygame.Surface((W,H),pygame.SRCALPHA);veil.fill((5,9,18,dark));self.screen.blit(veil,(0,0))
    def portrait(self,i,x,y,height,flip=False):
        if i not in self.portraits:self.portraits[i]=load_fighter_portrait(ROOT/'assets'/('motion_'+ROSTER[i]['asset'][7:]+'_v2.png'),index=0)
        image=self.portraits[i];image=pygame.transform.smoothscale(image,(round(height*image.get_width()/image.get_height()),height))
        if flip:image=pygame.transform.flip(image,True,False)
        self.screen.blit(image,image.get_rect(midbottom=(x,y)))
    def open_lab(self):
        if self.page=='fight':self.paused=True
        subprocess.Popen([sys.executable,str(ROOT/'ai_lab.py'),'--open'],cwd=str(ROOT),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if self.fullscreen and not self.headless:self.toggle_fullscreen()
        self.notice='AI Lab opened separately in your browser.'
    def toggle_fullscreen(self):
        self.fullscreen=not self.fullscreen
        self.window=pygame.display.set_mode(pygame.display.get_desktop_sizes()[0] if self.fullscreen else (1280,720),pygame.FULLSCREEN if self.fullscreen else pygame.RESIZABLE)
    def home(self):
        self.background(105)
        title=self.fonts[76].render('OATHBOUND',True,GOLD);self.screen.blit(title,title.get_rect(center=(800,300)))
        subtitle=self.fonts[34].render('TEMPEST ARENA',True,WHITE);self.screen.blit(subtitle,subtitle.get_rect(center=(800,376)))
        pygame.draw.line(self.screen,GOLD,(625,425),(975,425),2)
        self.text('READ THE FIGHT.  CLAIM YOUR MOMENT.',585,455,18,MUTED)
        self.button('PLAY',(620,610,360,70),self.show_selection,True)
    def show_selection(self):self.page='select';self.info=None;self.audio.set_scene('menu');self.load_models()
    def audio_buttons(self,x,y):
        music=self.audio.music_enabled and not self.audio.master_muted;effects=self.audio.effects_enabled and not self.audio.master_muted
        self.button('MUSIC '+('ON' if music else 'OFF'),(x,y,144,43),lambda:self.audio.toggle('music'),active=music,small=True)
        self.button('SFX '+('ON' if effects else 'OFF'),(x+154,y,144,43),lambda:self.audio.toggle('effects'),active=effects,small=True)
    def select(self):
        self.background(210);self.text('OATHBOUND',40,22,34,GOLD);self.text('FIGHTER & ARENA SELECT',590,31,24,WHITE)
        self.button('INTRO',(1170,22,130,42),lambda:setattr(self,'page','home'),small=True)
        self.button('AI LAB',(1312,22,245,42),self.open_lab,small=True)
        # Large opposing portraits frame the actual selected arena preview.
        for index,x,flip,label,color in [(self.chosen,205,False,'PLAYER 1',GOLD),(self.rival,1395,True,'RIVAL',RED)]:
            entry=ROSTER[index];left=40 if not flip else 1290
            self.text(label,left,90,18,color);self.text(entry['name'],left,117,34,WHITE)
            self.portrait(index,x,455,295,flip)
            self.text(entry['style'].upper()+' / '+entry['weapon'].upper(),left,461,16,TEAL)
            self.text('HP '+str(entry['hp'])+' / SPEED '+str(entry['speed']),left,487,14,MUTED)
        self.panel((455,98,690,292),PANEL,GOLD)
        self.screen.blit(pygame.transform.smoothscale(self.stages[self.stage_name],(674,244)),(463,106))
        title=self.fonts[24].render(self.stage_name.upper(),True,GOLD);self.screen.blit(title,title.get_rect(center=(800,369)))
        for i,(name,img) in enumerate(self.stages.items()):
            x=455+i*140;rect=pygame.Rect(x,404,130,82)
            self.panel(rect,PANEL,GOLD if name==self.stage_name else None)
            self.screen.blit(pygame.transform.smoothscale(img,(122,49)),(x+4,408));self.text(name,x+5,463,14,WHITE)
            self.buttons.append((rect,lambda n=name:setattr(self,'stage_name',n)))
        self.button('SELECT PLAYER 1',(40,526,240,46),lambda:setattr(self,'target','player'),self.target=='player',small=True)
        self.button('SELECT RIVAL',(1320,526,240,46),lambda:setattr(self,'target','rival'),self.target=='rival',small=True)
        self.text('Select a side, then choose a fighter',40,589,14,MUTED)
        for i,r in enumerate(ROSTER):
            x=310+(i%7)*140;y=510+(i//7)*108;rect=pygame.Rect(x,y,130,100)
            self.panel(rect,(28,36,52),GOLD if i==self.chosen else RED if i==self.rival else None)
            self.portrait(i,x+65,y+75,71)
            self.text(r['name'],x+7,y+77,14)
            if i==self.chosen:self.text('P1',x+5,y+4,14,GOLD)
            if i==self.rival:self.text('P2',x+100,y+4,14,RED)
            self.buttons.append((rect,lambda i=i:setattr(self,'chosen' if self.target=='player' else 'rival',i)))
        self.text('MODEL SOURCE',40,740,14,MUTED)
        for j,(source,label) in enumerate([('simulation','Simulated AI'),('player','Your AI')]):
            self.button(label,(190+j*180,731,170,37),lambda s=source:self.set_source(s),self.source==source,small=True)
        self.audio_buttons(1235,727)
        self.text('Zero training / neutral action scores' if self.mode=='Untrained' else str(self.bundle['battles'])+' completed matches / '+self.bundle['source'] if self.bundle else 'Train this source in AI Lab to unlock models.',580,741,16,TEAL)
        self.text('OPPONENT',40,788,14,MUTED)
        for j,mode in enumerate(MODE_INFO):
            x=155+j*144;enabled=mode in ['Explorer','Rules','Random','Untrained'] or self.bundle is not None
            self.button(mode,(x,781,104,45),lambda m=mode:setattr(self,'mode',m),mode==self.mode,enabled,small=True)
            self.button('i',(x+108,781,28,45),lambda m=mode:setattr(self,'info',m),small=True)
        enabled=self.mode in ['Explorer','Rules','Random','Untrained'] or self.bundle is not None
        self.button('FIGHT',(1200,781,350,51),self.start,True,enabled)
        self.button('WATCH AI',(1310,843,240,34),lambda:self.start(True),enabled=enabled,small=True)
        self.text('A/D move / S crouch / Space jump / J light / K heavy / hold away to block / H commands',40,852,16,MUTED)
    def set_source(self,source):
        self.source=source;self.load_models()
        if not self.bundle and self.mode in ['Easy','Medium','Hard']:self.mode='Explorer'
    def start(self,exhibition=False):
        self.load_models();self.art.load(self.chosen);self.art.load(self.rival);self.art.trim({self.chosen,self.rival})
        self.arena=Arena(self.chosen,self.rival);self.fighters=self.arena.fighters;self.page='fight';self.paused=False;self.help_open=False;self.result='';self.exhibition=exhibition;self.pending=None
        self.buffer=CommandBuffer(self.chosen);self.ai_due=0.;self.last_movement=0.;self.input_name='FIGHT!';self.effect_events=[];self.hitstop=0.;self.last_event=0;self.result_time=0.;self.feedback_until=0
        self.fx_time=0.;self.input_trail=[];self.notices=[None,None];self.recognized_until=0.;self.shake_until=0.;self.shake_power=0
        self.model=self.bundle['models'][self.bundle['difficulties'][self.mode]] if self.bundle and self.mode in ['Easy','Medium','Hard'] else None
        if self.mode=='Untrained':self.model=UntrainedPolicy(self.rng.randrange(1000000))
        self.model_label='Zero-data policy' if self.mode=='Untrained' else self.bundle['difficulties'][self.mode] if self.model is not None else self.mode
        self.audio.begin_round()
        self.recording=None if exhibition else Recorder(self.mode,self.data_root,self.stage_name,model_source='zero_training' if self.mode=='Untrained' else self.source if self.model else None,model_name=self.model_label)
    def command(self,side,action):
        a,b=self.fighters[side],self.fighters[1-side]
        features=None
        if self.recording:
            from ml_models import extract_features
            features=extract_features(a,b,action)
        if self.arena.command(side,action):
            if action in MOVES:
                self.audio.attack(a.species,action,side)
                if side==0:self.input_name=move_name(a,action).upper()+(' / SPECIAL ACTIVATED' if action in [3,6,7,8] else '')
                if a.attack.cancelled_from is not None:
                    self.notice_for(side,'HIT-CONFIRM CANCEL',move_name(a,action),TEAL)
                elif action in [3,6,7,8]:self.notice_for(side,'SPECIAL',move_name(a,action),GOLD)
            if self.recording:self.recording.action('human' if side==0 else 'opponent',a,b,action,features,self.arena.time)
            return True
        return False
    def notice_for(self,side,title,detail,color=GOLD,duration=.85):
        self.notices[side]={'title':title,'detail':detail,'color':color,'until':self.fx_time+duration}
    def keyboard(self,key,pressed=None,now=None):
        if self.result or self.paused or self.help_open:return
        if getattr(self,'pending',None) and self.fighters[0].stun>0:self.pending=None
        a=self.fighters[0];now=time.monotonic() if now is None else now;keys=pygame.key.get_pressed() if pressed is None else pressed
        if key in [pygame.K_s,pygame.K_d,pygame.K_a,pygame.K_j,pygame.K_k,pygame.K_w,pygame.K_SPACE]:
            self.input_trail.append((pygame.key.name(key).upper(),self.fx_time));self.input_trail=self.input_trail[-8:]
        tokens={pygame.K_s:'D',pygame.K_d:'F' if a.facing>0 else 'B',pygame.K_a:'B' if a.facing>0 else 'F'}
        if key in tokens:self.buffer.add(tokens[key],now)
        if key in [pygame.K_SPACE,pygame.K_w]:self.command(0,11)
        if key in [pygame.K_j,pygame.K_k]:
            held=set()
            if keys[pygame.K_s]:held.add('D')
            forward=pygame.K_d if a.facing>0 else pygame.K_a;back=pygame.K_a if a.facing>0 else pygame.K_d
            if keys[forward] and not keys[back]:held.add('F')
            if keys[back] and not keys[forward]:held.add('B')
            move=self.buffer.action('J' if key==pygame.K_j else 'K',now,keys[pygame.K_s],held)
            remaining=max(0,sum(attack_timing(a,a.attack))-a.attack.elapsed) if a.attack else 0
            buffer_time=.24 if move in [3,6,7,8] else .14
            self.pending=(move,self.arena.time+buffer_time)
            self.input_name=move_name(a,move).upper()
            if self.buffer.last_match:
                self.recognized_until=self.fx_time+1.1;self.notice_for(0,'COMMAND RECOGNIZED',move_name(a,move),GOLD)
            if a.energy<move_stats(a,move)[5]:
                self.input_name+=f' / NEED {move_stats(a,move)[5]} ENERGY';self.feedback_until=self.arena.time+1.5;self.notice_for(0,'NOT ENOUGH ENERGY',self.input_name,RED);self.pending=None;return
            if a.attack:self.input_name+=' / BUFFERED'
            if self.hitstop<=0 and self.command(0,move):self.pending=None
    def update(self,dt):
        if self.page!='fight' or self.paused or self.help_open:return
        self.fx_time+=dt
        if self.hitstop>0:self.hitstop=max(0,self.hitstop-dt);return
        if self.result:self.result_time+=dt;return
        arena=self.arena;a,b=self.fighters
        if not self.exhibition:
            keys=pygame.key.get_pressed();direction=int(keys[pygame.K_d])-int(keys[pygame.K_a])
            if not a.attack and a.stun<=0:
                a.move_input=direction;a.back_held=direction==-a.facing;a.crouching=bool(keys[pygame.K_s] and a.y<=0)
            if arena.time>=self.last_movement and not a.attack and a.stun<=0:
                self.last_movement=arena.time+.65
                if a.crouching:self.command(0,12)
                elif direction:self.command(0,9 if direction==a.facing else 10)
            if self.pending:
                move,until=self.pending
                if arena.time>until:
                    self.notice_for(0,'INPUT EXPIRED','Recover, then try the next link.',MUTED,.6);self.pending=None
                elif self.command(0,move):self.pending=None
        if arena.time>=self.ai_due:
            self.ai_due=arena.time+.24
            for side in ([0,1] if self.exhibition else [1]):
                f,e=self.fighters[side],self.fighters[1-side]
                action=choose_action(self.model,f,e) if self.model is not None else policy(arena,side,self.rng,self.mode.lower())
                if action is not None:self.command(side,action)
        heights=[f.y for f in self.fighters];old_projectiles={id(p) for p in arena.projectiles};arena.step(dt)
        for side,f in enumerate(self.fighters):
            if heights[side]>0 and f.y<=0:self.audio.play('land',side,.35)
            if abs(f.vx)>30 and f.y<=0 and not f.attack:self.audio.footstep(side,arena.time)
        for p in arena.projectiles:
            if id(p) not in old_projectiles:self.audio.play(self.audio.material(self.fighters[p.owner].species),p.owner,.8)
        if self.recording:self.recording.observe(arena.time,finish=arena.finished)
        new_events=arena.events[self.last_event:]
        for event in new_events:
            side=event['side'];self.audio.impact(self.fighters[side].species,self.fighters[1-side].species,side,event['blocked'],event['level'])
            if event['level']!='poison':
                self.hitstop=max(self.hitstop,.018 if event['blocked'] else .065 if event.get('finisher') or event.get('launch') else .045)
                if not event['blocked']:
                    self.shake_until=self.fx_time+.12;self.shake_power=5 if event.get('finisher') else 3
                    if side==1:self.pending=None;self.buffer.events=[]
                    if event.get('punish'):self.notice_for(side,'PUNISH',move_name(self.fighters[side],event['move']),TEAL)
                    elif event.get('launch'):self.notice_for(side,'LAUNCHER HIT','Link a rising strike or rush.',TEAL)
                    elif event.get('counter'):self.notice_for(side,'COUNTER HIT',move_name(self.fighters[side],event['move']),RED)
        self.effect_events.extend(new_events);self.last_event=len(arena.events);self.effect_events=[e for e in self.effect_events if arena.time-e['time']<.5]
        if arena.finished:
            self.result='DRAW' if arena.winner is None else 'YOU WIN' if arena.winner==0 else 'RIVAL WINS'
            self.result_time=0.;self.pending=None;self.audio.finish(arena.winner)
            if self.recording:self.recording.finish('draw' if arena.winner is None else 'human' if arena.winner==0 else 'opponent')
    def bar(self,x,y,width,fraction,color):
        pygame.draw.rect(self.screen,(28,33,44),(x,y,width,24),border_radius=5);pygame.draw.rect(self.screen,color,(x,y,round(width*max(0,min(1,fraction))),24),border_radius=5)
    def fight(self):
        self.background();arena=self.arena
        # Background leaves the arena clear; no training interface occupies gameplay.
        for f in self.fighters:
            if f.poison_until>arena.time:
                pygame.draw.circle(self.screen,(130,200,83),(int(f.x),int(740-f.y-290)),7)
        for i,f in enumerate(self.fighters):
            outcome=None if not self.result else 'draw' if arena.winner is None else 'win' if arena.winner==i else 'lose'
            self.art.draw(self.screen,f,self.fighters[1-i],arena.time+self.result_time,740,outcome,self.result_time)
        if self.debug_boxes and not self.result:
            for f in self.fighters:
                pygame.draw.rect(self.screen,TEAL,(round(f.x-35),round(740-f.y-(130 if f.crouching else 260)),70,130 if f.crouching else 260),2)
                if f.attack:
                    start,active,recovery=attack_timing(f,f.attack);phase='STARTUP' if f.attack.elapsed<start else 'ACTIVE' if f.attack.elapsed<start+active else 'RECOVERY'
                    self.text(phase,round(f.x-50),round(740-f.y-310),14,GOLD)
                    if phase=='ACTIVE' and move_stats(f,f.attack.move)[6]!='projectile':
                        reach=contact_reach(f,f.attack);x=f.x if f.attack.facing>0 else f.x-reach
                        pygame.draw.rect(self.screen,RED,(round(x),round(740-f.y-190),round(reach),160),2)
        for p in ([] if self.result else arena.projectiles):
            f=self.fighters[p.owner];style=ROSTER[f.species]['style'];pos=(round(p.x),round(740-p.y))
            color={'Fire':(255,129,49),'Poison':(128,222,86),'Electric':(110,217,255),'Wind':(118,232,198),'Throwing':(222,225,235)}.get(style,(185,169,255))
            if style=='Throwing':
                pygame.draw.polygon(self.screen,color,[(pos[0]+p.facing*32,pos[1]),(pos[0]-p.facing*17,pos[1]-5),(pos[0]-p.facing*17,pos[1]+5)])
            elif style=='Electric':
                points=[(pos[0]-p.facing*(55-j*12),pos[1]+(12 if j%2 else -12)) for j in range(6)]
                pygame.draw.lines(self.screen,color,False,points,6);pygame.draw.lines(self.screen,WHITE,False,points,2)
            elif style in ['Sword','Wind']:
                rect=pygame.Rect(pos[0]-28,pos[1]-48,56,96)
                pygame.draw.arc(self.screen,color,rect,-math.pi/2 if p.facing>0 else math.pi/2,math.pi/2 if p.facing>0 else math.pi*1.5,7)
            elif style=='Poison':
                for j in range(5):pygame.draw.circle(self.screen,color,(pos[0]-p.facing*j*9,pos[1]+int(math.sin(arena.time*9+j)*13)),max(8,21-j*2))
            else:
                pygame.draw.circle(self.screen,color,pos,20);pygame.draw.circle(self.screen,(245,244,230),pos,9)
                pygame.draw.line(self.screen,color,(pos[0]-p.facing*55,pos[1]),pos,9)
        for effect_index,e in enumerate(self.effect_events):
            contact_height=50 if e['level']=='low' else 190 if e['level']=='upper' else 170 if e['level'] in ['high','overhead'] else 100 if e.get('move')==3 else 135
            impact_y=740-e['height']-contact_height
            age=arena.time-e['time'];x,y=int(e['x']),int(impact_y-age*80);color=TEAL if e['blocked'] else GOLD
            if not any(later['side']==e['side'] for later in self.effect_events[effect_index+1:]):self.text(('BLOCK ' if e['blocked'] else '')+str(e['damage']),x-25,y,24,color)
            if age<.12:
                for j in range(6):
                    angle=j*math.pi/3;pygame.draw.line(self.screen,color,(x,impact_y),(x+math.cos(angle)*(15+age*220),impact_y+math.sin(angle)*(15+age*220)),3)
        if self.fx_time<self.shake_until:
            self.screen.scroll(round(math.sin(self.fx_time*95)*self.shake_power),0)
        shade=pygame.Surface((W,150),pygame.SRCALPHA);shade.fill((5,9,18,200));self.screen.blit(shade,(0,0))
        for i,f in enumerate(self.fighters):
            x=55 if i==0 else 925;self.text(ROSTER[f.species]['name'],x,28,28,GOLD if i==0 else WHITE);self.bar(x,67,620,f.fraction,(95,200,141));self.bar(x,98,620,f.energy/100,(84,155,228));self.text(f'{max(0,math.ceil(f.hp))} HP     {int(f.energy)} ENERGY',x,127,14,MUTED)
        self.text(str(math.ceil(arena.remaining)),756,38,58,GOLD);self.text(self.mode+' / '+self.model_label,620,161,18,WHITE)
        self.combo_hud()
        if not self.result:
            self.panel((35,800,1530,75),(15,21,33));self.text(self.input_name,58,813,20,GOLD);self.text('A/D move · S crouch · Space jump · J/K attack · H combos · P pause · M mute · F9 music · F10 effects · Esc menu',58,847,16,MUTED)
        self.button('AI LAB',(1370,160,180,42),self.open_lab,small=True)
        if self.paused and not self.help_open:self.modal('PAUSED','Press P to resume. Opening AI Lab pauses your match.',lambda:setattr(self,'paused',False))
        if self.result:
            image=self.fonts[58].render(self.result,True,GOLD);self.screen.blit(image,image.get_rect(center=(800,230)))
            self.panel((35,790,1530,100),(14,20,33),GOLD)
            self.text('Round complete / no player data saved' if self.exhibition else 'Completed match saved locally',370,804,16,MUTED)
            self.button('REMATCH',(370,835,390,42),lambda:self.start(self.exhibition),True,enabled=self.result_time>=1.3)
            self.button('FIGHTERS',(790,835,440,42),self.show_selection,enabled=self.result_time>=1.3)
        if self.help_open:self.command_guide()
    def combo_hud(self):
        for side,f in enumerate(self.fighters):
            x=55 if side==0 else 1050
            notice=self.notices[side]
            if notice and self.fx_time<notice['until'] and not self.result:
                self.text(notice['title'],x,214,24,notice['color']);self.text(notice['detail'],x,247,18,WHITE)
            if f.combo_count>=2 and self.arena.time<f.combo_until and not self.result:
                self.text(str(f.combo_count)+' HIT COMBO',x,296,34,GOLD)
                self.text(str(f.combo_damage)+' DAMAGE',x,338,18,WHITE)
        if not self.result:
            trail=[key for key,at in self.input_trail if self.fx_time-at<1.8]
            if trail:self.text('INPUT  '+ ' > '.join(trail),55,768,16,GOLD if self.fx_time<self.recognized_until else MUTED)
            links=[m for m in legal(self.fighters[0]) if m in MOVES]
            if cancel_open(self.fighters[0]) and links:
                labels={0:'J',1:'K',4:'S+J',5:'S+K',3:'special',6:'signature',7:'launcher',8:'rush'}
                self.text('LINK WINDOW  /  '+', '.join(labels[m] for m in links),860,768,16,TEAL)
    def modal(self,title,body,close=None):
        veil=pygame.Surface((W,H),pygame.SRCALPHA);veil.fill((2,5,12,210));self.screen.blit(veil,(0,0));self.panel((380,250,840,380),PANEL,GOLD);self.text(title,420,287,34,GOLD)
        for i,line in enumerate(textwrap.wrap(body,72)):self.text(line,420,352+i*32,20)
        self.button('CLOSE',(955,550,215,48),close or (lambda:setattr(self,'info',None)))
    def command_guide(self):
        veil=pygame.Surface((W,H),pygame.SRCALPHA);veil.fill((4,8,17,232));self.screen.blit(veil,(0,0));self.panel((230,165,1140,570),PANEL,GOLD)
        f=self.fighters[0];self.text(f.stats[0]+' / COMMANDS',270,200,34,GOLD);lines=[('J / K','Light / heavy'),('S + J / S + K','Low strike / sweep'),('Hold away / down + away','High guard / low guard'),('W / Space','Jump')]
        for seq,m in COMBOS[f.species]:lines.append((' > '.join({'F':'Forward','B':'Back','D':'Down'}.get(k,k) for k in seq),move_name(f,m)+f' ({move_stats(f,m)[5]} energy)'))
        for i,(keys,meaning) in enumerate(lines):self.text(keys,275,268+i*44,18,TEAL);self.text(meaning,735,268+i*44,18)
        self.text('On hit: J > K > special. Green LINK WINDOW confirms a cancel; blocked/whiffed hits do not.',275,657,16,TEAL)
        self.text('Down + Forward + J works for every fighter; held or sequential. Specials need energy.',275,680,16,MUTED);self.button('CLOSE / H',(1050,690,265,35),lambda:setattr(self,'help_open',False),small=True)
    def leave(self):
        if self.page=='fight':
            if self.recording and not self.recording.saved:self.recording.finish('abandoned')
            self.show_selection()
        elif self.page=='home':self.running=False
        else:self.page='home';self.info=None
    def run(self,frames=None):
        count=0
        while self.running:
            dt=min(self.clock.tick(60)/1000,.05)
            for event in pygame.event.get():
                if event.type==pygame.QUIT:self.running=False
                if event.type==pygame.WINDOWFOCUSLOST and self.page=='fight':self.paused=True;self.pending=None
                if event.type==pygame.KEYDOWN:
                    if event.key==pygame.K_F11:self.toggle_fullscreen()
                    elif event.key==pygame.K_F2:self.debug_boxes=not self.debug_boxes
                    elif event.key==pygame.K_RETURN and self.page=='home':self.show_selection()
                    elif event.key==pygame.K_m:self.audio.toggle('master')
                    elif event.key==pygame.K_F9:self.audio.toggle('music')
                    elif event.key==pygame.K_F10:self.audio.toggle('effects')
                    elif event.key==pygame.K_ESCAPE:
                        if self.info:self.info=None
                        elif self.help_open:self.help_open=False
                        else:self.leave()
                    elif self.page=='fight':
                        if event.key==pygame.K_p:self.paused=not self.paused
                        elif event.key==pygame.K_h:self.help_open=not self.help_open
                        else:self.keyboard(event.key)
                if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                    for rect,callback in reversed(self.buttons):
                        if rect.collidepoint(self.mouse(event.pos)):self.audio.play('ui',volume=.4);callback();break
            # Fixed small physics ticks keep gameplay independent of render rate.
            remaining=dt
            while remaining>0:
                step=min(remaining,1/120);self.update(step);remaining-=step
            self.audio.set_scene('battle' if self.page=='fight' else 'menu');self.audio.set_paused(self.page=='fight' and (self.paused or self.help_open))
            self.buttons=[];self.screen.fill(BG)
            if self.page=='home':self.home()
            elif self.page=='select':self.select()
            else:self.fight()
            if self.info:
                self.buttons=[];extra=''
                if self.bundle and self.info in self.bundle['difficulties']:extra=' Current model: '+self.bundle['difficulties'][self.info]+'.'
                self.modal(self.info,MODE_INFO[self.info]+extra)
            v=self.viewport();self.window.fill((0,0,0));self.window.blit(pygame.transform.smoothscale(self.screen,v.size),v);pygame.display.flip();count+=1
            if frames and count>=frames:return
        if self.recording and not self.recording.saved:self.recording.finish('abandoned')
        pygame.quit()

if __name__=='__main__':Game().run()
