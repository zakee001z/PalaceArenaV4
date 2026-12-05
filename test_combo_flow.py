"""Actual contact/cancel/juggle behaviour, independent of rendering and ML."""
import unittest
from engine import Arena,can_start,cancel_open,attack_timing
from combo_rules import MAX_JUGGLE_HITS

class ComboFlowTests(unittest.TestCase):
    def close_arena(self,left=0):
        arena=Arena(left,1);a,b=arena.fighters;a.x=600;b.x=720;a.energy=100;b.energy=100
        return arena
    def until_hits(self,arena,count):
        for _ in range(360):
            arena.step(1/120)
            if len([e for e in arena.events if not e['blocked']])>=count:return
        self.fail('Expected contact did not occur')
    def test_light_heavy_launcher_rush_is_a_true_four_hit_combo(self):
        arena=self.close_arena();a,b=arena.fighters;self.assertTrue(arena.command(0,0));self.until_hits(arena,1)
        self.assertTrue(cancel_open(a));self.assertTrue(arena.command(0,1));self.assertEqual(a.attack.cancelled_from,0)
        self.until_hits(arena,2);self.assertEqual(a.combo_count,2)
        self.assertTrue(arena.command(0,7));self.until_hits(arena,3);self.assertTrue(b.juggle_active);self.assertGreater(b.y,0)
        self.assertTrue(arena.command(0,8));self.until_hits(arena,4);self.assertEqual(a.combo_count,4)
        self.assertFalse(cancel_open(a));self.assertEqual(a.chain_depth,3)
    def test_no_cancel_on_whiff_or_block(self):
        arena=self.close_arena();a,b=arena.fighters;b.x=1100;arena.command(0,0)
        for _ in range(22):arena.step(1/120)
        self.assertFalse(can_start(a,1));self.assertFalse(cancel_open(a))
        arena=self.close_arena();a,b=arena.fighters;arena.command(1,2);arena.command(0,0)
        for _ in range(22):arena.step(1/120)
        self.assertTrue(arena.events[0]['blocked']);self.assertFalse(can_start(a,1));self.assertEqual(a.combo_count,0)
    def test_signature_has_three_real_hits_and_not_three_full_damage_hits(self):
        arena=self.close_arena();a,b=arena.fighters;arena.command(0,6)
        for _ in range(100):arena.step(1/120)
        hits=[e for e in arena.events if not e['blocked']]
        self.assertEqual(len(hits),3);self.assertEqual([e['combo'] for e in hits],[1,2,3]);self.assertLess(sum(e['damage'] for e in hits),35)
        self.assertTrue(hits[-1]['finisher'])
    def test_recovered_defender_resets_hit_count(self):
        arena=self.close_arena();a,b=arena.fighters;arena.hit(0,10,'mid',a.x,move=0)
        for _ in range(30):arena.step(1/120)
        self.assertEqual(b.stun,0);arena.hit(0,10,'mid',a.x,move=0);self.assertEqual(a.combo_count,1)
    def test_air_juggle_limit_rejects_more_contacts(self):
        arena=self.close_arena();a,b=arena.fighters;arena.hit(0,10,'upper',a.x,move=7)
        b.y=120
        for _ in range(MAX_JUGGLE_HITS):self.assertIsNotNone(arena.hit(0,2,'mid',a.x,move=0))
        hp=b.hp;self.assertIsNone(arena.hit(0,2,'mid',a.x,move=0));self.assertEqual(b.hp,hp)
    def test_launcher_removes_crouch_hurtbox(self):
        arena=self.close_arena();a,b=arena.fighters;b.crouching=True
        arena.hit(0,10,'upper',a.x,move=7);self.assertFalse(b.crouching)
        self.assertIsNotNone(arena.hit(0,5,'high',a.x,move=0))

if __name__=='__main__':unittest.main()
