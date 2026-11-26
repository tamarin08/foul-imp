"""Small fair-rule ASCII games. No access-policy or task-reward dependencies."""
from collections import Counter
from dataclasses import dataclass
import random
import uuid

GAME_NAMES={'rps':'Rock / Paper / Scissors','snake':'Snake: Graveyard Duel','casket':'Casket Stack','signal':'Haunted Signal'}


@dataclass
class ArcadeStats:
    played: int = 0
    wins: int = 0
    losses: int = 0
    draws: int = 0
    best_signal_guesses: int = 0


class CasketStack:
    kind='casket'
    name='CASKET STACK'
    instructions='Take 1, 2, or 3 caskets. Whoever takes the last one wins.'

    def __init__(self,rng=None,total=None):
        self.rng=rng or random.Random();self.id=str(uuid.uuid4())
        self.total=total if total is not None else self.rng.choice([13,14,15,17,18,19])
        if type(self.total) is not int or not 1<=self.total<=24:raise ValueError('Invalid starting stack')
        self.remaining=self.total;self.status='playing';self.turns=[];self.message='You go first. I go on being unbearable.'

    def move(self,amount):
        if self.status!='playing':return False
        if type(amount) is not int or not 1<=amount<=min(3,self.remaining):raise ValueError('Take 1–3 caskets, within the remaining stack')
        self.remaining-=amount;self.turns.append(('you',amount))
        if self.remaining==0:
            self.status='won';self.message='You took the last casket. The Imp has suffered a management crisis.';return True
        take=self.remaining%4 or self.rng.randint(1,min(3,self.remaining))
        take=min(take,self.remaining);self.remaining-=take;self.turns.append(('imp',take))
        self.message=f'You took {amount}. The Imp took {take}. Your turn.'
        if self.remaining==0:self.status='lost';self.message='The Imp took the last casket. He is already commissioning a statue.'
        return True

    def ascii(self):
        rows=['+--------------------------------------------------+',
              '|                 CASKET STACK                     |',
              '+--------------------------------------------------+','',
              '  THE IMP:  ((^))  "A grave tactical error. I hope."','']
        for start in range(0,self.remaining,6):rows.append('  '+' '.join('[+]' for _ in range(min(6,self.remaining-start))))
        if self.remaining==0:rows.append('  [             THE STACK IS EMPTY              ]')
        rows+=['',f'  Caskets remaining: {self.remaining:2}', '  Take 1, 2, or 3. The LAST casket wins.','',
               '  Recent moves:']
        rows += [f'    {who.upper():3} took {amount}' for who,amount in self.turns[-6:]]
        rows+=['',f'  RESULT: {self.status.upper()}']
        return '\n'.join(rows)


class HauntedSignal:
    kind='signal'
    name='HAUNTED SIGNAL'
    instructions='Crack the 3-digit channel. Digits 1–6; repeats allowed. You get 6 guesses.'

    def __init__(self,rng=None,secret=None):
        rng=rng or random.Random();self.id=str(uuid.uuid4())
        self.secret=secret if secret is not None else ''.join(str(rng.randint(1,6)) for _ in range(3))
        if not isinstance(self.secret,str) or len(self.secret)!=3 or any(x not in '123456' for x in self.secret):raise ValueError('Invalid channel code')
        self.status='playing';self.attempts=[];self.message='Three digits. Six guesses. One deeply irritating television.'

    @staticmethod
    def score(secret,guess):
        exact=sum(a==b for a,b in zip(secret,guess))
        shared=sum((Counter(secret)&Counter(guess)).values())
        return exact,shared-exact

    def guess(self,value):
        if self.status!='playing':return False
        if not isinstance(value,str):raise ValueError('Enter a three-digit channel')
        value=value.strip()
        if len(value)!=3 or any(x not in '123456' for x in value):raise ValueError('Enter exactly 3 digits from 1 to 6. Repeats are allowed.')
        exact,misplaced=self.score(self.secret,value);self.attempts.append((value,exact,misplaced))
        if exact==3:self.status='won';self.message='Signal cracked. The Imp insists this was a loyalty test.'
        elif len(self.attempts)>=6:self.status='lost';self.message=f'The channel was {self.secret}. The Imp will be impossible about this.'
        else:self.message=f'{exact} exact; {misplaced} right digit, wrong place. {6-len(self.attempts)} guesses left.'
        return True

    def ascii(self):
        code=self.secret if self.status!='playing' else '???'
        rows=['+--------------------------------------------------+',
              '|               HAUNTED SIGNAL                     |',
              '+--------------------------------------------------+','',
              '            .--------------------.',
              f'            |  CHANNEL  {" ".join(code)}   |',
              '            |    ((^))   [o]     |',
              '            `--------------------\'','',
              '  Digits 1-6. Repeats allowed. Six guesses.',
              '  EXACT = right place; MISPLACED = wrong place.','',
              '       GUESS      EXACT    MISPLACED',
              '       -----      -----    ---------']
        for i in range(6):
            if i<len(self.attempts):
                value,exact,misplaced=self.attempts[i];rows.append(f'  {i+1}.   {" ".join(value)}        {exact}          {misplaced}')
            else:rows.append(f'  {i+1}.   _ _ _        -          -')
        rows+=['',f'  RESULT: {self.status.upper()}']
        return '\n'.join(rows)


