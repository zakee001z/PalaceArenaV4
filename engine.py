"""Real-time fighting simulation. No drawing, keyboard or model dependencies."""
from dataclasses import dataclass,field
import math
import json
from pathlib import Path
from functools import lru_cache
from roster import ROSTER
from combat_config import profile,SIGNATURE_POSES,MOVE_IDS
from combo_rules import COMBAT_VERSION,MAX_CANCELS,MAX_JUGGLE_HITS,can_link,contact_windows

FIGHTERS=[(entry['name'],entry['style'],entry['hp'],entry['power'],entry['armor'],entry['asset']) for entry in ROSTER]
CREATURES=FIGHTERS  # Existing screen code uses this roster name.
TYPES=list(dict.fromkeys(entry['style'] for entry in ROSTER))
ACTIONS=['Punch','Kick','Block','Burst','Low Punch','Sweep','Chain Kick','Uppercut','Dash Kick','Advance','Retreat','Jump','Crouch']
# startup, active duration, recovery, reach, damage multiplier, energy cost, level
MOVES={0:(.10,.09,.17,153,.58,0,'high'),1:(.18,.10,.24,188,.92,0,'high'),
       3:(.25,.08,.29,800,1.24,40,'projectile'),4:(.10,.08,.17,133,.45,0,'mid'),
       5:(.18,.10,.25,174,.68,0,'low'),6:(.12,.12,.30,195,1.18,15,'high'),
       7:(.10,.18,.34,145,1.23,30,'upper'),8:(.16,.12,.32,205,1.12,25,'high')}

COMBO_NAMES={index:dict(zip([6,3,7,8],entry['combos'])) for index,entry in enumerate(ROSTER)}
BASE_PROFILES={
    0:{6:(.10,.12,.25,182,1.12,15,'mid'),8:(.12,.12,.28,195,1.04,25,'mid')},
    1:{6:(.22,.13,.38,202,1.45,25,'high'),3:(.30,.08,.34,800,1.45,45,'projectile'),
       7:(.18,.18,.38,150,1.40,35,'upper'),8:(.19,.16,.36,195,1.35,30,'mid')},
    2:{6:(.09,.12,.22,200,1.05,15,'high'),3:(.20,.08,.25,800,1.10,35,'projectile'),
       7:(.11,.15,.29,170,1.15,25,'upper'),8:(.10,.10,.25,215,.95,20,'high')},
}
PROFILES={index:profile(index) for index in range(len(ROSTER))}
_geometry_path=Path(__file__).parent/'assets'/'contact_geometry.json'
CONTACT_GEOMETRY=json.loads(_geometry_path.read_text()) if _geometry_path.exists() else {}

def move_stats(fighter,move):return _species_move_stats(fighter.species,move)

@lru_cache(maxsize=112)
def _species_move_stats(species,move):
    stats=PROFILES[species].get(move,MOVES[move]);geometry=CONTACT_GEOMETRY.get(str(species))
    if geometry and stats[6]!='projectile':
        rows=SIGNATURE_POSES[species] if move==6 else (1,) if (species,move) in [(9,3),(10,7)] else (move,)
        extent=max(geometry[MOVE_IDS.index(row)*8+frame]+35 for row in rows for frame in [4,5])
        return (*stats[:3],min(stats[3],extent),*stats[4:])
    return stats
def move_name(fighter,move):return ROSTER[fighter.species]['moves'].get(move,ACTIONS[move])

def attack_timing(fighter,attack):
    start,active,recovery=move_stats(fighter,attack.move)[:3]
    return start*attack.startup_scale,active,recovery

def attack_pose(fighter,attack):
    start,active,recovery=attack_timing(fighter,attack);t=attack.elapsed;row=attack.move
    frame=min(3,int(t/max(.001,start)*4)) if t<start else 4+min(1,int((t-start)/active*2)) if t<start+active else 6+min(1,int(max(0,t-start-active)/recovery*2))
    if fighter.species==9 and row==3:row=1
    if fighter.species==10 and row==7:row=1
    if attack.cancelled_from is not None and t<start:frame=2+min(1,int(t/max(.001,start)*2))
    if attack.move==6 and start<=t<start+active:
        progress=(t-start)/active;part=0 if progress<.34 else 1 if progress<.68 else 2
        row=SIGNATURE_POSES[fighter.species][part];frame=5 if part==1 else 4
    return MOVE_IDS.index(row)*8+frame

