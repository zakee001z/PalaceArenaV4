"""Observable supervised labels, measured AFTER an action; never input features."""
WINDOW=.8

def snapshot(a,b,action,now):
    return {'action':action,'at':now,'own_hp':a.hp,'enemy_hp':b.hp,'distance':abs(a.x-b.x),'threatened':bool(b.attack and abs(a.x-b.x)<420)}

def outcome(before,a,b,now):
    dealt=max(0,before['enemy_hp']-b.hp);received=max(0,before['own_hp']-a.hp)
    # Attacks: win the damage trade. Defense: avoid an observed nearby threat.
    # Advance: close at least 80 pixels without losing more than chip damage.
    success=dealt>received or (before['action'] in [2,10,11,12] and before['threatened'] and received<=3) or (before['action']==9 and before['distance']-abs(a.x-b.x)>=80 and received<=3)
    return {'exchange_success':int(success),'damage_dealt':round(dealt,3),'damage_received':round(received,3),'observed_seconds':round(now-before['at'],3)}
