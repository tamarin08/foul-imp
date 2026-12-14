"""Small, independent perfect-state arcade puzzles. No network or profile access."""
from functools import lru_cache
import random
import uuid

from .behaviors import mood_label


# Easy / Medium / Hard at the three existing mood thresholds.
MOODS = {'insufferably pleased': (60, 30, 10), 'irritable': (25, 50, 25), 'furious': (10, 25, 65)}
POLICIES = {'Easy': (65, 30, 5), 'Medium': (30, 55, 15), 'Hard': (10, 55, 35)}
BOSSES = (
    ('Bell', 'LORD DONG', 18, 'Guard a toll to break the seal, then finish me.',
     ('     /\\     ', '   / (oo) \\   ', '  /________\\  ', '      ()      ')),
    ('Mirror', 'HIS REFLECTION', 16, 'Bright glass reflects hits. Repair steals life instead.',
     ('  .--------.  ', ' /  / /  /  \\ ', ' |  <o  o>  | ', "  '---<>---'  ")),
    ('Moth', 'BARON VON MOTH', 3, 'Turn off all four lamps. Moves flip the lamps below.',
     ('  .-. \\/ .-.  ', ' ( @ (oo) @ ) ', "  >--/||\\--<  ", "  '-/    \\-'  ")),
    ('Reel', 'THE DIRECTOR', 26, 'Replay your first two moves backwards for extra hits.',
     ('   (@) (@)    ', '  .-------. /|', '  |  o_o  |< |', "  '-------' \\|")),
)
ACTIONS = ('Zap', 'Guard', 'Burst', 'Repair')
REPLIES = ('Bite', 'Shield', 'Drain')


def resolve(boss, state, move, reply):
    """Guard and shield resolve before the two simultaneous hits."""
    turn, hp, enemy, volts, puzzle = state
    attack = (3, 0, 8, 0)[move]
    incoming = (4, 1, 2)[reply]
    if boss == 0 and turn in (3, 6):
        incoming += 5
        if move == 1:
            puzzle = 1
    if move == 1:
        attack, incoming = incoming // 2, 0
    elif move == 3:
        hp = min(16, hp + 5)
    elif reply == 1:
        attack = max(0, attack - 2)
    if boss == 1 and turn % 2 == 0:
        if move in (0, 2):
            incoming += attack
            attack = 0
        elif move == 3:
            attack = 5
    if boss == 3:
        if turn <= 2:
            puzzle = puzzle + (move,)
        elif turn in (4, 5):
            if move == puzzle[0]:
                attack += 5
            puzzle = puzzle[1:]
        if turn == 3:
            puzzle = puzzle[::-1]
    drain = reply == 2 and not (boss == 2 and move == 1)
    volts = max(0, min(3, volts + (1, 1, -2, -1)[move] - int(drain)))
    if boss == 2:
        puzzle ^= (12, 6, 3, 8)[move]
        if reply == 1 and move == 1:
            puzzle ^= 1
        enemy = puzzle.bit_count()
    else:
        enemy -= attack
        if boss == 0 and not puzzle:
            enemy = max(1, enemy)
    return turn + 1, hp - incoming, enemy, volts, puzzle


def legal(state):
    return tuple(i for i, cost in enumerate((0, 0, 2, 1)) if cost <= state[3])


def result(state):
    turn, hp, enemy, _, _ = state
    if enemy <= 0:
        return 'draw' if hp <= 0 else 'won'
    return 'lost' if hp <= 0 or turn > 6 else 'playing'


