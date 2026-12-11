"""Check whole-path validation against a crossing-only improvement."""
from itertools import combinations, permutations
from pathlib import Path
import subprocess

BLOCKS = """01234012304123 02143021034210324 3104231024310213402130421 412301423012430120341203142031240312043120134201324013204132014320102341023140 24130214 042130241 0324103214032104 314023104 02413 21043210""".split()

def overlap(a,b):
    return max(i for i in range(5) if a.endswith(b[:i]))

def render(moves):
    nxt = list(range(1,len(BLOCKS)+1))
    for a,b,c in moves:
        nxt[a-1],nxt[b-1],nxt[c-1] = b,c,a
    path=[]; p=0
    while p<len(BLOCKS) and p not in path:
        path.append(p)
        p=nxt[p]
    if len(path)<len(BLOCKS):return None
    return BLOCKS[0]+''.join(BLOCKS[y][overlap(BLOCKS[x],BLOCKS[y]):] for x,y in zip(path,path[1:]))

def verify(word, length):
    assert len(word)==length
    assert {word[i:i+5] for i in range(len(word)-4) if len(set(word[i:i+5]))==5}=={''.join(p) for p in permutations('01234')}

def test():
    verify(render([]),189)
    assert render([(2,6,8),(4,7,9)]) is None
    verify(render([(1,3,5),(2,6,8),(4,7,9)]),153)
    rows=[]
    for a,b,c in combinations(range(1,10),3):
        old=sum(overlap(BLOCKS[i-1],BLOCKS[i]) for i in (a,b,c))
        new=[overlap(BLOCKS[i-1],BLOCKS[j]) for i,j in zip((a,b,c),(b,c,a))]
        gain=sum(new)-old
        if gain>0:
            rows.append(' '.join(map(str,(gain,a*100,a*100+1,b*100,b*100+1,c*100,c*100+1,*new))))
    src='\n'.join(rows)+'\n'
    exe=str(Path(__file__).resolve().with_name('crossing'))
    for trials in (0,8):
        out=subprocess.run([exe,'0',str(trials)],input=src,text=True,check=True,capture_output=True)
        chosen=[list(map(int,x.split())) for x in out.stdout.splitlines()]
        chosen_moves=[tuple(y//100 for y in x[1:7:2]) for x in chosen]
        word=render(chosen_moves)
        verify(word,189-sum(x[0] for x in chosen))
        if trials==0:assert len(word)==153
        print('exact' if not trials else 'greedy',len(word),out.stderr.strip())
if __name__=='__main__':test()