def contact_reach(fighter,attack):
    reach=move_stats(fighter,attack.move)[3]
    geometry=CONTACT_GEOMETRY.get(str(fighter.species))
    # Sprite endpoint plus the opponent's body radius, capped by move budget.
    return min(reach,max(0,geometry[attack_pose(fighter,attack)]+35)) if geometry else reach

def cancel_open(fighter):
    attack=fighter.attack
    if not attack or not attack.connected or fighter.chain_depth>=MAX_CANCELS:return False
    start,active,recovery=attack_timing(fighter,attack)
    if attack.move==6 and len(attack.contacts)<3:return False
    return start<=attack.elapsed<=start+active+min(.10,recovery*.3)

@dataclass
class Attack:
    move:int
    facing:int
    elapsed:float=0
    connected:bool=False
    emitted:bool=False
    contacts:set=field(default_factory=set)
    startup_scale:float=1.
    cancelled_from:int|None=None
    guarded:bool=False

@dataclass
class Fighter:
    species:int
    hp:float=-1
    energy:float=35
    x:float=400
    y:float=0
    vy:float=0
    vx:float=0
    facing:int=1
    guarding:bool=False
    crouching:bool=False
    attack:Attack|None=None
    stun:float=0
    move_input:int=0
    back_held:bool=False
    animation_time:float=0
    jumped_at:float=-99
    landed_at:float=-99
    last_hit:float=-10
    combo_count:int=0
    combo_until:float=0
    poison_until:float=0
    poison_owner:int=-1
    poison_tick:float=0
    chain_depth:int=0
    combo_damage:int=0
    combo_owner:int=-1
    juggle_hits:int=0
    juggle_active:bool=False
    guard_stun:bool=False
    @property
    def stats(self):return CREATURES[self.species]
    @property
    def fraction(self):return self.hp/self.stats[2]
    def __post_init__(self):
        if self.hp==-1:self.hp=self.stats[2]

@dataclass
class Projectile:
    owner:int
    x:float
    y:float
    facing:int
    power:float=1.24
    ttl:float=1.5
    speed:float=650

def advantage(a,b):
    if a==b:return 1.
    return 1.0

def available(a):return a.hp>0 and a.stun<=0

def can_start(a,move):
    if not available(a) or move not in MOVES:return False
    if a.energy<move_stats(a,move)[5]:return False
    if move in [4,5,7,8,3] and a.y>0:return False
    if a.attack:
        # Faster follow-ups require an actual unblocked hit, never just a key press.
        return cancel_open(a) and can_link(a.attack.move,move)
    return True

def legal(a):
    if not available(a):return []
    if a.attack:return [m for m in MOVES if can_start(a,m)]
    return [m for m in MOVES if can_start(a,m)]+[2,9,10]+([11,12] if a.y<=0 else [])

def rule(a,b,rng,projectiles=(),side=0):
    distance=abs(a.x-b.x)
    if a.y==0 and any(p.owner!=side and abs(p.x-a.x)<240 for p in projectiles) and rng.random()<.5:return 11
    if b.attack and distance<235 and rng.random()<.65:return 2
    if distance>260:
        return 3 if 3 in legal(a) and rng.random()<.25 else 9
    if distance<105 and rng.random()<.12:return 10
    options=[m for m in [0,1,4,5,3] if m in legal(a)]
    return rng.choice(options) if options else 9