def clue(boss, state):
    turn, _, _, _, puzzle = state
    if boss == 0:
        if turn in (3,6):
            return 'TOLL NOW! Guard bounces the bell back at him.'
        return 'Seal broken. Finish him!' if puzzle else 'Sealed at 1 life. The bell rings on turns 3 and 6.'
    if boss == 1:
        return ('BRIGHT: Repair heals you and deals 5. Hits rebound.' if turn%2==0
                else 'DARK: Safe to attack. Save 1 volt for next turn.')
    if boss == 2:
        return 'Lamps: ' + ' '.join('[ON]' if puzzle & bit else '[--]' for bit in (8,4,2,1))
    if turn <= 2:
        return 'Recording: ' + (' / '.join(ACTIONS[i] for i in puzzle) or 'Choose your first move.')
    if turn == 3:
        return 'Prepare for: ' + ' then '.join(ACTIONS[i] for i in reversed(puzzle))
    if puzzle:
        return 'Playback: use ' + ACTIONS[puzzle[0]] + ' now for 5 extra damage.'
    return 'Last frame! Finish the reel.'


@lru_cache(maxsize=32000)
def solve(boss, level, state):
    """Imp utility through the deadline, assuming optimal future player decisions.

    A row fixes the player's move. Blind strategy maximises the worst row
    across a column. A read maximises only the committed row. Future turns
    incorporate all three policies. HP and speed only break terminal ties.
    """
    status = result(state)
    if status != 'playing':
        turn, hp, enemy, _, _ = state
        score = {'won': -1, 'draw': 0, 'lost': 1}[status]
        return score + (max(0,enemy)-max(0,hp)+score*(7-turn)) * .00001, (), 0
    rows = {move: tuple(solve(boss, level, resolve(boss,state,move,r))[0]
                        for r in range(3)) for move in legal(state)}
    blind = max(range(3), key=lambda r: (min(row[r] for row in rows.values()),
                                         sum(row[r] for row in rows.values())))
    rnd, smart, read = POLICIES[level]
    value = min((rnd*sum(row)/3 + smart*row[blind] + read*max(row))/100
                for row in rows.values())
    return value, rows, blind


class BossDuel:
    kind = 'rpg'
    name = 'VS RPG  /  Midnight Matinee'
    instructions = 'Six turns to beat my disguise. Keep your life above zero. V = volts.'
    choices = ACTIONS

    def __init__(self, rng=None, satisfaction=70, boss=None):
        self.rng = rng or random.Random()
        self.id = str(uuid.uuid4())
        self.mood = mood_label(satisfaction)
        self.level = self.rng.choices(tuple(POLICIES), weights=MOODS[self.mood])[0]
        self.status = 'playing'
        if boss is None:boss=self.rng.randrange(len(BOSSES))
        self.boss = boss
        self.state = (1, 16, BOSSES[boss][2], 1, (0,0,13,())[boss])
        self.history = []
        self.message = ('Zap to build volts. Guard when the bell rings.',
                        'Zap or Burst in the dark. Repair when the mirror lights up.',
                        'Count lamps from the left. Flipping swaps ON and OFF. Avoid lighting them all.',
                        'The reel remembers turns 1 and 2. Plan for the replay on turns 4 and 5.')[boss]

    def hint(self):
        if self.status!='playing':return self.message
        _,rows,blind=solve(self.boss,self.level,self.state)
        rnd,smart,read=POLICIES[self.level]
        move=min(rows,key=lambda m:rnd*sum(rows[m])/3+smart*rows[m][blind]+read*max(rows[m]))
        return 'Try '+ACTIONS[move]+'. '+clue(self.boss,self.state)

    def play(self, move):
        if self.status != 'playing':
            return
        if move not in legal(self.state):
            self.message = 'Not enough volts. Zap or Guard to recharge.'
            return
        mode = self.rng.choices(('Random','Strategy','READ'), weights=POLICIES[self.level])[0]
        if mode == 'Random':
            reply = self.rng.randrange(3)
        else:
            _, rows, blind = solve(self.boss, self.level, self.state)
            reply = blind if mode == 'Strategy' else max(range(3), key=rows[move].__getitem__)
        turn, hp, enemy, _, _ = self.state
        self.state = resolve(self.boss, self.state, move, reply)
        self.status = result(self.state)
        meter = 'Lit' if self.boss == 2 else 'Boss'
        self.history.append(f'{turn}  {ACTIONS[move]:6} v {REPLIES[reply]:6}  {mode:8}  You {max(0,self.state[1])-hp:+}  {meter} {max(0,self.state[2])-enemy:+}')
        self.message = {'won':'You won. The transmission ends here.', 'lost':'The Imp wins. Try a different sequence.',
                        'draw':'Double knockout. Draw.', 'playing':'He read your move!' if mode=='READ' else 'Choose your next move.'}[self.status]

        if self.status=='playing':
            self.message = ('He read your move! ' if mode=='READ' else '') + ACTIONS[move]+' vs '+REPLIES[reply]+'. '+('Switch off every lamp.' if self.boss==2 else 'Follow the amber clue.')
        elif mode=='READ':
            self.message = 'He read your move! ' + self.message

    def ascii(self):
        turn, hp, enemy, volts, _ = self.state
        _, title, cap, rule, art = BOSSES[self.boss]
        odds = '/'.join(map(str,POLICIES[self.level]))
        lines = [f'IMP AS {title}    {self.level}    Turn {min(turn,6)}/6', rule]
        stats = [f'YOU   [{"#"*max(0,hp):16}] {max(0,hp):2}/16',
                 f'BOSS  [{"#"*max(0,enemy):{cap}}] {max(0,enemy):2}/{cap}',
                 f'VOLTS [{"+"*volts:3}] {volts}/3', f'Imp mood: {self.mood}']
        if self.boss == 2:
            stats[1] = 'LAMPS ' + clue(2,self.state)[7:]
        lines.extend(f'{a:16} {b}' for a,b in zip(art,stats))
        prompt = clue(self.boss,self.state) if self.status == 'playing' else self.status.upper()
        if self.boss == 2:
            lines.extend(['', '1 Zap: flip 1+2 (+1V)     2 Guard: flip 2+3 (+1V)',
                          '3 Burst: flip 3+4 (-2V)   4 Repair: flip 1 (-1V)',
                          'Bite: 4. Guard blocks hits. Repair heals 5.',
                          'Shield flips #4 on Guard. Guard stops Drain.'])
        else:
            lines.extend([prompt, '1 Zap     3 damage, +1V    2 Guard   block, +1V',
                      '3 Burst   8 damage, -2V    4 Repair  +5 HP, -1V',
                      'Guard returns half damage, ignoring shields.',
                      'Bite: 4  |  Shield: 1, blocks 2  |  Drain: 2, -1V',
                      ])
        lines.append(f'Random / strategy / move read (%)   {odds}')
        return '\n'.join(lines + self.history[-4:])


