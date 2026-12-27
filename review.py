"""Read-only local CSV analysis. All output is replaceable presentation data."""
from pathlib import Path
import csv, re, sys, math, os
from datetime import datetime
from statistics import median, pstdev
from bisect import bisect_left
GAP=1.5

def analyze(samples):
    if len(samples)<5:return
    t,w=zip(*samples)
    if any(b<a for a,b in zip(t,t[1:])):return
    # A sustained large loss ends the weighing interval. Ignore isolated spikes.
    last=len(w)-1
    lifted=False
    for i in range(1,last):
        if w[i-1]-w[i]<5:continue
        base=median(w[max(0,i-5):i])
        if base<5 or median(w[i:min(i+6,last+1)])>base-5:continue
        if any(x>=base-1 for x in w[i:bisect_left(t,t[i]+1.5)]):continue
        last=i-1
        while last>0 and w[last]>base+.25:last-=1
        lifted=True
        break
    # Group overlapping rises. A single jump, drift or rebound is not a pour.
    groups=[]
    for i in range(1,last+1):
        if w[i]-w[i-1]<.075:continue
        a=i-1
        end=min(last,bisect_left(t,t[a]+.85))
        for j in range(i+1,end+1):
            gain=w[j]-w[a]
            if gain<.85:continue
            steps=[w[k]-w[k-1] for k in range(i,j+1)]
            if sum(x>.075 for x in steps)<3 or max(steps)>.83*gain or min(steps)<-.3:continue
            if not groups or t[a]-t[groups[-1][1]]>=GAP:
                groups.append([a,j])
            else:groups[-1][1]=max(j,groups[-1][1])
            break
    pours=[]
    for n,(a,j) in enumerate(groups):
        limit=groups[n+1][0] if n+1<len(groups) else last
        # Ignore small tremors leading into real flow and locate the settled end.
        while a+1<j and w[a+1]-w[a]<.21 and w[min(j,a+2)]-w[a]<.4:a+=1
        stop=min(limit,bisect_left(t,t[j]+1.2))
        level=median(w[min(stop,bisect_left(t,t[j]+.4)):stop+1])
        b=j
        while b<stop and w[b]<level-.045:b+=1
        while b>j and w[b-1]>=level-.045:b-=1
        amount=w[b]-w[a]
        if amount<.85 or t[b]<=t[a]:continue
        mid=bisect_left(t,(t[a]+t[b])/2,a,b)
        mid=min(b-1,max(a+1,mid))
        def rate(l,r):return (w[r]-w[l])/max(.001,t[r]-t[l])
        flows=[]
        for k in range(a,b):
            h=bisect_left(t,t[k]+.85,k,b+1)
            if h<=b and 0<=rate(k,h)<25:flows.append(rate(k,h))
        noisy=any(w[k]-w[k-1]<-1 or w[k]-w[k-1]>max(5,35*(t[k]-t[k-1])) for k in range(a+1,b+1))
        pours.append(dict(start=t[a],end=t[b],water=amount,total=w[b],avg=rate(a,b),
                          first=rate(a,mid),second=rate(mid,b),sd=pstdev(flows) if len(flows)>1 else 0,noise=int(noisy)))
    if not pours:return
    for i,p in enumerate(pours):
        p['wait']=max(0,(pours[i+1]['start'] if i+1<len(pours) else t[last])-p['end'])
    # Representative flow per time bin for an overview. Clip motion artefacts.
    graph=[]
    for k in range(120):
        start=t[0]+(t[last]-t[0])*k/120
        a=bisect_left(t,start,0,last+1)
        b=min(last,bisect_left(t,start+(t[last]-t[0])/120,a,last+1))
        graph.append(round(min(15,max(0,(w[b]-w[a])/max(.001,t[b]-t[a]))),1))
    return pours, lifted, t[last], graph

def cup(path,confirmed):
    if not re.fullmatch(r'\d{8}-\d{6}-\d+\.csv',path.name):return
    stamp=datetime.strptime(path.name[:15],'%Y%m%d-%H%M%S')
    points=[]
    dose=0
    with path.open(encoding='utf-8-sig',newline='') as fd:
        for r in csv.DictReader(fd):
            elapsed=float(r['elapsed_s'])
            weight=float(r['weight_g'])
            if not (math.isfinite(elapsed) and math.isfinite(weight)):continue
            if r.get('dose_g'):dose=float(r['dose_g'])
            points.append((elapsed,weight))
    result=analyze(points)
    if not result:return
    rows,lift,finish,graph=result
    if not 0<dose<=200:dose=0
    kind=2 if lift and path.stem in confirmed else 1 if lift else 0
    data=[stamp.strftime('%Y-%m-%d %H:%M:%S'),str(dose),str(kind),f'{finish:.3f}',str(len(rows))]
    for row in rows:
        data.extend(f'{row[k]:.4f}' for k in ('start','end','water','total','avg','wait','first','second','sd','noise'))
    data.extend(map(str,graph))
    return ' '.join(data)

def build(log,skin):
    notes=skin/'review-lifts.txt'
    confirmed=set(notes.read_text('ascii').split()) if notes.is_file() else set()
    rows=[]
    for path in sorted(log.glob('*.csv'),reverse=True):
        try:
            if path.is_symlink():continue
            text=cup(path,confirmed)
            if text:rows.append(text)
        except (OSError,ValueError,KeyError,TypeError,csv.Error,OverflowError):
            continue
    temp=skin/('review-'+str(os.getpid())+'.tmp')
    temp.write_text('\n'.join(rows),encoding='ascii')
    os.replace(temp,skin/'review.dat')

if __name__=='__main__':
    build(Path(__file__).resolve().parent/'records',Path(sys.argv[1]))
