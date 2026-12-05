"""Build original instrumental arcade music and effects. No external recordings."""
from pathlib import Path
import wave
import numpy as np

RATE=22050
OUT=Path(__file__).parent/'assets/audio'
RNG=np.random.default_rng(8072)

def hz(note):return 440*2**((note-69)/12)

def tone(note,duration,kind='pluck'):
    t=np.arange(round(RATE*duration))/RATE;frequency=hz(note)
    if kind=='pad':
        env=np.minimum(1,t/.15)*np.minimum(1,(duration-t)/.25)
        return env*(np.sin(2*np.pi*frequency*t)+.22*np.sin(2*np.pi*frequency*2.003*t))*.45
    env=(1-np.exp(-t/.003))*np.exp(-t/(duration*.32))
    signal=sum(np.sin(2*np.pi*frequency*k*t)/(k**(1.7 if kind=='pluck' else 1.2)) for k in range(1,7) if frequency*k<RATE*.45)
    return signal*env*.45

def drum(kind='taiko',duration=.32):
    t=np.arange(round(RATE*duration))/RATE;noise=RNG.normal(0,1,len(t))
    if kind=='taiko':
        phase=2*np.pi*(45*t+95*.045*(1-np.exp(-t/.045)))
        return .7*np.sin(phase)*np.exp(-t/.11)+.1*noise*np.exp(-t/.018)
    if kind=='snare':return .26*noise*np.exp(-t/.045)+.24*np.sin(2*np.pi*155*t)*np.exp(-t/.055)
    return .15*(noise-np.roll(noise,1))*np.exp(-t/.015)

def save(name,signal):
    OUT.mkdir(exist_ok=True,parents=True)
    if signal.ndim==1:signal=np.column_stack((signal,signal))
    edge=min(256,len(signal)//4);ramp=np.linspace(0,1,edge)
    signal[:edge]*=ramp[:,None];signal[-edge:]*=ramp[::-1,None]
    peak=max(1,np.max(np.abs(signal))/.88);pcm=(np.tanh(signal/peak)*30000).astype('<i2')
    with wave.open(str(OUT/(name+'.wav')),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(RATE);f.writeframes(pcm.tobytes())

def music(battle=False):
    bpm=112 if battle else 82;beat=60/bpm;bars=16 if battle else 8;length=round(bars*4*beat*RATE)
    mix=np.zeros((length,2),dtype=np.float64)
    def add(signal,at,volume=1,pan=0):
        start=round(at*RATE);size=min(len(signal),length-start)
        if size<=0:return
        gains=np.array([np.sqrt((1-pan)/2),np.sqrt((1+pan)/2)])
        mix[start:start+size]+=signal[:size,None]*gains*volume
    roots=[50,46,53,48];melody=[0,7,12,10,7,3,5,7,12,15,12,10,7,5,3,7]
    for bar in range(bars):
        root=roots[bar%4];at=bar*4*beat
        for note in [root+12,root+19]:add(tone(note,4*beat,'pad'),at,.11 if battle else .18,(-.35 if note%2 else .35))
        for step in range(8):
            add(tone(root+12+[0,7,12,7][step%4],beat*.75),at+step*beat/2,.14 if battle else .2,(-.35 if step%2 else .35))
            if battle:add(drum('wood',.07),at+step*beat/2,.18)
        for step in range(4):
            add(tone(root,beat*.9,'bass'),at+step*beat,.3 if battle else .14)
            if battle or step%2==0:add(drum('taiko'),at+step*beat,.48 if battle else .19)
            if battle and step%2:add(drum('snare'),at+step*beat,.32)
        if bar%4 in [1,2,3]:
            for step in range(4):
                add(tone(62+melody[(bar*4+step)%len(melody)],beat*.95),at+step*beat,.24 if battle else .19,.12)
    # Circular delay makes the accompaniment loop without cutting its reverb tail.
    mix+=np.roll(mix,round(.17*RATE),axis=0)*.12+np.roll(mix,round(.31*RATE),axis=0)*.08
    return mix

def effect(name):
    duration=.34 if name not in ['win','lose','round'] else 1.5
    t=np.arange(round(RATE*duration))/RATE;n=RNG.normal(0,1,len(t));env=np.exp(-t/.075)
    if name=='ui':return .25*np.sin(2*np.pi*680*t)*np.exp(-t/.025)
    if name in ['step','land']:return .22*n*np.exp(-t/(.018 if name=='step' else .055))+.3*np.sin(2*np.pi*75*t)*env
    if name in ['fist','kick','rush']:return .32*n*np.sin(np.pi*np.minimum(t/.24,1))**2*np.exp(-t/.11)
    if name=='impact':return .38*drum('taiko',duration)+.22*n*np.exp(-t/.018)
    if name in ['blade','metal','guard']:
        ring=sum(np.sin(2*np.pi*f*t)*np.exp(-t/(.04+i*.025))/(i+2) for i,f in enumerate([1050,1693,2411,3547]))
        return .35*ring+.19*n*np.exp(-t/.025)
    if name=='whip':return .6*n*np.exp(-((t-.055)/.006)**2)+.22*n*np.exp(-t/.055)
    if name=='fire':return .34*n*np.exp(-t/.12)+.3*np.sin(2*np.pi*(135*t-95*t*t))*env
    if name=='electric':return (.25*np.sin(2*np.pi*(900*t+2600*t*t))+.22*n)*np.exp(-t/.13)*(np.sin(t*190)>-.3)
    if name=='poison':return .35*np.sin(2*np.pi*(230*t+14*np.sin(t*23)))*np.exp(-t/.16)+.13*n*env
    if name=='wind':return .3*n*np.sin(np.pi*t/duration)**2*np.exp(-t/.18)
    if name in ['win','lose','round']:
        result=np.zeros(len(t));notes={'win':[62,65,69,74],'lose':[62,58,55,50],'round':[50,57,62]}[name]
        for i,note in enumerate(notes):
            clip=tone(note,.55);start=round(i*.22*RATE);size=min(len(clip),len(result)-start);result[start:start+size]+=clip[:size]*.75
        return result
    raise ValueError(name)

def exertion(index,hurt=False):
    duration=.22 if hurt else .16;t=np.arange(round(RATE*duration))/RATE
    base=(166 if index>=10 else 104)+index*3;frequency=base*(1-.2*t/duration);phase=2*np.pi*np.cumsum(frequency)/RATE
    signal=np.zeros(len(t))
    for k in range(1,22):
        weight=(np.exp(-((k*base-520)/350)**2)+.55*np.exp(-((k*base-1350)/450)**2))/k
        signal+=np.sin(k*phase)*weight
    return (signal+.08*RNG.normal(0,1,len(t)))*np.sin(np.pi*t/duration)**1.2*.48

def build():
    save('menu_theme',music());save('battle_theme',music(True))
    for name in ['ui','step','land','fist','kick','rush','impact','blade','metal','guard','whip','fire','electric','poison','wind','win','lose','round']:save(name,effect(name))
    for i in range(14):save(f'exert_{i}',exertion(i));save(f'hurt_{i}',exertion(i,True))
    print('Created original menu/battle themes, material effects and 28 generic character exertions.')

if __name__=='__main__':build()