@lru_cache(maxsize=128)
def cuts(left, previous):
    valid = tuple(i for i in range(1,min(3,left)+1) if i != previous)
    return valid or (1,)


@lru_cache(maxsize=128)
def winning(left, previous):
    return tuple(i for i in cuts(left,previous) if i < left and not winning(left-i,i))


class DeadAir:
    kind = 'fuses'
    name = 'Dead Air'
    instructions = 'Pull 1-3 fuses. Never repeat the last pull unless forced. Whoever pulls the final fuse loses.'
    choices = ('Pull 1','Pull 2','Pull 3')

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.id = str(uuid.uuid4())
        self.status = 'playing'
        self.left = self.rng.randint(13,19)
        self.previous = 0
        self.message = 'Your turn. Use keys 1, 2 or 3.'
        self.history = []

    def play(self, index):
        if self.status != 'playing':
            return
        amount = index+1
        if amount not in cuts(self.left,self.previous):
            self.message = 'That pull is unavailable. Check the allowed numbers.'
            return
        self.left -= amount
        if not self.left:
            self.status = 'lost'
            self.message = 'You pulled the last fuse. The Imp wins.'
            return
        options = winning(self.left,amount) if self.rng.random()<.75 else ()
        self.previous = self.rng.choice(options or cuts(self.left,amount))
        self.left -= self.previous
        self.history.append(f'You pulled {amount}   /   Imp pulled {self.previous}')
        if not self.left:
            self.status = 'won'
            self.message = 'He pulled the final fuse. You win!'
        else:
            self.message = 'Your turn. Leave him the last fuse.'

    def ascii(self):
        lines = ['    F O U L   I M P   /   F U S E   B O X','']
        for start in (0,10):
            lines.append('  '+' '.join('[#]' if n<self.left else '[ ]' for n in range(start,start+10)))
        lines.extend(['',f'    Live fuses: {self.left}', '    Allowed: '+(' / '.join(map(str,cuts(self.left,self.previous))) if self.left else '-'), ''])
        return '\n'.join(lines + self.history[-5:])



