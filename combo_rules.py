"""Small, explicit fighting-game rules shared by humans and AI controllers."""
COMBAT_VERSION='oathbound3'
MAX_CANCELS=3
MAX_JUGGLE_HITS=4
LINKS={0:{1,3,5,6,7,8},4:{1,3,5,6,7,8},1:{3,6,7,8},5:{6,8},6:{3,7,8},7:{0,1,6,8},8:{3,6}}

def can_link(current,next_move):return next_move in LINKS.get(current,set())

def contact_windows(move,start,active):
    """A signature is three real contacts, with its original total damage budget."""
    if move==6:
        return [(start,start+active*.25,.28),(start+active*.34,start+active*.59,.30),(start+active*.68,start+active,.42)]
    return [(start,start+active,1.)]
