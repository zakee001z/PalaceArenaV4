"""Append-only records of actual user battles. No simulated training rows."""
import csv, hashlib, json, os, uuid
from datetime import datetime, timezone
from pathlib import Path
from ml_models import FEATURE_NAMES, extract_features,SCHEMA
from labels import WINDOW,snapshot,outcome
from combo_rules import COMBAT_VERSION
ROOT=Path(__file__).parent

def partition(key):
    bucket=int(hashlib.sha256(key.encode()).hexdigest()[:8],16)%10
    return 'test' if bucket<2 else 'validation' if bucket<4 else 'train'

class Recorder:
    def __init__(self,mode,root=None,arena='Rooftop Dojo',model_source=None,model_name=None):
        self.root=Path(root) if root else ROOT/'player_data'
        self.id=uuid.uuid4().hex;self.mode=mode;self.rows=[];self.saved=False;self.pending=[];self.now=0
        self.arena=arena
        self.model_source=model_source;self.model_name=model_name
    def action(self,actor,a,b,action,features=None,seconds=0):
        row={'actor':actor,'species':a.species,'opponent_species':b.species,'action':action,'seconds':round(seconds,3),'features':extract_features(a,b,action) if features is None else features}
        self.rows.append(row);self.pending.append((row,snapshot(a,b,action,seconds),a,b))
    def observe(self,now,finish=False):
        self.now=now
        for item in self.pending[:]:
            row,before,a,b=item
            if finish or now-before['at']>=WINDOW:row.update(outcome(before,a,b,now));self.pending.remove(item)
    def finish(self,winner):
        if self.saved:return
        self.observe(self.now,finish=True)
        record={'schema':SCHEMA,'combat_version':COMBAT_VERSION,'battle_id':self.id,'partition':partition(self.id),
                'timestamp_utc':datetime.now(timezone.utc).isoformat(),'mode':self.mode,
                'winner':winner,'arena':self.arena,'source':'interactive_user_battle','model_source':self.model_source,'model_name':self.model_name,'turns':self.rows}
        self.root.mkdir(parents=True,exist_ok=True)
        with (self.root/'battles.jsonl').open('a',encoding='utf-8') as f:
            f.write(json.dumps(record)+'\n');f.flush();os.fsync(f.fileno())
        self.saved=True;export(self.root)

def battles(root=None):
    path=(Path(root) if root else ROOT/'player_data')/'battles.jsonl'
    if not path.exists():return []
    rows=[]
    for line in path.read_text(encoding='utf-8').splitlines():
        try:
            row=json.loads(line)
            if row.get('schema')==SCHEMA:rows.append(row)
        except json.JSONDecodeError:pass
    return rows

def export(root=None):
    root=Path(root) if root else ROOT/'player_data';rows=battles(root)
    root.mkdir(parents=True,exist_ok=True)
    with (root/'user_dataset.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(['battle_id','partition','actor','species','opponent_species','arena','seconds']+FEATURE_NAMES+['match_win','exchange_success'])
        for battle in rows:
            if battle['winner'] not in ['human','opponent','draw']:continue
            for turn in battle['turns']:
                writer.writerow([battle['battle_id'],battle['partition'],turn['actor'],turn['species'],turn['opponent_species'],battle.get('arena','Rooftop Dojo'),turn.get('seconds','')]+turn['features']+[-1 if battle['winner']=='draw' else int(turn['actor']==battle['winner']),turn['exchange_success']])
    return rows

def summary(root=None):
    done=[r for r in battles(root) if r['winner'] in ['human','opponent','draw']]
    return {'completed':len(done),'human_wins':sum(r['winner']=='human' for r in done),
            'rows':sum(len(r['turns']) for r in done),
            'splits':{p:sum(r['partition']==p for r in done) for p in ['train','validation','test']}}

def training_ready(status):
    """The 30-match starting gate, with all three existing partitions populated.

    Do not require exact ratios or reshuffle matches to force a minimum count.
    The trainer separately checks that each partition has both outcome classes.
    """
    return status['completed']>=30 and all(status['splits'].get(part,0)>0 for part in ['train','validation','test'])


