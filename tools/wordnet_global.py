from collections import defaultdict
from zipfile import ZipFile
import re
class WN:
 def __init__(self,path):
  self.nodes={};self.children=defaultdict(set);self.index={};self.tags=defaultdict(int)
  with ZipFile(path) as z:
   for part, pos in [('noun','n'),('verb','v'),('adj','a'),('adv','r')]:
    for line in z.read('wordnet/data.'+part).decode('ascii').splitlines():
     if line.startswith(' '):continue
     f=line.split('|')[0].split()
     if not f:continue
     ident=pos+f[0];n=int(f[3],16);words=f[4:4+n*2:2];p=4+n*2
     self.nodes[ident]=(words,line.split('|',1)[1].strip() if '|' in line else '')
     for i in range(int(f[p])):
      sym,off,pp,src=f[p+1+i*4:p+5+i*4]
      if sym in ('@','@i'): self.children[pp+off].add(ident)
    for line in z.read('wordnet/index.'+part).decode('ascii').splitlines():
     if line.startswith(' '):continue
     f=line.split()
     if not f:continue
     n=int(f[2]);self.index[(f[0],pos)]=[pos+x for x in f[-n:]]
   for line in z.read('wordnet/index.sense').decode('ascii').splitlines():
    key,off,n,c=line.split()
    s=key.split('%');pos={'1':'n','2':'v','3':'a','4':'r','5':'a'}[s[1][0]]
    self.tags[s[0],pos+off]+=int(c)
 def root(self,key):
  w,p,n=key.rsplit('.',2)
  return self.index[(w,p)][int(n)-1]
 def descendants(self,key):
  root=self.root(key);seen=set();todo=list(self.children[root])
  while todo:
   x=todo.pop()
   if x in seen:continue
   seen.add(x);todo.extend(self.children[x])
  return sorted(seen)
if __name__=='__main__':
 import sys
 wn=WN('build/phase12/wordnet.zip')
 for w in sys.argv[1:]:
  for n,k in enumerate(wn.index.get((w,'n'),[]),1):
   root=w+'.n.'+str(n); count=len(wn.descendants(root))
   print(root,count,wn.nodes[k][1][:130])
