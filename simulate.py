"""Reproducible full matches using exactly the playable engine, without rendering."""
import csv,json,random,time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent/'vendor'))
import numpy as np
from engine import Arena,MOVES,legal,move_stats
from roster import ROSTER
from ml_models import FEATURE_NAMES,extract_features,feasible_actions,choose_action,SCHEMA
from labels import WINDOW,snapshot,outcome
ROOT=Path(__file__).parent

def policy(arena,side,rng,kind='explorer'):
    a,b=arena.fighters[side],arena.fighters[1-side];actions=legal(a)
    if not actions:return None
    distance=abs(a.x-b.x)
    if kind=='random':return rng.choice(actions)
    if kind=='explorer' and rng.random()<.25:return rng.choice(actions)
    if b.attack and distance<300 and rng.random()<.4:return 2 if b.attack.move!=5 else 12
    options=feasible_actions(a,b)
    if kind=='rules':
        attacks=[m for m in options if m in MOVES]
        if attacks:return max(attacks,key=lambda m:(move_stats(a,m)[4]/sum(move_stats(a,m)[:3]))*(.3 if b.crouching and move_stats(a,m)[6]=='high' else 1))
    return rng.choice(options) if options else rng.choice(actions)

def match(left,right,seed,controllers=('explorer','explorer'),record=False):
    rng=random.Random(seed);arena=Arena(left,right);rows=[];pending=[];next_action=0.;next_record=[0.,0.]
    while not arena.finished:
        if arena.time>=next_action:
            next_action+=.24
            for side,controller in enumerate(controllers):
                a,b=arena.fighters[side],arena.fighters[1-side]
                action=policy(arena,side,rng,controller) if isinstance(controller,str) else choose_action(controller,a,b)
                if action is not None:
                    features=extract_features(a,b,action) if record and arena.time>=next_record[side] else None
                    if arena.command(side,action) and features is not None:
                        row={'side':side,'action':action,'features':features,'before':snapshot(a,b,action,arena.time)}
                        rows.append(row);pending.append(row);next_record[side]=arena.time+1.0
        arena.step(1/30)
        for row in pending[:]:
            if arena.finished or arena.time-row['before']['at']>=WINDOW:
                side=row['side'];row.update(outcome(row['before'],arena.fighters[side],arena.fighters[1-side],arena.time));pending.remove(row)
    return arena,rows

def generate(root=ROOT,progress=print):
    folder=Path(root)/'sim_data';folder.mkdir(exist_ok=True,parents=True)
    X=[];y=[];ids=[];parts=[];actors=[];actions=[];wins=[];observations=[];matches=[];coverage=[];started=time.time()
    policies=[('explorer','explorer'),('rules','explorer'),('explorer','rules'),('random','explorer'),('explorer','random')]
    for left in range(len(ROSTER)):
        for right in range(len(ROSTER)):
            counts={'train':0,'validation':0,'test':0}
            # Stable random partition within each pairing, independent of policy kind.
            assignments=['train']*6+['validation']*2+['test']*2
            random.Random(43000+left*101+right).shuffle(assignments)
            for repetition in range(10):
                part=assignments[repetition]
                seed=3401021+left*10000+right*100+repetition;mid=f'sim-{left:02}-{right:02}-{repetition}'
                arena,rows=match(left,right,seed,policies[repetition%5],True)
                matches.append({'id':mid,'left':left,'right':right,'seed':seed,'partition':part,'winner':arena.winner,'seconds':round(arena.time,2),'policies':policies[repetition%5],'source':'simulation'})
                counts[part]+=1
                for row in rows:
                    side,action,features=row['side'],row['action'],row['features']
                    X.append(features);y.append(row['exchange_success']);ids.append(mid);parts.append(part);actors.append(side);actions.append(action);wins.append(-1 if arena.winner is None else int(side==arena.winner));observations.append([row[k] for k in ['damage_dealt','damage_received','observed_seconds']])
            coverage.append({'left':ROSTER[left]['name'],'right':ROSTER[right]['name'],**counts})
        progress(f'Simulated {(left+1)*140}/1960 complete matches')
    np.savez_compressed(folder/'dataset.npz',X=np.array(X,dtype=np.float32),y=np.array(y,dtype=np.int8),battle_ids=np.array(ids),partitions=np.array(parts),actors=np.array(actors,dtype=np.int8),actions=np.array(actions,dtype=np.int8),match_wins=np.array(wins,dtype=np.int8),observations=np.array(observations,dtype=np.float32),feature_names=np.array(FEATURE_NAMES))
    with (folder/'simulated_dataset.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['source','battle_id','partition','actor','species','opponent_species','action']+FEATURE_NAMES+['damage_dealt','damage_received','observed_seconds','match_win','exchange_success'])
        for mid,part,side,action,features,win,success,obs in zip(ids,parts,actors,actions,X,wins,y,observations):
            _,left,right,_=mid.split('-');pair=[int(left),int(right)]
            w.writerow(['simulation',mid,part,side,pair[side],pair[1-side],action]+[format(v,'.8g') for v in features]+obs+[win,success])
    (folder/'matches.json').write_text(json.dumps(matches),encoding='utf-8')
    with (folder/'matchup_coverage.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(coverage[0]));w.writeheader();w.writerows(coverage)
    status={'schema':SCHEMA,'source':'simulation','completed':len(matches),'rows':len(y),'splits':{p:sum(m['partition']==p for m in matches) for p in counts},'draws':sum(m['winner'] is None for m in matches),'generation_seconds':round(time.time()-started,1),'coverage':coverage}
    status['labelled_matches']=dict(status['splits'])
    status['target']='Successful exchange over the following 0.8 seconds, including safe defense / approach. Draw matches also supply exchange labels.'
    status['balance']=[]
    for i,r in enumerate(ROSTER):
        outcomes=[(.5 if m['winner'] is None else int(m['winner']==side)) for m in matches for side,key in enumerate(['left','right']) if m[key]==i]
        status['balance'].append({'fighter':r['name'],'appearances':len(outcomes),'wins':outcomes.count(1),'draws':outcomes.count(.5),'losses':outcomes.count(0),'score':sum(outcomes)/len(outcomes)})
    status['action_counts']={p:{str(m):sum(a==m and part==p for a,part in zip(actions,parts)) for m in range(13)} for p in counts}
    status['seed_note']='Oathbound3 seed bank starts at 3401021. Combat code was frozen before these new evaluation matches were generated.'
    (folder/'status.json').write_text(json.dumps(status,indent=2),encoding='utf-8');return status

if __name__=='__main__':generate()