class Arena:
    def __init__(self,left=0,right=1):
        self.fighters=[Fighter(left,x=400),Fighter(right,x=1200,facing=-1)]
        self.projectiles=[];self.time=0.;self.remaining=60.;self.finished=False;self.winner=None
        self.events=[]

    def command(self,side,action):
        a,b=self.fighters[side],self.fighters[1-side]
        if self.finished or not available(a):return False
        if action in MOVES:
            if not can_start(a,action):return False
            previous=a.attack
            a.chain_depth=a.chain_depth+1 if previous else 0
            a.energy-=move_stats(a,action)[5]
            a.attack=Attack(action,a.facing,startup_scale=.5 if previous else 1.,cancelled_from=previous.move if previous else None)
            a.guarding=False;a.back_held=False;a.crouching=action in [4,5];a.move_input=0
            return True
        if a.attack:return False
        if action==11:
            if a.y>0:return False
            a.vy=780;a.y=.1;a.guarding=False;a.crouching=False;a.jumped_at=self.time
        elif action==2:
            a.move_input=0;a.back_held=True;a.crouching=False
        elif action==9:a.move_input=a.facing;a.back_held=False;a.crouching=False
        elif action==10:a.move_input=-a.facing;a.back_held=True;a.crouching=False
        elif action==12:a.crouching=True;a.move_input=0
        else:return False
        return True

    def hit(self,side,damage,level,source_x,move=None,contact=0,final_contact=True):
        a,b=self.fighters[side],self.fighters[1-side]
        if b.hp<=0:return None
        # Block only works facing the attacker, grounded, and holding away.
        facing_attacker=(source_x-b.x)*b.facing>=0
        blocked=b.guarding and b.y<=0 and facing_attacker
        if level=='low' and not b.crouching:blocked=False
        if level=='overhead' and b.crouching:blocked=False
        if level=='high' and b.crouching:return None
        if b.juggle_active and b.y>0 and b.juggle_hits>=MAX_JUGGLE_HITS:return None
        continuation=b.combo_owner==side and self.time<a.combo_until and (b.stun>0 or b.juggle_active and b.y>0)
        chain_hits=a.combo_count if continuation else 0
        enemy_phase=attack_timing(b,b.attack) if b.attack else None
        punish=bool(not blocked and b.attack and b.attack.elapsed>=sum(enemy_phase[:2]))
        counter=bool(not blocked and b.attack and b.attack.elapsed<enemy_phase[0] and not continuation)
        damage=max(1,round(damage*(1.08 if punish else 1)*(.16 if blocked else 1)*max(.38,.88**chain_hits)))
        b.hp=max(0,b.hp-damage)
        b.guard_stun=blocked
        b.stun=(.12 if move in [1,3,5,6,7,8] else .09) if blocked else .18 if move==6 and not final_contact else .32 if move in [1,3,5,6,7,8] else .23
        if counter:b.stun+=.03
        knockback=4 if move==6 and not final_contact else 18 if move in [1,5,6,8] else 8
        b.last_hit=self.time;b.x=max(85,min(1515,b.x+(1 if b.x>a.x else -1)*(4 if blocked else knockback)))
        if not blocked:
            b.attack=None;b.guarding=False;b.combo_owner=side;b.combo_count=0;b.combo_damage=0
            a.combo_count=chain_hits+1;a.combo_damage=(a.combo_damage if continuation else 0)+damage;a.combo_until=self.time+1.05
            if move==7 and not b.juggle_active:
                b.y=max(.1,b.y);b.vy=620;b.crouching=False;b.juggle_active=True;b.juggle_hits=0
            elif b.juggle_active and b.y>0:
                b.juggle_hits+=1;b.vy=min(320,max(b.vy,270-b.juggle_hits*55))
        else:
            # A blocked string is not an unbroken hit combo.
            b.combo_owner=-1
        if not blocked and ROSTER[a.species]['style']=='Poison' and move in [3,6]:
            b.poison_until=self.time+3;b.poison_owner=side;b.poison_tick=self.time+.5
        a.energy=min(100,a.energy+(2 if blocked else 7))
        event={'side':side,'damage':damage,'blocked':blocked,'x':b.x,'height':b.y,'time':self.time,'combo':0 if blocked else a.combo_count,'combo_damage':a.combo_damage,'level':level,'move':move,'contact':contact,'counter':counter,'punish':punish,'launch':not blocked and move==7,'finisher':move==6 and final_contact}
        self.events.append(event)
        return event

    def step(self,dt):
        if self.finished:return
        dt=max(0,min(dt,1/30));self.time+=dt;self.remaining=max(0,60-self.time)
        for side,a in enumerate(self.fighters):
            b=self.fighters[1-side]
            a.animation_time+=dt;a.stun=max(0,a.stun-dt);a.energy=min(100,a.energy+dt*4)
            if self.time<a.poison_until and self.time>=a.poison_tick and a.hp>0:
                a.hp=max(0,a.hp-1);a.poison_tick=self.time+.5
                self.events.append({'side':a.poison_owner,'damage':1,'blocked':False,'x':a.x,'height':a.y,'time':self.time,'combo':0,'level':'poison'})
            if not a.attack and a.stun<=0:a.facing=1 if b.x>=a.x else -1
            direction=a.move_input if a.stun<=0 and (not a.attack or a.y>0) else 0
            a.guarding=a.back_held and a.y<=0 and not a.attack and (a.stun<=0 or a.guard_stun)
            speed=ROSTER[a.species]['speed']*(.70 if a.guarding else 1.)
            if a.crouching and a.y<=0:speed=0
            if a.y>0:speed=ROSTER[a.species]['speed']*.8
            a.vx=direction*speed;a.x=max(85,min(1515,a.x+a.vx*dt))
            if a.y>0 or a.vy:
                a.y+=a.vy*dt;a.vy-=1900*dt
                if a.y<=0:
                    a.y=0;a.vy=0;a.landed_at=self.time;a.juggle_active=False;a.juggle_hits=0
        # Ground bodies cannot walk through each other; jumping can cross up.
        a,b=self.fighters
        if max(a.y,b.y)<95 and abs(a.x-b.x)<100:
            sign=1 if b.x>=a.x else -1;mid=(a.x+b.x)/2
            a.x=max(85,min(1515,mid-50*sign));b.x=max(85,min(1515,mid+50*sign))
        pending=[]
        for side,a in enumerate(self.fighters):
            if not a.attack:continue
            attack=a.attack;attack.elapsed+=dt;move=attack.move
            _,_,_,reach,power,cost,level=move_stats(a,move)
            startup,active,recovery=attack_timing(a,attack)
            if (move==8 or move==3 and ROSTER[a.species]['style'] in ['Assassin','Daggers']) and attack.elapsed<startup:a.x=max(85,min(1515,a.x+attack.facing*(300 if move==8 else 180)*dt))
            if level=='projectile' and attack.elapsed>=startup and not attack.emitted:
                speed={'Poison':420,'Electric':850,'Throwing':780,'Wind':560}.get(ROSTER[a.species]['style'],650)
                self.projectiles.append(Projectile(side,a.x+attack.facing*75,a.y+135,attack.facing,power,ttl=2.,speed=speed));attack.emitted=True
            b=self.fighters[1-side]
            if level!='projectile':
                windows=contact_windows(move,startup,active)
                for index,(begin,end,weight) in enumerate(windows):
                    if index in attack.contacts or not begin<=attack.elapsed<end:continue
                    vertical=abs(a.y-b.y)<(220 if b.juggle_active and move not in [4,5] else 190 if move==7 else 130 if a.y>20 else 80)
                    if level=='low' and b.y>25:vertical=False
                    hit_level='overhead' if a.y>20 and move in [0,1] else level
                    in_front=(b.x-a.x)*attack.facing>0
                    if abs(a.x-b.x)<=contact_reach(a,attack) and vertical and in_front:
                        pending.append((side,max(3,a.stats[3]*power-b.stats[4]*.2)*weight,hit_level,a.x,attack,move,index,index==len(windows)-1))
            if attack.elapsed>=startup+active+recovery:a.attack=None
        for p in list(self.projectiles):
            p.x+=p.facing*p.speed*dt;p.ttl-=dt;b=self.fighters[1-p.owner];a=self.fighters[p.owner]
            if abs(p.x-b.x)<55 and abs(p.y-(b.y+(70 if b.crouching else 135)))<65:
                pending.append((p.owner,max(4,a.stats[3]*p.power*advantage(a.stats[1],b.stats[1])-b.stats[4]*.2),'mid',p.x,None,3,0,True))
                self.projectiles.remove(p)
            elif p.ttl<=0 or not 0<p.x<1600:self.projectiles.remove(p)
        # Resolve contacts from this simulation tick together (trades are possible).
        for side,damage,level,x,attack,move,index,final in pending:
            event=self.hit(side,damage,level,x,move=move,contact=index,final_contact=final)
            if attack and event:
                attack.contacts.add(index)
                if event['blocked']:attack.guarded=True
                else:attack.connected=True
        if self.fighters[0].hp<=0 or self.fighters[1].hp<=0 or self.remaining<=0:
            self.finished=True
            left,right=self.fighters[0].fraction,self.fighters[1].fraction
            self.winner=0 if left>right else 1 if right>left else None
