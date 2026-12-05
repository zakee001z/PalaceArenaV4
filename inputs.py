"""Each fighter has a signature facing-relative command chain."""
from roster import ROSTER
FAMILIES={
    0:[(('F','D','F','J'),7),(('D','F','J'),3),(('J','J','K'),6),(('B','F','K'),8)],
    1:[(('F','D','F','K'),7),(('D','B','J'),3),(('K','K','J'),6),(('B','F','J'),8)],
    2:[(('J','K','J'),6),(('D','F','K'),3),(('D','B','K'),7),(('F','F','J'),8)],
}
COMBOS={}
for index,entry in enumerate(ROSTER):
    commands=[(tuple(entry['chain']),6)]+[(sequence,move) for sequence,move in FAMILIES[entry['archetype']] if move!=6]
    # Common quarter-circle shortcut for every fighter, preserving old commands.
    if (('D','F','J'),3) not in commands:commands.append((('D','F','J'),3))
    COMBOS[index]=sorted(commands,key=lambda item:-len(item[0]))

class CommandBuffer:
    def __init__(self,fighter=0):self.events=[];self.fighter=fighter;self.last_match=None
    def add(self,token,now):
        self.events=[event for event in self.events if now-event[1]<=1.15]
        self.events.append((token,now))
    def action(self,key,now,crouching=False,held=()):
        self.last_match=None;self.add(key,now);tokens=tuple(event[0] for event in self.events)
        for sequence,move in COMBOS[self.fighter]:
            if tokens[-len(sequence):]==sequence:
                self.last_match=sequence;self.events=[];return move
        # Also accept held down + forward + attack, in any keydown order.
        held=set(held)
        for sequence,move in COMBOS[self.fighter]:
            if len(sequence)==3 and sequence[-1]==key and len(set(sequence[:-1]))==2 and set(sequence[:-1])<={'D','F','B'} and set(sequence[:-1])<=held:
                self.last_match=sequence;self.events=[];return move
        return (4 if crouching else 0) if key=='J' else (5 if crouching else 1)