class DropThree:
    name, kind = 'Drop Three', 'drop'
    choices = ('Left', 'Middle L', 'Middle R', 'Right')
    instructions = 'Drop O into a column. Line up three across, down or diagonally before X does.'

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.id = str(uuid.uuid4())
        self.board = [[], [], [], []]
        self.status, self.message = 'playing', 'Choose a column from 1 to 4.'
        self.history = []

    def wins(self, x, mark):
        y = len(self.board[x])
        def same(i,j):
            return 0 <= i < 4 and 0 <= j < len(self.board[i]) and self.board[i][j] == mark
        return any(all(same(x+k*a,y+k*b) for k in pair)
                   for a,b in ((1,0),(0,1),(1,1),(1,-1))
                   for pair in ((-2,-1),(-1,1),(1,2)))

    def play(self, move):
        for mark in 'OX':
            valid = [i for i,c in enumerate(self.board) if len(c)<4]
            if self.status != 'playing':return
            if mark == 'X':
                move = max(valid,key=lambda i:(self.wins(i,'X'),self.wins(i,'O'),self.rng.random()))
            if move not in valid:
                self.message = 'Column full. Try another.'
                return
            if self.wins(move,mark):
                self.status = 'won' if mark=='O' else 'lost'
            self.board[move].append(mark)
            self.history.append(move)
            if len(self.history)==16 and self.status=='playing':self.status='draw'
            self.message = {'won':'You win!', 'lost':'The Imp wins.', 'draw':'Draw.',
                            'playing':f'Imp dropped X in {move+1}. Your turn.'}[self.status]

    def ascii(self):
        return '\n'.join(['      YOU O    IMP X','','      1   2   3   4','    +---+---+---+---+']+
            ['    | '+' | '.join(c[y] if y<len(c) else '.' for c in self.board)+' |' for y in reversed(range(4))]+
            ['    +---+---+---+---+'])


class HighVoltage:
    name, kind = 'High Voltage', 'volts'
    choices = ('Roll','Bank')
    instructions = 'Race to 20. Bank saves points and passes the die. Roll a 1 and lose this turn’s points.'

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.id = str(uuid.uuid4())
        self.you = self.imp = self.pot = 0
        self.history = []
        self.status, self.message = 'playing', 'Roll to start. Reach 20 to bank automatically.'

    def play(self, move):
        if self.status!='playing':return
        if move==0:
            roll=self.rng.randint(1,6)
            self.history.append(f'You rolled {roll}')
            self.pot = 0 if roll==1 else self.pot+roll
            if self.pot and self.you+self.pot<20:
                self.message='Roll again or bank your points.'
                return
        elif not self.pot:
            self.message='Roll before banking.'
            return
        self.you+=self.pot
        self.pot=0
        if self.you>=20:
            self.status,self.message='won','You win!'
            return
        gain=0
        while gain<7 and self.imp+gain<20:
            roll=self.rng.randint(1,6)
            self.history.append(f'Imp rolled {roll}')
            if roll==1:
                gain=0
                break
            gain+=roll
        self.imp+=gain
        self.message=f'Imp banked {gain}. Your turn.'
        if self.imp>=20:self.status,self.message='lost','The Imp wins.'

    def ascii(self):
        return '\n'.join([f'YOU  [{"#"*self.you:20}] {self.you}',f'IMP  [{"#"*self.imp:20}] {self.imp}',
                           '',f'Points at risk: {self.pot}','']+self.history[-7:])


