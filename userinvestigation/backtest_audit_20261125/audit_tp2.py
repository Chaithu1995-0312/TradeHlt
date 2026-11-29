import os, runpy, dataclasses, sys
sys.path.insert(0, 'src')
from research.study import stack_walk
_g = stack_walk.geometry
stack_walk.geometry = lambda: dataclasses.replace(_g(), partial_fraction=0.0)   # TP2 only, no trail (research copy in memory)
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'audit_math.py'), encoding='utf-8').read()
src = src.replace("OUT/'pool_all_tf.csv'", "OUT/'pool_tp2only.csv'")
head = src.split("print('\\n== KELLY")[0]
exec(compile(head, 'audit_tp2_body', 'exec'), {'__file__': os.path.join(here, 'audit_math.py'), '__name__': 'tp2'})
