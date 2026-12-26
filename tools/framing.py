"""Camera coverage and lower 30 percent luminance. Use on a current 9:16 stand or on a same-timing export. Darkness flags request visual inspection only."""
from pathlib import Path
import sys, json, math
import cv2 as cv
import batata, stand

def bounds(film):
    W,H=film.size
    for shot in film.shots.values():
        bases=[p for p in shot['spec'].get('plates',[]) if 'file' in p]
        if not bases or shot['take']: raise ValueError('Expected a painted shot: '+shot['id'])
        h,w=film.layer(shot,bases[0]['file']).shape[:2]
        for n in range(shot['from'],shot['to']):
            base=next((p for p in bases if p.get('f',shot['from'])<=n<p.get('until',shot['to'])),None)
            if not base: yield [shot['id'],n,'missing base'];continue
            inv=cv.invertAffineTransform(film.placed(shot,base,n,w,h))
            margin=min(min(x,y,w-1-x,h-1-y) for x,y in (inv @ [u,v,1] for u in (0,W-1) for v in (0,H-1)))
            if not math.isfinite(margin) or margin < -.01: yield [shot['id'],n,round(float(margin),2)]

def levels(frame):
    band=cv.cvtColor(frame[7*len(frame)//10:],cv.COLOR_BGR2GRAY)
    return float(band.mean()),float((band<=12).mean())

def measure(folder,path):
    tl=batata.load(folder/'timeline.json'); cap=cv.VideoCapture(str(path)); by={}; total=0; light=dark=0
    try:
        if abs(cap.get(cv.CAP_PROP_FPS)-tl['fps'])>.01: raise ValueError('fps mismatch')
        for shot in tl['shots']:
            if total!=shot['from']:raise ValueError('timeline gap')
            values=[]
            for n in range(shot['from'],shot['to']):
                ok,im=cap.read()
                if not ok or list(im.shape[1::-1])!=list(tl['size']):raise ValueError(f'bad frame {n}')
                mean,fraction=levels(im);light+=mean;dark+=fraction;total+=1;values.append((mean,fraction,n))
            by[shot['id']]={'mean':round(sum(x for x,y,n in values)/len(values),2),'dark_fraction':round(sum(y for x,y,n in values)/len(values),4),'dimmest':min(values)[2],'worst_fraction':round(max(y for x,y,n in values),4)}
        if total!=tl['total'] or cap.read()[0]:raise ValueError('length mismatch')
    finally:cap.release()
    return dict(movie=path.name,sha256=batata.sha(path),frames=total,lower_mean=round(light/total,2),lower_fraction_at_most_12=round(dark/total,4),inspect=[k for k,v in by.items() if v['worst_fraction']>.8],shots=by)

if __name__=='__main__':
    d=Path(sys.argv[1]); film=stand.Film(d); out=Path(sys.argv[2]); report={'stand_sha256':batata.sha(d/'stand.json'),'episode_sha256':batata.sha(d/'episode.json'),'checked':film.tl['total'],'outside':list(bounds(film)),'movies':[measure(d,d/name) for name in sys.argv[3:]]}
    with out.open('x',encoding='utf8') as f:json.dump(report,f,indent=2)
    print(out,len(report['outside']),'outside;',[(m['movie'],m['lower_mean'],m['lower_fraction_at_most_12'],m['inspect']) for m in report['movies']]);sys.exit(bool(report['outside']))
