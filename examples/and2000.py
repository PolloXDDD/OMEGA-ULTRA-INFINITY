"""Regenerate the long example with 2000 distinct Boolean inputs."""
from pathlib import Path
n=2000
lines=[f'aag {2*n-1} {n} 0 1 {n-1}',*(str(2*i) for i in range(1,n+1)),str(4*n-2)]
a=2
for i in range(2,n+1):
    lhs=2*(n+i-1)
    lines.append(f'{lhs} {max(a,2*i)} {min(a,2*i)}')
    a=lhs
Path(__file__).with_suffix('.aag').write_text('\n'.join(lines)+'\n')
