import numpy as np,os,sys; from PIL import Image; from lib import *
s=Sdf('glove'); pal=np.array([[.42,.2,.075],[.05,.04,.035],[.40,.27,.15],[.65,.55,.4],[.8,.74,.6],[.03,.03,.035],[.7,.66,.55],[.09,.05,.03]])
V={'dorsal':((.5,.0,.05),(0,0,1)),'thumb':((.05,-.02,.5),(1,0,0)),'finger':((-.4,.28,.1),(1,0,0)),'player':((.22,-.33,-.3),(1,0,0)),'inside':((-.35,-.3,.2),(1,0,0)),'pinky':((.15,.12,-.45),(1,0,0))}
im=[s.render(np.array(c)+np.array([0,-.05,0]),(.01,-.055,0),u,26,560,460,pal,2) for c,u in V.values()]
Image.fromarray(np.vstack([np.hstack(im[:3]),np.hstack(im[3:])])).save(B+'/glove.png')
