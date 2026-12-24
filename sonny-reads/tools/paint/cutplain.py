import sys
from cut import *
from multiprocessing import Pool
def go(l):
    creature(f'{l}-plain_s3',A+f'{l}-plain.webp',like=S+f'in/{l}.png',grow=2)
with Pool(4) as P:P.map(go,'abcdefghijklmnopqrstuvwxyz')