class RockPaperScissors:
    kind='rps'
    name='ROCK / PAPER / SCISSORS'
    instructions='You versus the Imp. First to 3 wins takes the match. Tied throws do not score. Keys: R, P, S.'
    choices=('rock','paper','scissors')
    beats={'rock':'scissors','paper':'rock','scissors':'paper'}

    def __init__(self,rng=None):
        self.rng=rng or random.Random();self.id=str(uuid.uuid4());self.status='playing'
        self.your_score=0;self.imp_score=0;self.rounds=[]
        self.message='Choose your weapon. Mine is already locked in.'
        # Commit before the user's throw. The AI never reads the current choice.
        self._committed=self.rng.choice(self.choices)

    def play(self,choice):
        if self.status!='playing':return False
        if choice not in self.choices:raise ValueError('Choose rock, paper or scissors')
        imp=self._committed
        outcome='tie' if choice==imp else 'you' if self.beats[choice]==imp else 'imp'
        self.rounds.append((choice,imp,outcome))
        if outcome=='you':self.your_score+=1
        elif outcome=='imp':self.imp_score+=1
        self.message=f'You: {choice}. Imp: {imp}. '+{'tie':'A tie. Two egos, no progress.','you':'Your point. His grievance.','imp':'His point. He will mention it again.'}[outcome]
        if self.your_score==3:self.status='won';self.message='You won the match. His reign has been folded like cheap paper.'
        elif self.imp_score==3:self.status='lost';self.message='The Imp won the match. Prepare for a historically disproportionate parade.'
        else:self._committed=self.rng.choice(self.choices)
        return True

    def ascii(self):
        rows=['+--------------------------------------------------+',
              '|             ROCK / PAPER / SCISSORS              |',
              '+--------------------------------------------------+','',
              '          YOU                  THE IMP',
              f'           {self.your_score}                     {self.imp_score}',
              '        First to 3 wins. Tied throws do not score.','',
              '      [R] ROCK    [P] PAPER    [S] SCISSORS','',
              '  YOUR THROW   IMP THROW    POINT',
              '  ----------   ----------   -----']
        rows += [f'  {you.upper():10}   {imp.upper():10}   {result.upper()}' for you,imp,result in self.rounds[-7:]]
        rows += ['',f'  RESULT: {self.status.upper()}']
        return '\n'.join(rows)


