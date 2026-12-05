"""Supervised ML independent of graphics; no neural networks or reinforcement learning."""
from pathlib import Path
import sys
import random
sys.path.insert(0,str(Path(__file__).parent/'vendor'))
import joblib,numpy as np
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score,log_loss,roc_auc_score,precision_score,recall_score,f1_score,confusion_matrix
from engine import ACTIONS,TYPES,MOVES,legal,move_stats,COMBAT_VERSION
ROOT=Path(__file__).parent
SCHEMA='royal-combat-v4-'+COMBAT_VERSION
FEATURE_NAMES=['own_hp','enemy_hp','own_power','own_armor','enemy_power','enemy_armor','own_energy','enemy_energy','distance','own_height','enemy_height','own_block','enemy_block','own_crouch','enemy_crouch','enemy_attacking','own_stun','enemy_stun','reach','damage_multiplier','startup','recovery','energy_cost','range_gap']+['own_'+s for s in TYPES]+['enemy_'+s for s in TYPES]+['action_'+s for s in ACTIONS]
MODEL_NAMES=['Small Tree','Decision Tree','Random Forest']

class UntrainedPolicy:
    """Zero training data: neutral 0.5 predictions, random feasible action ties.

    This is a no-data comparison policy, not a fitted DecisionTreeClassifier.
    A scikit-learn tree cannot predict until it has been fitted.
    """
    untrained=True
    classes_=np.array([0,1])
    def __init__(self,seed=42):self.rng=random.Random(seed)
    def predict_proba(self,X):return np.full((len(X),2),.5)

def extract_features(a,b,action):
    d=abs(a.x-b.x);s=move_stats(a,action) if action in MOVES else (0,0,0,0,0,0,'none')
    return [a.fraction,b.fraction,a.stats[3],a.stats[4],b.stats[3],b.stats[4],a.energy/100,b.energy/100,d/1600,a.y/300,b.y/300,int(a.guarding),int(b.guarding),int(a.crouching),int(b.crouching),int(b.attack is not None),a.stun,b.stun,s[3]/1600,s[4],s[0],s[2],s[5]/100,(d-s[3])/1600]+[int(a.stats[1]==s) for s in TYPES]+[int(b.stats[1]==s) for s in TYPES]+[int(action==i) for i in range(len(ACTIONS))]

def build_model(name):
    if name=='Baseline':return DummyClassifier(strategy='prior')
    if name=='Small Tree':return DecisionTreeClassifier(max_depth=2,min_samples_leaf=60,random_state=42)
    if name=='Decision Tree':return DecisionTreeClassifier(max_depth=6,min_samples_leaf=30,random_state=42)
    if name=='Random Forest':return RandomForestClassifier(n_estimators=40,max_depth=8,min_samples_leaf=20,max_features=.7,n_jobs=-1,random_state=42)
    raise ValueError(name)

def fast_probability(model,X):
    """Identical fitted tree probabilities without sklearn's per-call overhead."""
    if getattr(model,'untrained',False):return np.full(len(X),.5)
    X=np.asarray(X,dtype=np.float32);values=[]
    for estimator in getattr(model,'estimators_',[model]):
        t=estimator.tree_;node=np.zeros(len(X),dtype=np.intp);active=t.children_left[node]!=-1
        while active.any():
            ids=np.flatnonzero(active);n=node[ids]
            node[ids]=np.where(X[ids,t.feature[n]]<=t.threshold[n],t.children_left[n],t.children_right[n]);active=t.children_left[node]!=-1
        v=t.value[node,0];values.append(v[:,1]/v.sum(axis=1))
    return np.mean(values,axis=0)

def score_actions(model,a,b):
    """Probability of a successful short exchange for each legal candidate."""
    actions=legal(a)
    return dict(zip(actions,map(float,fast_probability(model,[extract_features(a,b,m) for m in actions])))) if actions else {}

def feasible_actions(a,b):
    """Shared programmed movement/reach filter; only candidate scoring is learned."""
    actions=legal(a);distance=abs(a.x-b.x)
    melee=[m for m in actions if m in MOVES and move_stats(a,m)[6]!='projectile' and distance<=move_stats(a,m)[3]+(65 if m==8 else 0)]
    ranged=[m for m in actions if m in MOVES and move_stats(a,m)[6]=='projectile' and distance<950]
    if not melee:return ranged+[9] if ranged else ([9] if 9 in actions else actions)
    return melee+ranged+([2,11] if b.attack else [])

def choose_action(model,a,b,estimates=None):
    scores=score_actions(model,a,b) if estimates is None else estimates
    choices=[m for m in feasible_actions(a,b) if m in scores]
    if getattr(model,'untrained',False):return model.rng.choice(choices) if choices else None
    return max(choices,key=lambda m:scores[m]) if choices else None

def evaluate(model,X,y):
    p=model.predict_proba(X)[:,list(model.classes_).index(1)];pred=p>=.5
    return {'accuracy':float(accuracy_score(y,pred)),'log_loss':float(log_loss(y,p,labels=[0,1])),'roc_auc':float(roc_auc_score(y,p)) if len(set(y))>1 else None,'precision':float(precision_score(y,pred,zero_division=0)),'recall':float(recall_score(y,pred,zero_division=0)),'f1':float(f1_score(y,pred,zero_division=0)),'confusion_matrix':confusion_matrix(y,pred,labels=[0,1]).tolist()}

def load_model_bundle(path=None):
    path=Path(path) if path else ROOT/'sim_models/model.joblib'
    if not path.exists():return None
    b=joblib.load(path)
    return b if b.get('schema')==SCHEMA and b.get('feature_names')==FEATURE_NAMES else None

def train_models(root=None,progress=print,source='simulation'):
    from training import train
    return train(Path(root) if root else ROOT,progress,source)

if __name__=='__main__':train_models()
