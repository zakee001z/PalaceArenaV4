"""Battle-level partitions, nested learning curves, and separate policy trials."""
import csv,json,time
from pathlib import Path
import joblib,numpy as np
from ml_models import FEATURE_NAMES,MODEL_NAMES,SCHEMA,build_model,evaluate,UntrainedPolicy

def train(root,progress=print,source='simulation'):
    root=Path(root);started=time.time()
    if source=='simulation':
        from simulate import generate
        if not (root/'sim_data/dataset.npz').exists():generate(root,progress)
        data=np.load(root/'sim_data/dataset.npz');status=json.loads((root/'sim_data/status.json').read_text())
        if status.get('schema')!=SCHEMA:raise ValueError('Combat rules changed. Regenerate the simulated dataset before training.')
        X,y,ids,parts=[data[k] for k in ['X','y','battle_ids','partitions']]
        if list(data['feature_names'])!=FEATURE_NAMES:raise ValueError('Regenerate data for this combat version.')
    elif source=='player':
        from records import export,summary,training_ready
        status=summary(root/'player_data')
        if not training_ready(status):raise ValueError('Finish 30 player matches with all three split groups populated first.')
        export(root/'player_data')
        with (root/'player_data/user_dataset.csv').open(newline='',encoding='utf-8') as f:rows=list(csv.DictReader(f))
        X=np.array([[float(r[n]) for n in FEATURE_NAMES] for r in rows]);y=np.array([int(r['exchange_success']) for r in rows]);ids=np.array([r['battle_id'] for r in rows]);parts=np.array([r['partition'] for r in rows])
    else:raise ValueError('Unknown source')
    masks={p:parts==p for p in ['train','validation','test']};groups={p:set(ids[m]) for p,m in masks.items()}
    assert not(groups['train']&groups['test'] or groups['train']&groups['validation'] or groups['test']&groups['validation'])
    for p,m in masks.items():
        if len(set(y[m]))!=2:raise ValueError('Need both outcome classes in '+p)
    report={'schema':SCHEMA,'source':source,'dataset':status,'models':{},'learning_curves':{},'label':'successful observed exchange over 0.8 seconds, with safe defense / approach labels','feature_names':FEATURE_NAMES}
    train_ids=sorted(groups['train']);np.random.default_rng(42).shuffle(train_ids);models={}
    for name in ['Baseline']+MODEL_NAMES:
        progress('Training '+name);curve=[]
        sizes=sorted(set([min(len(train_ids),s) for s in [8,16,32,64,128,256,512,768,1024]]+[len(train_ids)]))
        for size in sizes:
            selected=train_ids[:size];m=masks['train']&np.isin(ids,selected)
            if len(set(y[m]))<2:continue
            model=build_model(name);model.fit(X[m],y[m]);curve.append({'battles':len(selected),'rows':int(m.sum()),'train':evaluate(model,X[m],y[m]),'validation':evaluate(model,X[masks['validation']],y[masks['validation']])})
        models[name]=model;report['learning_curves'][name]=curve
        report['models'][name]={p:evaluate(model,X[m],y[m]) for p,m in masks.items()}
    best=min(MODEL_NAMES,key=lambda n:report['models'][n]['validation']['log_loss']);report['selected_model']=best
    report['untrained']={'training_matches':0,'description':'No fitted classifier. Predicts success probability 0.5 for every action and breaks feasible-action ties randomly. Classification ties use the same >=0.5 rule as every model.','metrics':{p:evaluate(UntrainedPolicy(),X[m],y[m]) for p,m in masks.items()}}
    report['curve_note']='Fresh fits on nested whole-match subsets, starting at eight matches. Flat portions and decreases are retained. This is offline sample-size learning, not in-match reinforcement learning.'
    progress('Measuring difficulty in separate seeded policy trials')
    from simulate import match
    trials={}
    for name in ['Untrained']+MODEL_NAMES:
        wins=losses=draws=0;details=[]
        for i in range(392):
            fighter=(i//2)//14;enemy=(i//2)%14;side=i%2
            model=UntrainedPolicy(700000+i) if name=='Untrained' else models[name]
            pair=(fighter,enemy) if side==0 else (enemy,fighter);controls=(model,'rules') if side==0 else ('rules',model)
            arena,_=match(*pair,900000+i,controls);result=.5 if arena.winner is None else int(arena.winner==side)
            wins+=result==1;losses+=result==0;draws+=result==.5;details.append({'fighter':fighter,'enemy':enemy,'side':side,'score':result})
        trials[name]={'wins':wins,'losses':losses,'draws':draws,'matches':392,'score':(wins+.5*draws)/392,'details':details}
        progress(f'{name}: {wins} wins / {draws} draws / {losses} losses')
    ranking=sorted(MODEL_NAMES,key=lambda n:(trials[n]['score'],-report['models'][n]['validation']['log_loss']))
    difficulties=dict(zip(['Easy','Medium','Hard'],ranking));report['policy_trials']=trials;report['difficulties']=difficulties
    report['difficulty_note']='Provisional: 392 shared seeded matches per policy vs Rules, covering every fighter pairing on both sides. The Untrained policy has zero fitted parameters and the same reach filter and reaction interval. Only the three fitted models receive difficulty ranks. Small differences may be noise. Prediction accuracy is not fighting win rate.'
    report['training_seconds']=round(time.time()-started,1)
    report['feature_importance']={n:sorted(zip(FEATURE_NAMES,map(float,models[n].feature_importances_)),key=lambda x:-x[1]) for n in MODEL_NAMES}
    out=root/('sim_models' if source=='simulation' else 'player_models');out.mkdir(exist_ok=True)
    bundle={'schema':SCHEMA,'feature_names':FEATURE_NAMES,'models':{n:models[n] for n in MODEL_NAMES},'model':models[best],'selected_model':best,'difficulties':difficulties,'battles':status['completed'],'source':source}
    joblib.dump(bundle,out/'model.tmp');(out/'model.tmp').replace(out/'model.joblib')
    (out/'report.tmp').write_text(json.dumps(report,indent=2),encoding='utf-8');(out/'report.tmp').replace(out/'report.json')
    with (out/'learning_curves.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['model','training_battles','training_rows','split','accuracy','log_loss','roc_auc','precision','recall','f1'])
        for n,curve in report['learning_curves'].items():
            for point in curve:
                for p in ['train','validation']:w.writerow([n,point['battles'],point['rows'],p]+[point[p][k] for k in ['accuracy','log_loss','roc_auc','precision','recall','f1']])
    progress('Training complete');return report
