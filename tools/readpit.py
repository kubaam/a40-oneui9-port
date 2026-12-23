import os,sys; sys.path.insert(0,os.environ['WORK']+'/work')
from loke import *
l=Loke()
try: l.begin()
except (LokeError,serial.SerialException) as e:
    print('resume failed:',e)
    if not l.handshake(): sys.exit('no handshake, phone needs a fresh download mode')
    l.begin()
b=l.pit(); open(os.environ['WORK']+'/flash/a40.pit','wb').write(b); print('PIT',len(b))
for e in parse(b): print(e['id'],e['bin'],e['dev'],e['off'],e['cnt'],e['name'],e['file'],sep=' | ')
