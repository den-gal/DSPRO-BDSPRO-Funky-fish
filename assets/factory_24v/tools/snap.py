import numpy as np, sys
d=np.load("scene.npz",allow_pickle=True); H=d["height"]; x0,y0,s=d["axes"]
low=H<=72.6
mx=np.zeros_like(H)
for dj in (-2,-1,0,1,2):
    for di in (-2,-1,0,1,2):
        mx=np.maximum(mx,np.roll(np.roll(H,dj,0),di,1))
free=low&(mx>=70.0)
# not near anything taller: 4 cells (12 mm) clear around
blk=H>72.6
near=np.zeros_like(blk)
k=4
for dj in range(-k,k+1):
    for di in range(-k,k+1):
        near|=np.roll(np.roll(blk,dj,0),di,1)
ok=free&~near
for arg in sys.argv[1:]:
    x,y=map(float,arg.split(","))
    i,j=int(round((x-x0)/s)),int(round((y-y0)/s))
    J,I=np.nonzero(ok)
    dd=(I-i)**2+(J-j)**2; n=dd.argmin()
    print(arg,"->",round(x0+I[n]*s,1),round(y0+J[n]*s,1),"dist",round(float(np.sqrt(dd[n]))*s,1), "h",H[J[n],I[n]])
