"""Run: python -m unittest -v test_project. No player records are altered."""
import json,random,tempfile,unittest
from pathlib import Path
import numpy as np
from engine import Arena,MOVES,move_stats
from inputs import CommandBuffer,COMBOS
from roster import ROSTER
from ml_models import FEATURE_NAMES,extract_features,load_model_bundle,fast_probability
from records import Recorder,export,summary,partition
ROOT=Path(__file__).parent

class CombatTests(unittest.TestCase):
    def test_every_fighter_has_eight_named_attack_profiles(self):
        for i,r in enumerate(ROSTER):
            f=Arena(i,0).fighters[0];self.assertEqual(set(r['moves']),set(MOVES));self.assertEqual(len(set(r['moves'].values())),8)
            for m in MOVES:
                start,active,recovery,reach,power,cost,level=move_stats(f,m)
                self.assertGreater(min(start,active,recovery,reach,power),0);self.assertLessEqual(cost,100)
    def test_each_attack_can_connect(self):
        for i in range(14):
            for move in MOVES:
                a=Arena(i,(i+1)%14);f,b=a.fighters;f.x=650;b.x=760;f.energy=100
                self.assertTrue(a.command(0,move))
                for _ in range(180):a.step(1/120)
                self.assertLess(b.hp,b.stats[2],(i,move))
    def test_high_attack_misses_crouch_but_sweep_hits(self):
        a=Arena();f,b=a.fighters;b.crouching=True
        self.assertIsNone(a.hit(0,20,'high',f.x));self.assertIsNotNone(a.hit(0,20,'low',f.x))
    def test_low_guard(self):
        a=Arena();f,b=a.fighters;b.guarding=True;b.crouching=True;b.facing=-1
        event=a.hit(0,20,'low',f.x);self.assertTrue(event['blocked']);self.assertLess(event['damage'],20)
    def test_standing_guard_loses_to_sweep(self):
        a=Arena();f,b=a.fighters;b.guarding=True;b.facing=-1
        self.assertFalse(a.hit(0,20,'low',f.x)['blocked'])
    def test_poison_and_no_negative_health(self):
        a=Arena(2,0);f,b=a.fighters;a.hit(0,1,'mid',f.x,move=6);hp=b.hp
        for _ in range(80):a.step(1/30)
        self.assertLess(b.hp,hp);self.assertGreaterEqual(b.hp,0)
    def test_energy_gate_and_bounds(self):
        a=Arena();f=a.fighters[0];f.energy=0;self.assertFalse(a.command(0,3));a.command(0,10)
        for _ in range(500):a.step(1/30)
        self.assertGreaterEqual(f.x,85);self.assertLessEqual(f.x,1515);self.assertLessEqual(f.energy,100)
    def test_combo_scaling_resets_after_window(self):
        a=Arena();f,b=a.fighters;f.combo_count=5;f.combo_until=1;a.time=2
        self.assertEqual(a.hit(0,20,'mid',f.x)['damage'],20)
        self.assertLess(a.hit(0,20,'mid',f.x)['damage'],20)
    def test_signature_commands(self):
        for i,r in enumerate(ROSTER):
            buffer=CommandBuffer(i)
            for j,key in enumerate(r['chain']):action=buffer.action(key,j*.12)
            self.assertEqual(action,6)
    def test_common_skill_sequence_and_held_chord_for_every_fighter(self):
        for i in range(14):
            b=CommandBuffer(i);b.add('D',0);b.add('F',.1);self.assertEqual(b.action('J',.2),3)
            # Holding directions longer than the history window still works.
            b=CommandBuffer(i);b.add('D',0);b.add('F',.1);self.assertEqual(b.action('J',3,True,held=['D','F']),3)
    def test_untrained_policy_has_no_fitted_tree(self):
        from ml_models import UntrainedPolicy,score_actions,choose_action,feasible_actions
        a,b=Arena().fighters;a.x=500;b.x=630;a.energy=100;m=UntrainedPolicy(7)
        self.assertFalse(hasattr(m,'tree_'));self.assertFalse(hasattr(m,'estimators_'))
        self.assertEqual(set(score_actions(m,a,b).values()),{.5})
        actions={choose_action(m,a,b) for _ in range(80)};self.assertGreater(len(actions),2);self.assertTrue(actions<=set(feasible_actions(a,b)))
    def test_features_match_names_and_one_hot(self):
        a,b=Arena(3,13).fighters;row=extract_features(a,b,6);self.assertEqual(len(row),len(FEATURE_NAMES));self.assertEqual(sum(row[-13:]),1)
    def test_recorder_sources_and_draws(self):
        with tempfile.TemporaryDirectory() as folder:
            a,b=Arena().fighters;r=Recorder('Rules',folder);r.action('human',a,b,0);r.finish('human');r.finish('human')
            d=Recorder('Rules',folder);d.action('human',a,b,0);d.finish('draw');export(folder)
            self.assertEqual(summary(folder)['completed'],2)
            rows=(Path(folder)/'battles.jsonl').read_text().splitlines();self.assertEqual(len(rows),2);self.assertEqual(json.loads(rows[0])['source'],'interactive_user_battle')
    def test_split_stable(self):self.assertEqual(partition('fixed'),partition('fixed'))
    def test_delayed_labels_separate_future_from_features(self):
        from labels import snapshot,outcome
        a,b=Arena().fighters;features=extract_features(a,b,0);before=snapshot(a,b,0,0);b.hp-=20
        self.assertEqual(outcome(before,a,b,.8)['exchange_success'],1);self.assertEqual(features[1],1)
        self.assertNotIn('damage_dealt',FEATURE_NAMES);self.assertNotIn('exchange_success',FEATURE_NAMES)
    def test_success_definition_defense_and_safe_approach(self):
        from labels import snapshot,outcome
        from engine import Attack
        a,b=Arena().fighters;b.x=a.x+200;b.attack=Attack(0,-1)
        before=snapshot(a,b,2,0);a.hp-=3;self.assertEqual(outcome(before,a,b,.8)['exchange_success'],1)
        a.hp-=1;self.assertEqual(outcome(before,a,b,.8)['exchange_success'],0)
        a,b=Arena().fighters;before=snapshot(a,b,9,0);a.x+=80
        self.assertEqual(outcome(before,a,b,.8)['exchange_success'],1);a.x-=1;self.assertEqual(outcome(before,a,b,.8)['exchange_success'],0)
    def test_equal_damage_is_not_attack_success(self):
        from labels import snapshot,outcome
        a,b=Arena().fighters;before=snapshot(a,b,0,0);a.hp-=10;b.hp-=10
        self.assertEqual(outcome(before,a,b,.8)['exchange_success'],0)
    def test_fast_prediction_matches_sklearn(self):
        bundle=load_model_bundle();self.assertIsNotNone(bundle);a,b=Arena(3,13).fighters
        X=np.asarray([extract_features(a,b,m) for m in MOVES],dtype=np.float32)
        for model in bundle['models'].values():np.testing.assert_allclose(fast_probability(model,X),model.predict_proba(X)[:,1],atol=1e-12)
    def test_dataset_has_no_battle_leakage(self):
        d=np.load(ROOT/'sim_data/dataset.npz');parts=d['partitions'];ids=d['battle_ids'];sets=[set(ids[parts==p]) for p in ['train','validation','test']]
        self.assertFalse(sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2]);self.assertEqual(d['X'].shape[1],len(FEATURE_NAMES))
        status=json.loads((ROOT/'sim_data/status.json').read_text());self.assertEqual(len(status['coverage']),196)
        for r in status['coverage']:self.assertEqual([r[p] for p in ['train','validation','test']],[6,2,2])
        matches=json.loads((ROOT/'sim_data/matches.json').read_text())
        for part in ['train','validation','test']:
            self.assertEqual(len({tuple(m['policies']) for m in matches if m['partition']==part}),5)

if __name__=='__main__':unittest.main()