class RatingsWar:
    name, kind = 'Ratings War', 'ratings'
    instructions = 'Bid for five TV slots. Higher bid wins the viewers. Ties pay nobody. Both bids are spent.'

    def __init__(self, rng=None):
        self.rng=rng or random.Random()
        self.id=str(uuid.uuid4())
        self.status='playing'
        self.coins=self.bank=7
        self.you=self.imp=0
        self.slots=[1,2,3,4,5]
        self.rng.shuffle(self.slots)
        self.history=[]
        self.message='You have seven coins for the whole evening.'
        self.prepare()

    def prepare(self):
        self.choices=tuple(f'Bid {i}' for i in range(4))
        remaining=self.slots[len(self.history):]
        # Commit before the player's input, saving money for valuable later slots.
        budget=round(self.bank*remaining[0]/sum(remaining))
        self.bid=max(0,min(self.bank,3,budget+self.rng.choice([-1,0,0,1])))

    def play(self,move):
        if self.status!='playing':return
        if move not in range(4) or move>self.coins:
            self.message=f'You have {self.coins} coins left. You can bid zero.'
            return
        value=self.slots[len(self.history)]
        self.coins-=move
        self.bank-=self.bid
        if move>self.bid:self.you+=value
        if move<self.bid:self.imp+=value
        winner='You' if move>self.bid else 'Imp' if move<self.bid else 'Nobody'
        self.history.append(f'  {value} viewers    You {move}   Imp {self.bid}    {winner} wins')
        self.message=f'{winner} won that slot.'
        if len(self.history)==5:
            self.status='won' if self.you>self.imp else 'lost' if self.you<self.imp else 'draw'
            self.message={'won':'You won the ratings war!','lost':'The Imp wins the evening.','draw':'A dead heat.'}[self.status]
        else:self.prepare()

    def ascii(self):
        slots=' '.join('[ - ]' if i<len(self.history) else f'[ {v} ]' for i,v in enumerate(self.slots))
        return '\n'.join(['     P R I M E   T I M E', '', '     TONIGHT    '+slots,
                          '     '+(f'Up next: {self.slots[len(self.history)]} viewers' if self.status=='playing' else 'OFF AIR'),'',
                          f'     YOU   {"$"*self.coins:7}  {self.coins} coins    {self.you} viewers',
                          f'     IMP   {"$"*self.bank:7}  {self.bank} coins    {self.imp} viewers','']+self.history)


class DialHunt:
    name,kind='Dial Hunt','dial'
    instructions='Find the hidden station before the Imp. Each miss tells both of you to tune higher or lower.'

    def __init__(self,rng=None):
        self.rng=rng or random.Random()
        self.id=str(uuid.uuid4())
        self.low,self.high=1,99
        self.station=self.rng.randint(self.low,self.high)
        self.history=[]
        self.message='Try one of the three channels below.'
        self.status='playing'

    @property
    def probes(self):
        span=self.high-self.low
        return self.low+span//4,self.low+span//2,self.high-span//4

    @property
    def choices(self):
        return tuple(f'CH {n:02}' for n in self.probes)

    def tune(self,who,n):
        if n==self.station:
            self.status='won' if who=='YOU' else 'lost'
            self.message=f'{who} found the station on channel {n}!'
            clue='ON AIR'
        elif n<self.station:
            self.low=n+1
            clue='Higher >>'
        else:
            self.high=n-1
            clue='<< Lower'
        self.history.append(f'    {who}    CH {n:02}    {clue}')

    def play(self,move):
        if self.status!='playing' or move not in range(3):return
        self.tune('YOU',self.probes[move])
        if self.status=='playing':
            self.tune('IMP',self.rng.choice(self.probes))
        if self.status=='playing':
            self.message=f'Try a channel from {self.low} to {self.high}.' if self.low!=self.high else 'One channel left. Tune in!'

    def ascii(self):
        bar=''.join('#' if self.low<=i+2 and i<=self.high else '.' for i in range(1,100,3))
        return '\n'.join(['    .-----------------------------------.',
                          f'    | {bar} |','    +-----------------------------------+',
                          f'     01     TUNER   {self.low:02} to {self.high:02}          99',
                          '','    LAST TRANSMISSIONS','']+self.history[-8:])