class SnakeVersus:
    kind='snake'
    name='SNAKE: GRAVEYARD DUEL'
    instructions='You (@) versus the Imp (X). Eat * to grow. Avoid walls and both snakes. Arrows / WASD steer. Space pauses.'
    directions={'up':(0,-1),'down':(0,1),'left':(-1,0),'right':(1,0)}
    width=28;height=14;limit=240

    def __init__(self,rng=None):
        self.rng=rng or random.Random();self.id=str(uuid.uuid4());self.status='playing';self.ticks=0
        self.player=[(5,7),(4,7),(3,7)];self.imp=[(22,7),(23,7),(24,7)]
        self.direction='right';self.imp_direction='left';self.pending=None
        self.food=self._new_food();self.message='Start the round when ready. Longer snake wins when the clock runs out.'

    def _new_food(self):
        occupied=set(self.player+self.imp)
        empty=[(x,y) for y in range(self.height) for x in range(self.width) if (x,y) not in occupied]
        return self.rng.choice(empty) if empty else None

    def turn(self,direction):
        if direction not in self.directions:raise ValueError('Use a direction key')
        if self.status!='playing' or self.pending is not None:return False
        dx,dy=self.directions[direction];old=self.directions[self.direction]
        if (dx,dy)==(-old[0],-old[1]) or direction==self.direction:return False
        self.pending=direction;return True

    def _next(self,head,direction):
        dx,dy=self.directions[direction];return head[0]+dx,head[1]+dy

    def _inside(self,point):return 0<=point[0]<self.width and 0<=point[1]<self.height

    def _imp_turn(self):
        # Basic local AI: available space first, then food. It sees only the current board.
        occupied=set(self.player[:-1]+self.imp[:-1]);old=self.directions[self.imp_direction];options=[]
        for direction,delta in self.directions.items():
            if delta==(-old[0],-old[1]):continue
            point=self._next(self.imp[0],direction)
            if not self._inside(point) or point in occupied:continue
            seen={point};todo=[point]
            while todo:
                cell=todo.pop()
                for candidate in (self._next(cell,d) for d in self.directions):
                    if self._inside(candidate) and candidate not in occupied and candidate not in seen:
                        seen.add(candidate);todo.append(candidate)
            distance=abs(point[0]-self.food[0])+abs(point[1]-self.food[1]) if self.food else 0
            options.append(((min(len(seen),len(self.imp)+5),-distance,self.rng.random()),direction))
        return max(options)[1] if options else self.imp_direction

    def step(self):
        if self.status!='playing':return False
        bot_direction=self._imp_turn()
        self.direction=self.pending or self.direction;self.pending=None;self.imp_direction=bot_direction
        player_head=self._next(self.player[0],self.direction);imp_head=self._next(self.imp[0],bot_direction)
        player_grows=player_head==self.food;imp_grows=imp_head==self.food
        occupied=set((self.player if player_grows else self.player[:-1])+(self.imp if imp_grows else self.imp[:-1]))
        head_on=player_head==imp_head or (player_head==self.imp[0] and imp_head==self.player[0])
        player_dead=head_on or not self._inside(player_head) or player_head in occupied
        imp_dead=head_on or not self._inside(imp_head) or imp_head in occupied
        self.ticks+=1
        if player_dead or imp_dead:
            self.status='draw' if player_dead and imp_dead else 'lost' if player_dead else 'won'
            self.message={'draw':'A mutual funeral. Call it a draw.','lost':'You crashed. The Imp has become a public nuisance.','won':'The Imp crashed. His obituary blames the architecture.'}[self.status]
            return True
        self.player=[player_head]+(self.player if player_grows else self.player[:-1])
        self.imp=[imp_head]+(self.imp if imp_grows else self.imp[:-1])
        if player_grows or imp_grows:self.food=self._new_food()
        if self.ticks>=self.limit or self.food is None:
            self.status='won' if len(self.player)>len(self.imp) else 'lost' if len(self.player)<len(self.imp) else 'draw'
            self.message=f'Time! You: {len(self.player)}. Imp: {len(self.imp)}. '+{'won':'Your victory. His nervous breakdown.','lost':'His victory speech has already exceeded the time limit.','draw':'A draw. He is demanding a recount.'}[self.status]
        else:self.message='Eat * to grow. Survive the other snake. Space pauses.'
        return True

    def ascii(self):
        cells={cell:'o' for cell in self.player};cells.update({cell:'x' for cell in self.imp})
        if self.food:cells[self.food]='*'
        cells[self.player[0]]='@';cells[self.imp[0]]='X'
        rows=[f'  YOU (@): {len(self.player):2}    IMP (X): {len(self.imp):2}',f'  TICKS LEFT: {max(0,self.limit-self.ticks):3}','','  +'+'-'*self.width+'+']
        rows += ['  |'+''.join(cells.get((x,y),' ') for x in range(self.width))+'|' for y in range(self.height)]
        rows += ['  +'+'-'*self.width+'+','',f'  RESULT: {self.status.upper()}']
        return '\n'.join(rows)


def make_game(kind,rng=None):
    if kind=='rps':return RockPaperScissors(rng)
    if kind=='snake':return SnakeVersus(rng)
    if kind=='casket':return CasketStack(rng)
    if kind=='signal':return HauntedSignal(rng)
    raise ValueError('Unknown arcade game')


def record_result(stats,game,recorded):
    """Exactly one cosmetic record per finished session; no satisfaction or credits."""
    if game.status not in {'won','lost','draw'} or game.id in recorded:return False
    recorded.add(game.id)
    stats.played+=1
    if game.status=='won':
        stats.wins+=1
        if game.kind=='signal':
            count=len(game.attempts)
            if stats.best_signal_guesses==0 or count<stats.best_signal_guesses:stats.best_signal_guesses=count
    elif game.status=='lost':stats.losses+=1
    else:stats.draws+=1
    return True
