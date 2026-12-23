import sys, cv2, numpy as np
A=sys.argv[1]; import os; N=len([f for f in os.listdir(A+"/png") if f.startswith("p")]); fr=[cv2.imread(f'{A}/png/p{i:04d}.png') for i in range(N)]; print('missing',[i for i,f in enumerate(fr) if f is None][:20])
def sheet(name, ids, w=320, c=6):
    h=180; S=np.zeros((-(-len(ids)//c)*h,c*w,3),np.uint8)
    for k,i in enumerate(ids):
        im=cv2.resize(fr[i],(w,h),interpolation=cv2.INTER_AREA); cv2.putText(im,str(i),(6,18),0,.5,(0,255,255),1); y,x=divmod(k,c); S[y*h:y*h+h,x*w:x*w+w]=im
    cv2.imwrite(f'{A}/{name}.png',S)
k=N//100; sheet('s1',range(0,N//2,k)); sheet('s2',range(N//2,N,k))
d=[float(np.abs(fr[i].astype(int)-fr[i-1]).mean()) for i in range(1,N)]; m=[float(f.mean()) for f in fr]
out=[]
for i in range(2,N-2):
    n=np.median([d[j] for j in range(max(0,i-6),min(N-1,i+5))])
    if d[i-1]>2.6*n+4: out.append((i,round(d[i-1],1),round(n,1)))
print('jumps',out); print('flicker',[(i,round(m[i]-(m[i-1]+m[i+1])/2,1)) for i in range(1,N-1) if abs(m[i]-(m[i-1]+m[i+1])/2)>5])
