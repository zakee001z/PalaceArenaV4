"""Read-only evidence for explaining what the models learned."""
from pathlib import Path
import numpy as np
from ml_models import FEATURE_NAMES,UntrainedPolicy,load_model_bundle,evaluate
from roster import ROSTER
from records import battles
from ml_models import SCHEMA
import json
ROOT=Path(__file__).parent
_human_cache={}

def human_evidence(root=ROOT):
    root=Path(root);log=root/'player_data/battles.jsonl';model_path=root/'sim_models/model.joblib'
    key=(str(root),log.stat().st_mtime_ns if log.exists() else 0,model_path.stat().st_mtime_ns if model_path.exists() else 0)
    if _human_cache.get('key')==key:return _human_cache['result']
    matches=[r for r in battles(root/'player_data') if r['winner'] in ['human','opponent','draw']]
    turns=[t for r in matches for t in r['turns'] if 'exchange_success' in t and len(t['features'])==len(FEATURE_NAMES)]
    historical=0
    if log.exists():
        for line in log.read_text(encoding='utf-8').splitlines():
            try:
                row=json.loads(line)
                historical+=row.get('schema')!=SCHEMA and row.get('winner') in ['human','opponent','draw']
            except ValueError:pass
    result={'matches':len(matches),'historical_matches':historical,'rows':len(turns),'metrics':{},'opponents':[],'note':f'Current combat rules only. {historical} earlier-rule matches remain in the original log and are not mixed into this evaluation. Current records were never used to fit the simulated models. Decisions within each match are correlated; a few matches cannot establish human skill or fair difficulty.'}
    bundle=load_model_bundle(model_path)
    if turns and bundle:
        X=np.asarray([t['features'] for t in turns]);y=np.asarray([t['exchange_success'] for t in turns])
        result['metrics']={n:evaluate(m,X,y) for n,m in {'Untrained':UntrainedPolicy(),**bundle['models']}.items()}
    groups={}
    for r in matches:
        label=r.get('model_name') or r.get('mode','Unknown');source=r.get('model_source') or 'programmed'
        g=groups.setdefault((label,source),{'policy':label,'source':source,'matches':0,'human_wins':0,'opponent_wins':0,'draws':0})
        g['matches']+=1;g['human_wins']+=r['winner']=='human';g['opponent_wins']+=r['winner']=='opponent';g['draws']+=r['winner']=='draw'
    result['opponents']=list(groups.values());_human_cache.update(key=key,result=result);return result

def example(index=0,root=ROOT):
    root=Path(root);data=np.load(root/'sim_data/dataset.npz');ids=np.flatnonzero(data['partitions']=='test')
    if not len(ids):raise ValueError('No held-out examples are available.')
    k=int(ids[(index*137)%len(ids)]);row=data['X'][k];side=int(data['actors'][k]);action=int(data['actions'][k]);mid=str(data['battle_ids'][k])
    _,left,right,_=mid.split('-');pair=[int(left),int(right)];fighter=ROSTER[pair[side]];enemy=ROSTER[pair[1-side]]
    bundle=load_model_bundle(root/'sim_models/model.joblib')
    if not bundle:raise ValueError('Train the simulated models first.')
    models={'Untrained':UntrainedPolicy(),**bundle['models']};scores={name:float(m.predict_proba([row])[0,1]) for name,m in models.items()}
    tree=models['Small Tree'].tree_;node=0;path=[]
    while tree.children_left[node]!=-1:
        feature=int(tree.feature[node]);value=float(row[feature]);threshold=float(tree.threshold[node]);left_branch=value<=threshold
        path.append({'feature':FEATURE_NAMES[feature],'value':value,'threshold':threshold,'comparison':'<=' if left_branch else '>','branch':'left' if left_branch else 'right'})
        node=int(tree.children_left[node] if left_branch else tree.children_right[node])
    values=dict(zip(FEATURE_NAMES,map(float,row)))
    observed=dict(zip(['damage_dealt','damage_received','observed_seconds'],map(float,data['observations'][k]))) if 'observations' in data else {}
    return {'index':index,'battle_id':mid,'partition':'test','source':'simulation','fighter':fighter['name'],'opponent':enemy['name'],'action':fighter['moves'].get(action,['Light','Heavy','Guard','Skill','Low','Sweep','Signature','Riser','Rush','Advance','Retreat','Jump','Crouch'][action]),'actual_success':int(data['y'][k]),'observed':observed,'scores':scores,'small_tree_path':path,'state':{'own_health_percent':values['own_hp']*100,'enemy_health_percent':values['enemy_hp']*100,'distance_pixels':values['distance']*1600,'own_energy':values['own_energy']*100,'candidate_reach_pixels':values['reach']*1600,'enemy_attacking':bool(values['enemy_attacking'])},'note':'Every probability uses the recorded state BEFORE the action. Damage measurements and the success label are observed afterward, never used as inputs. This example is held out from simulated model fitting.'}
