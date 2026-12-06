"""Weapon-consistent locomotion, four specials, and animated round outcomes."""
from pathlib import Path
import math
import pygame
from roster import ROSTER
from combat_config import MOVE_IDS
from engine import move_stats,attack_timing,attack_pose
from sprite_loader import read_atlas

def load_atlas(path,rows):
    cells=read_atlas(str(path),rows)
    bounds=cells[0].get_bounding_rect(min_alpha=90);scale=280/max(1,bounds.height)
    # Every pose in an atlas uses ONE scale. Crouches and defeats are articulated.
    frames=[pygame.transform.scale(c,(round(c.get_width()*scale),round(c.get_height()*scale))) for c in cells]
    if any(c.get_bounding_rect(min_alpha=90).height<20 for c in frames):raise ValueError('Empty animation cell: '+str(path))
    # Anchor the actual scaled, visible pixels. Source-space / high-alpha bounds
    # left up to five pixels of feet or clothing underneath the ground.
    return frames,bounds.centerx*scale,[c.get_bounding_rect(min_alpha=1).bottom for c in frames]

class FighterArt:
    def __init__(self,root):self.root=Path(root);self.cache={};self.strike_cache={}
    def load(self,index):
        if index in self.cache:return
        entry=ROSTER[index];key=entry['asset'][7:]
        self.cache[index]={'combat':load_atlas(self.root/(entry['combat_asset']+'.png'),8),'motion':load_atlas(self.root/f'motion_{key}_v2.png',6)}
    def trim(self,keep):
        for key in list(self.cache):
            if key not in keep:del self.cache[key]
        self.strike_cache={k:v for k,v in self.strike_cache.items() if k[0] in keep}
    def strike_tile(self,f,frame,tile,pivot):
        """The visible forward limb/weapon and engine reach share one budget.

        Keep the torso at its normal scale. Fit only the extended part beyond
        the shoulder to reach minus the opponent's 35-pixel body radius.
        This also keeps illustrated greatswords from implying invisible range.
        """
        reach=move_stats(f,f.attack.move)[3];key=(f.species,frame,reach)
        if key in self.strike_cache:return self.strike_cache[key]
        bounds=tile.get_bounding_rect(min_alpha=1);seam=round(pivot+60)
        if bounds.right<=pivot+reach-35 or bounds.right<=seam:return tile
        width=max(12,round(reach-35-60));new=pygame.Surface((max(tile.get_width(),seam+width+2),tile.get_height()),pygame.SRCALPHA)
        new.blit(tile,(0,0),(0,0,seam,tile.get_height()))
        tip=tile.subsurface((seam,0,bounds.right-seam,tile.get_height()))
        new.blit(pygame.transform.smoothscale(tip,(width,tile.get_height())),(seam,0));self.strike_cache[key]=new;return new
    def pose(self,f,enemy,now,outcome=None,result_time=0):
        if outcome=='win':
            frame=min(7,int(result_time*6)) if result_time<1.34 else 7
            return 'motion',32+frame
        # The supplied last atlas row has feet cut off by the PNG boundary.
        # Use complete hurt poses for the fall; never draw those amputated cells.
        if outcome=='lose' or f.hp<=0:return 'motion',24+min(1,int(result_time*6))
        if outcome=='draw':return 'motion',16+int(now*3)%2
        if f.guarding and abs(f.vx)<1:return 'motion',16+(4 if f.crouching else 0)+int(now*8)%2
        if f.stun>0:return 'motion',24+min(7,int(max(0,now-f.last_hit)/.16*8))
        if f.attack:
            return 'combat',attack_pose(f,f.attack)
        if f.crouching:return 'combat',2*8+4
        if f.y>0:
            return 'motion',8+(1 if f.vy>500 else 2 if f.vy>250 else 3 if f.vy>0 else 4 if f.y>100 else 5 if f.y>35 else 6)
        if now-f.landed_at<.12:return 'motion',14 if now-f.landed_at<.06 else 15
        if abs(f.vx)>1:
            frame=int(f.animation_time*12)%8
            return 'motion',(7-frame)%8 if f.vx*f.facing<0 else frame
        return 'motion',0
    def draw(self,screen,f,enemy,now,floor=740,outcome=None,result_time=0):
        bank,frame=self.pose(f,enemy,now,outcome,result_time);frames,pivot,baselines=self.cache[f.species][bank];tile=frames[frame]
        baseline=baselines[frame]
        if outcome=='lose':
            angle=min(90,max(0,(result_time-.5)/.65*90))
            tile=pygame.transform.rotate(tile,angle)
            bounds=tile.get_bounding_rect(min_alpha=1);pivot=bounds.centerx;baseline=bounds.bottom
        if bank=='combat' and f.attack and move_stats(f,f.attack.move)[6]!='projectile' and frame%8 in [4,5,6]:tile=self.strike_tile(f,frame,tile,pivot)
        lift=0
        if outcome=='win' and result_time>1.34:lift=-1-math.sin(result_time*3)
        elif not outcome and not f.attack and not f.stun and not f.crouching and abs(f.vx)<1:lift=-1-math.sin(now*3)
        if f.facing<0:tile=pygame.transform.flip(tile,True,False);pivot=tile.get_width()-pivot
        pygame.draw.ellipse(screen,(10,12,20),(f.x-65,floor-14,130,28))
        altitude=max(0,f.y-result_time*500) if outcome else f.y
        reach_shift=0
        if f.attack and not outcome:
            start,active,recovery=attack_timing(f,f.attack);p=min(1,f.attack.elapsed/(start+active+recovery))
            reach_shift=0
        left=round(f.x-pivot+reach_shift);top=round(floor-altitude-baseline+lift)
        # Integer-scale alpha bounds are the last authority for all grounded poses.
        bottom=top+tile.get_bounding_rect(min_alpha=1).bottom
        if altitude<=0 and bottom>floor:top-=bottom-floor
        screen.blit(tile,(left,top))
        if not outcome:self.special_effect(screen,f,now,floor)
        return frame
    def special_effect(self,screen,f,now,floor):
        """Move-specific effects supplement, rather than replace, the dedicated poses."""
        if not f.attack or f.attack.move not in [3,6,7,8]:return
        attack=f.attack;start,active,recovery=attack_timing(f,attack);progress=attack.elapsed/(start+active+recovery)
        if not .12<progress<.85:return
        style=ROSTER[f.species]['style'];color={'Fire':(255,145,55),'Poison':(140,220,90),'Electric':(120,220,255),'Iron':(205,217,232),'Wind':(113,224,186)}.get(style,(214,190,255))
        fx=pygame.Surface((400,420),pygame.SRCALPHA);x,y=200,390;direction=attack.facing
        if attack.move==3:
            radius=round(18+progress*28);pygame.draw.circle(fx,(*color,90),(round(x+direction*78),round(y-160)),radius,3)
        elif attack.move==6:
            for i in range(3):
                phase=(progress*3+i/3)%1;alpha=round(100*(1-phase));px=x+direction*(85+phase*80);py=y-125-i*32
                pygame.draw.arc(fx,(*color,alpha),(px-28,py-30,56,60),-.8,1.5,4)
        elif attack.move==7:
            pygame.draw.arc(fx,(*color,160),(x-65,y-320,160,240),-.4,2.2,4)
        elif attack.move==8:
            for i in range(5):
                py=y-70-i*34;pygame.draw.line(fx,(*color,110),(x-direction*120,py),(x-direction*40,py-8),3)
        screen.blit(fx,(round(f.x-200),round(floor-f.y-390)))
