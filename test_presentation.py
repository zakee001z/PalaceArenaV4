"""Audio and real input-to-animation regression checks, using SDL's dummy device."""
import os,sys,tempfile,wave,unittest,hashlib
from pathlib import Path
from collections import defaultdict
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'vendor'))
import pygame,numpy as np
from game import Game
from audio import AudioDirector
from engine import Attack,move_stats

class PresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.game=Game(headless=True,data_root=cls.temp.name)
    @classmethod
    def tearDownClass(cls):pygame.quit();cls.temp.cleanup()
    def test_audio_files_and_stereo_loops(self):
        for name in ['menu_theme','battle_theme','blade','fire','electric','whip','exert_3','hurt_11']:
            with wave.open(str(ROOT/'assets/audio'/(name+'.wav'))) as f:
                self.assertEqual(f.getnchannels(),2);samples=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2');self.assertGreater(np.max(np.abs(samples)),1000)
                self.assertLess(np.max(np.abs(samples)),32767)
                if name.endswith('theme'):self.assertGreater(f.getnframes()/f.getframerate(),20)
    def test_music_and_effects_mute_persist_separately(self):
        with tempfile.TemporaryDirectory() as temp:
            a=AudioDirector(ROOT/'assets/audio',Path(temp)/'settings.json');a.set_scene('menu');a.toggle('music')
            self.assertEqual(a.tracks['menu'].get_volume(),0);self.assertGreater(a.sounds['blade'].get_volume(),0)
            a.toggle('master');self.assertEqual(a.sounds['blade'].get_volume(),0)
            b=AudioDirector(ROOT/'assets/audio',Path(temp)/'settings.json');self.assertTrue(b.master_muted);self.assertFalse(b.music_enabled)
    def test_held_skill_runs_its_dedicated_animation_and_energy_gate(self):
        g=self.game;g.chosen=3;g.rival=0;g.mode='Untrained';g.start(True);a,b=g.fighters;a.energy=100
        keys=defaultdict(bool,{pygame.K_s:True,pygame.K_d:True});g.keyboard(pygame.K_j,keys,10)
        self.assertEqual(a.attack.move,3);self.assertEqual(g.art.pose(a,b,0)[0],'combat')
        self.assertTrue(40<=g.art.pose(a,b,0)[1]<=47)
        a.attack=None;a.energy=0;g.keyboard(pygame.K_j,keys,12);self.assertIsNone(a.attack);self.assertIn('NEED',g.input_name)
        a.facing=-1;a.energy=100;keys=defaultdict(bool,{pygame.K_s:True,pygame.K_a:True});g.keyboard(pygame.K_j,keys,14);self.assertEqual(a.attack.move,3)
    def test_ending_animates_without_advancing_training_simulation(self):
        g=self.game;g.chosen=3;g.rival=0;g.mode='Untrained';g.start(True);g.arena.finished=True;g.arena.winner=0;g.result='YOU WIN';g.result_time=0
        hashes=[];t=g.arena.time;health=[f.hp for f in g.fighters]
        for _ in range(3):
            g.update(.4);g.fight();hashes.append(hashlib.sha256(pygame.image.tobytes(g.screen,'RGB')).hexdigest())
        self.assertEqual(g.arena.time,t);self.assertEqual([f.hp for f in g.fighters],health);self.assertEqual(len(set(hashes)),3)
        self.assertEqual(g.art.pose(g.fighters[0],g.fighters[1],0,'win',0)[0],'motion')
        self.assertNotEqual(g.art.pose(g.fighters[0],g.fighters[1],0,'win',0),g.art.pose(g.fighters[0],g.fighters[1],0,'win',1))
    def test_movement_and_jump_use_weapon_motion_atlas(self):
        g=self.game;g.start(True);a,b=g.fighters;a.vx=250;a.attack=None;a.y=0;a.stun=0;a.guarding=False
        self.assertEqual(g.art.pose(a,b,10)[0],'motion');a.y=100;a.vy=200;self.assertEqual(g.art.pose(a,b,10)[0],'motion')
    def test_heavy_fighter_signature_survives_recovery_buffer(self):
        g=self.game;g.chosen=1;g.rival=0;g.mode='Untrained';g.start(False);keys=defaultdict(bool)
        g.keyboard(pygame.K_k,keys,0)
        for _ in range(6):g.update(1/60)
        g.keyboard(pygame.K_k,keys,.1)
        for _ in range(6):g.update(1/60)
        g.keyboard(pygame.K_j,keys,.2)
        self.assertEqual(g.pending[0],6)
        for _ in range(39):g.update(1/60)
        self.assertIsNotNone(g.fighters[0].attack);self.assertEqual(g.fighters[0].attack.move,6)
    def test_every_ending_frame_stays_above_the_visible_floor(self):
        from engine import Arena
        g=self.game;floor=740
        for species in range(14):
            g.art.load(species);g.art.trim({species});a,b=Arena(species,(species+1)%14).fighters;a.x=220
            for facing in [1,-1]:
                a.facing=facing
                for outcome in ['win','lose']:
                    for t in [(i+.05)/6 for i in range(8)]+[2.4,3.7]:
                        canvas=pygame.Surface((440,900),pygame.SRCALPHA);g.art.draw(canvas,a,b,30,floor,outcome,t)
                        rgb=pygame.surfarray.array3d(canvas);alpha=pygame.surfarray.array_alpha(canvas)
                        # The intentional dark floor shadow is excluded; fighter pixels are not.
                        visible=(rgb[:,floor+1:].sum(axis=2)>70)&(alpha[:,floor+1:]>0)
                        self.assertFalse(visible.any(),(species,outcome,facing,t))
    def test_hitstop_freezes_combat_but_queued_cancel_resumes(self):
        g=self.game;g.chosen=0;g.rival=1;g.mode='Untrained';g.start(False);g.ai_due=999
        a,b=g.fighters;a.x=600;b.x=720;a.energy=100;keys=defaultdict(bool);g.keyboard(pygame.K_j,keys,0)
        for _ in range(60):
            g.update(1/120)
            if g.arena.events:break
        self.assertGreater(g.hitstop,0);t=g.arena.time;g.keyboard(pygame.K_k,keys,.15);g.update(1/120);self.assertEqual(g.arena.time,t)
        for _ in range(90):
            g.update(1/120)
            if len(g.arena.events)>=2:break
        self.assertEqual(a.combo_count,2);self.assertIn('CANCEL',g.notices[0]['title']);self.assertEqual(a.attack.cancelled_from,0)
    def test_player_cannot_change_hurtbox_during_hitstun(self):
        from unittest.mock import patch
        g=self.game;g.chosen=0;g.rival=1;g.mode='Untrained';g.start(False);g.ai_due=999
        a,b=g.fighters;g.arena.hit(1,5,'mid',b.x,move=0);self.assertGreater(a.stun,0)
        with patch('pygame.key.get_pressed',return_value=defaultdict(bool,{pygame.K_s:True})):g.update(1/120)
        self.assertFalse(a.crouching)

if __name__=='__main__':unittest.main()
