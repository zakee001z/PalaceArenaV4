"""Regression checks for full poses, visible reach, and punishable commitment."""
import os,sys,tempfile,unittest
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'vendor'))
import pygame
from engine import Arena,Attack,MOVES,move_stats,attack_timing,attack_pose,contact_reach,can_start
from game import Game
from sprite_loader import read_atlas
from roster import ROSTER

class TimingTests(unittest.TestCase):
    def test_no_damage_during_startup_and_no_defense_during_recovery(self):
        for species in range(14):
            arena=Arena(species,0);a,b=arena.fighters;a.x=600;b.x=710
            arena.command(0,1);start,active,recovery=attack_timing(a,a.attack)
            while arena.time+1/120<start:arena.step(1/120)
            self.assertFalse(arena.events);self.assertFalse(arena.command(0,2));self.assertFalse(can_start(a,0))
            a.attack.elapsed=start+active+.02
            self.assertFalse(arena.command(0,2));self.assertFalse(can_start(a,0))
    def test_whiff_can_be_punished_and_damage_matches_event(self):
        arena=Arena(0,1);a,b=arena.fighters;a.x=500;b.x=1000
        arena.command(1,1);start,active,recovery=attack_timing(b,b.attack)
        while arena.time<start+active+.01:arena.step(1/120)
        b.x=650;hp=b.hp;arena.command(0,0)
        for _ in range(30):
            arena.step(1/120)
            if arena.events:break
        self.assertTrue(arena.events[0]['punish']);self.assertEqual(hp-b.hp,arena.events[0]['damage'])
    def test_blocked_heavy_has_a_real_retaliation_window(self):
        arena=Arena(0,1);a,b=arena.fighters;a.x=600;b.x=730
        arena.command(1,2);arena.command(0,1)
        for _ in range(120):
            arena.step(1/120)
            if arena.events:break
        self.assertTrue(arena.events[0]['blocked'])
        while b.stun>0:arena.step(1/120)
        self.assertTrue(arena.command(1,0))
        for _ in range(50):
            arena.step(1/120)
            if len(arena.events)>1:break
        self.assertTrue(arena.events[1]['punish']);self.assertEqual(arena.events[1]['side'],1)

class ArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.temp=tempfile.TemporaryDirectory();cls.g=Game(headless=True,data_root=cls.temp.name)
    @classmethod
    def tearDownClass(cls):pygame.quit();cls.temp.cleanup()
    def test_brute_walk_retains_pixels_past_the_old_cell_edge(self):
        path=ROOT/'assets/motion_tarek_v2.png';sheet=pygame.image.load(path)
        pieces=pygame.mask.from_surface(sheet,80).connected_components(250)
        first=max((c for c in pieces if c.get_bounding_rects()[0].centerx<sheet.get_width()/8 and c.get_bounding_rects()[0].centery<sheet.get_height()/6),key=lambda c:c.count())
        bounds=first.get_bounding_rects()[0]
        self.assertGreater(bounds.bottom,sheet.get_height()//6)
        self.assertGreaterEqual(read_atlas(str(path),6)[0].get_bounding_rect(min_alpha=80).height,bounds.height)
    def test_walk_back_guard_and_full_body_fall_stay_on_floor(self):
        g=self.g
        for i in range(14):
            g.art.load(i);g.art.trim({i});a,b=Arena(i,0).fighters;a.x=350;a.guarding=True
            for facing in [1,-1]:
                a.facing=facing;a.vx=-200*facing
                for j in range(8):
                    a.animation_time=j/12;self.assertEqual(g.art.pose(a,b,10)[1],(7-j)%8)
                    canvas=pygame.Surface((700,900),pygame.SRCALPHA);g.art.draw(canvas,a,b,10)
                    # Ignore the deliberate dark floor shadow.
                    rgb=pygame.surfarray.array3d(canvas)
                    self.assertFalse((rgb[:,741:].sum(axis=2)>70).any())
                for t in [0,.3,.7,1.,1.4,2.]:
                    self.assertLess(g.art.pose(a,b,10,'lose',t)[1],40)
                    canvas=pygame.Surface((700,900),pygame.SRCALPHA);g.art.draw(canvas,a,b,10,740,'lose',t)
                    rgb=pygame.surfarray.array3d(canvas);self.assertFalse((rgb[:,741:].sum(axis=2)>70).any())
    def test_visible_strike_endpoint_matches_collision_range(self):
        g=self.g
        for i in range(14):
            g.art.load(i);g.art.trim({i});a,b=Arena(i,0).fighters
            for move in MOVES:
                if move_stats(a,move)[6]=='projectile':continue
                a.attack=Attack(move,1);start,active,_=attack_timing(a,a.attack)
                for phase in [.05,.45,.8]:
                    a.attack.elapsed=start+active*phase;frame=attack_pose(a,a.attack)
                    frames,pivot,_=g.art.cache[i]['combat'];tile=g.art.strike_tile(a,frame,frames[frame],pivot)
                    visible=tile.get_bounding_rect(min_alpha=1).right-pivot+35
                    self.assertAlmostEqual(visible,contact_reach(a,a.attack),delta=2,msg=str((i,move,frame)))
    def test_intro_has_one_play_button_and_selection_renders(self):
        g=self.g;g.buttons=[];g.home();self.assertEqual(len(g.buttons),1)
        g.buttons[0][1]();self.assertEqual(g.page,'select');g.buttons=[];g.select();self.assertGreater(len(g.buttons),25)
        self.assertTrue(all(name not in [r['name'] for r in ROSTER] for name in ['RM','JIN','JUNG KOOK','LISA']))

if __name__=='__main__':unittest.main()
