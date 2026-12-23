# вертикальная 3:4 обложка из ролика 360: белый фон продолжаем, крупные планы кадрируем
import sys,subprocess,numpy as np
a=sys.argv[1]; src=f'lego/{a}/{a}_360.mp4'; out=f'ozon/{a}_cover.mp4'
w,h=320,180
raw=subprocess.run(['ffmpeg','-v','error','-i',src,'-an','-vf',f'scale={w}:{h}','-pix_fmt','rgb24','-f','rawvideo','-'],capture_output=True).stdout
F=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3); n=len(F)
G=F.mean(3)
d=np.abs(np.diff(G[:, ::2, ::2],axis=0)).mean((1,2))
cuts=[0]
for i in range(1,len(d)-1):
    nb=np.median(np.r_[d[max(0,i-6):i],d[i+1:i+7]])
    if d[i]>6 and d[i]>3.5*nb+1 and i+1-cuts[-1]>8: cuts.append(i+1)
cuts.append(n)
bg=int(np.median(F[:,2:10,2:10]))
parts=[];info=[]
sl=1.0 if n/25>=8.2 else 8.4/(n/25)
fl=[]
for k,(s,e) in enumerate(zip(cuts,cuts[1:])):
    m=(F[s:e].min(3)<bg-14).any(0)
    ys,xs=np.where(m)
    if len(xs)==0: x0,x1,y0,y1=0,w-1,0,h-1
    else: x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
    edge=x0<=1 or x1>=w-2 or y0<=1 or y1>=h-2
    if not edge:
        cx=(x0+x1)/2*4; cy=(y0+y1)/2*4
        W=max((x1-x0+1)*4*1.10,(y1-y0+1)*4*1.10*.75); W=min(max(W,480),1280); H=W*4/3
        c=f'pad=1280:2400:0:840:color=0x{bg:02x}{bg:02x}{bg:02x}'
        W=int(W//2*2);H=int(H//2*2); X=int(min(max(cx-W/2,0),1280-W)); Y=int(840+cy-H/2)
        f=f'{c},crop={W}:{H}:{X}:{Y}'; info.append('fit')
    else:
        wt=(F[s:e].min(3)<bg-14).mean((0,1)); cx=(wt*np.arange(w)).sum()/max(wt.sum(),1e-6)*4
        X=int(min(max(cx-270,0),740)); f=f'crop=540:720:{X}:0'; info.append('crop')
    fl.append(f'[0:v]trim=start_frame={s}:end_frame={e},setpts=(PTS-STARTPTS)*{sl:.4f},scale=1280:720,{f},scale=1080:1440:flags=lanczos,setsar=1[v{k}]')
K=len(fl)
g=';'.join(fl)+';'+''.join(f'[v{k}]' for k in range(K))+f'concat=n={K}:v=1:a=0,fps=25,format=yuv420p[o]'
subprocess.run(['ffmpeg','-v','error','-y','-threads','2','-i',src,'-filter_complex',g,'-map','[o]','-c:v','libx264','-preset','veryfast','-crf','21','-threads','2','-movflags','+faststart',out],check=True)
if n/25<8:
    subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-an','-vf',f'setpts=PTS*{sl:.4f},fps=25','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-threads','2','-movflags','+faststart',f'ozon/{a}_360_ozon.mp4'],check=True)
print(a,n,cuts,info,bg,round(sl,2),flush=True)
