"""Pure, offline audit logic. No external service calls."""
from datetime import datetime, timezone
import math,statistics

def integer(v, low=0, high=10**12):
    if type(v) is not int or not low<=v<=high: raise ValueError("invalid integer")
    return v

def number(v, low, high):
    if type(v) not in (int,float) or not low<=v<=high or not math.isfinite(v): raise ValueError("invalid number")
    return v

def sequence(v, limit=10000):
    if not isinstance(v,list) or len(v)>limit: raise ValueError("invalid list")
    return v

def label(v):
    if not isinstance(v,str) or not v.strip() or len(v)>256: raise ValueError("invalid identifier")
    return v

def digest(v):
    if not isinstance(v,str) or len(v)!=64 or any(c not in "0123456789abcdef" for c in v): raise ValueError("invalid SHA256")
    return v

def instant(v):
    if not isinstance(v,str): raise ValueError("invalid timestamp")
    t=datetime.fromisoformat(v.replace("Z","+00:00"))
    if t.tzinfo is None: raise ValueError("timezone required")
    return t.astimezone(timezone.utc)


def frame_rows(rows, size=None, limit=1800):
    rows=sequence(rows,limit)
    if not rows: raise ValueError("empty frames")
    if not isinstance(rows[0],list): raise ValueError("invalid frame")
    n=len(rows[0]) if size is None else size
    if not 1<=n<=65536: raise ValueError("invalid frame size")
    if n*len(rows)>2000000: raise ValueError("too many pixels")
    for f in rows:
        if not isinstance(f,list) or len(f)!=n or any(type(x) is not int or not 0<=x<=255 for x in f):
            raise ValueError("invalid pixels")
    return rows

def pcm(s):
    if not isinstance(s,list) or not 1<=len(s)<=1440000 or any(type(x) is not int or not -32768<=x<=32767 for x in s):
        raise ValueError("invalid PCM")
    return s
def audit(d):
    frames=frame_rows(d["frames"]); fps=number(d["fps"],1,120)
    cut=number(d.get("cut_threshold",90),1,255)
    low=integer(d.get("min_shot_ms",500),0,30000);high=integer(d.get("max_shot_ms",8000),max(1,low),120000)
    points=[0]
    for i,(a,b) in enumerate(zip(frames,frames[1:]),1):
        if statistics.fmean(abs(x-y) for x,y in zip(a,b))>=cut: points.append(i)
    points.append(len(frames))
    durations=[round((b-a)*1000/fps) for a,b in zip(points,points[1:])]
    flags=[i for i,v in enumerate(durations) if not low<=v<=high]
    return {"cut_frames":points[1:-1],"shot_durations_ms":durations,"needs_review":bool(flags),"flagged_shots":flags}

from media_io import decode_frames,decode_audio,probe,ffjson,local_file

def from_media(path,reference=None):
    return {"frames":decode_frames(path,32,32,fps=10,max_frames=300),"fps":10,"cut_threshold":90,"min_shot_ms":500,"max_shot_ms":8000}
