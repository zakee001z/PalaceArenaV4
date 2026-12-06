"""Rebuild collision metadata after changing a combat atlas. Retrain ML afterward."""
import os,sys,json
from pathlib import Path
os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy';p=Path(__file__).resolve().parent;sys.path[:0]=[str(p/'vendor'),str(p)]
import pygame
pygame.init();pygame.display.set_mode((1,1))
from fighter_art import load_atlas
from roster import ROSTER
geometry={}
for i,r in enumerate(ROSTER):
 frames,pivot,_=load_atlas(p/'assets'/(r['combat_asset']+'.png'),8)
 geometry[str(i)]=[round(c.get_bounding_rect(min_alpha=1).right-pivot,3) for c in frames]
 print(r['name'],flush=True)
(p/'assets/contact_geometry.json').write_text(json.dumps(geometry))
