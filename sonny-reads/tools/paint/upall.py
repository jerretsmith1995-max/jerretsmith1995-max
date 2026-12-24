# sharpen finished paintings once each: python upall.py pattern...
import sys,glob
from up import *
for p in sys.argv[1:]:
    for f in sorted(glob.glob(S+'paint/out/'+p)):
        o=S+'paint/up/'+os.path.basename(f)
        if not os.path.exists(o):up(Image.open(f)).save(o)
