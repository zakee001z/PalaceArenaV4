"""Balanced starting move budgets; roles differ in reach, speed and weapon use."""
ROLES=['Fire','Iron','Poison','Sword','Taekwondo','Assassin','Electric','Sword','Wind','Sword','Throwing','Daggers','Sword','Whip']
WEAPONS=['fists','fists','poison','katana','feet','blade','electric','jian','fan','greatsword','daggers','dual daggers','rapier','whip']
SPEEDS=[280,225,285,265,295,315,320,285,285,245,280,310,290,260]
HEALTH=[132,155,125,134,132,120,120,126,128,145,128,120,124,125]
POWERS=[24,26,23,24,24,23,22,23,23,26,23,23,23,22]
ARMOR=[12,18,10,12,11,9,9,11,11,14,11,9,10,10]
MOVE_IDS=[0,1,4,5,6,3,7,8]
MOVE_TITLES=[
 ['Flame Jab','Crescent Kick','Low Ember Palm','Dragon Sweep','Ember Combination','Blazing Palm','Rising Dragon','Burning Elbow'],
 ['Iron Knuckle','Crushing Heel','Low Hammer','Iron Sweep','Hammer Combination','Iron Shockwave','Mountain Riser','Titan Charge'],
 ['Venom Palm','Serpent Kick','Low Fang','Viper Sweep','Venom Combination','Poison Cloud','Snake Rise','Poison Slide'],
 ['Katana Cut','Overhead Cut','Low Thrust','Blade Sweep','Midnight Cipher','Sword Wave','Silver Draw','Moon Lunge'],
 ['Quick Palm','Taekwondo Sidekick','Low Palm','Heel Sweep','Crane Kick Chain','Crescent Spin','Rising Axe Kick','Flying Sidekick'],
 ['Shadow Slash','Reverse Stab','Low Blade','Silent Sweep','Shadow Cipher','Blade Flurry','Night Riser','Shadow Dash'],
 ['Spark Jab','Flash Kick','Low Spark','Volt Sweep','Electric Rhythm','Lightning Bolt','Rising Thunder','Lightning Dash'],
 ['Flowing Cut','Diagonal Slash','Low Jian Thrust','Silk Sweep','Lavender Spiral','Blue Crescent','Spiral Rise','Gliding Thrust'],
 ['Closed Fan Jab','Open Fan Cut','Low Fan Thrust','Fan Sweep','Emerald Combination','Wind Crescent','Rising Fan','Wind Glide'],
 ['Dragon Cut','Greatsword Chop','Low Sword Thrust','Heavy Sweep','Dragon Combination','Red Shockwave','Greatsword Rise','Dragon Charge'],
 ['Phoenix Palm','High Sidekick','Low Palm','Petal Sweep','Phoenix Combination','Dagger Throw','Rising Heel','Scarlet Palm Rush'],
 ['Ruby Slash','Crossed Daggers','Low Twin Stab','Dagger Sweep','Ruby Flurry','Spinning Daggers','Crossing Rise','Twin Lunge'],
 ['Rose Thrust','Diagonal Cut','Low Thrust','Rose Sweep','Rose Combination','Rose Wave','Rising Crescent','Fencing Lunge'],
 ['Whip Snap','Long Lash','Low Whip Flick','Whip Sweep','Golden Combination','Whip Vortex','Rising Whip','Golden Rush'],
]

DAMAGE_TUNING=[.92,.93,.89,1.09,.79,.94,.98,1.23,.98,1.08,.98,.97,1.17,1.28]
SIGNATURE_POSES=[(0,1,7),(0,6,8),(4,6,8),(0,1,7),(1,7,6),(0,8,4),(0,7,8),
                 (0,6,1),(0,7,6),(0,1,7),(0,1,8),(0,6,4),(0,8,1),(0,1,6)]

def profile(index):
    base={0:(.16,.07,.31,160,.56,0,'high'),1:(.30,.10,.48,200,.90,0,'mid'),
          4:(.17,.07,.34,145,.48,0,'mid'),5:(.30,.10,.52,190,.65,0,'low'),
          6:(.28,.36,.54,205,1.20,25,'mid'),3:(.34,.10,.65,900,1.25,40,'projectile'),
          7:(.28,.12,.60,180,1.05,30,'upper'),8:(.26,.12,.50,210,1.0,25,'mid')}
    role=ROLES[index]
    reach,damage,timing=1.,1.,1.
    if role=='Sword':reach,damage,timing=1.15,.84,1.07
    if role in ['Assassin','Daggers']:reach,damage,timing=.98,1.03,.76
    if role=='Whip':reach,damage,timing=1.38,.72,1.10
    if role=='Iron':damage,timing=1.12,1.22
    if role=='Electric':damage,timing=1.02,.82
    if role=='Poison':damage=1.02
    if role=='Wind':reach,damage=1.10,.84
    if role=='Taekwondo':timing=.90
    if index==9:damage*=.98;timing*=1.15
    if index==12:damage*=.95;timing*=.96
    damage*=DAMAGE_TUNING[index]
    result={}
    for key,(start,active,recovery,distance,power,cost,level) in base.items():
        if key==3:result[key]=(start,active,recovery,distance,power,cost,level)
        else:result[key]=(start*timing,active,recovery*timing,distance*reach,power*damage,cost,level)
    if role in ['Iron','Taekwondo','Assassin','Daggers','Whip']:
        result[3]=(.34*timing,.12,.62*timing,min(290,220*reach),1.2*damage,35,'overhead' if role=='Taekwondo' else 'mid')
    if role=='Throwing':result[3]=(.24,.08,.44,1000,.65,25,'projectile')
    if role=='Poison':result[3]=(.38,.14,.62,800,.85,35,'projectile')
    # Greatsword: an overhead cleave rather than another sword projectile.
    if index==9:result[3]=(.46,.12,.76,275,1.35*damage,40,'overhead')
    if index in [3,7,9,12]:
        s=list(result[1]);s[6]='overhead';result[1]=tuple(s)
    # Visible melee reach remains within a modest common budget.
    for move,s in list(result.items()):
        if s[6]!='projectile':result[move]=(*s[:3],min(295,max(140,s[3])),*s[4:])
    return result
