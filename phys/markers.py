import sys,klayout.rdb as rdb
from collections import Counter
r=rdb.ReportDatabase('check')
r.load(sys.argv[1])
c=Counter()
for item in r.each_item():
    name=r.category_by_id(item.category_id()).name()
    cell=r.cell_by_id(item.cell_id()).name()
    c[name]+=1
    if c[name]<=3:
        print(name,cell,*[v.to_s() for v in item.each_value()][:2])
print('Markers:', r.num_items(),dict(c))
sys.exit(1 if r.num_items() else 0)
