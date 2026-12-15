"""Z50 D4P1 compiler. Relative display-RGB fit, separate from physical calibration."""
import binascii, struct, json, hashlib
from pathlib import Path
import numpy as np
from fit_sectors import samples, _solve, predict as hue_only, HW

ROOT = Path(__file__).resolve().parent
Y = np.array([.2126,.7152,.0722])
T = np.vstack([Y,([0,0,1]-Y)/1.8556,([1,0,0]-Y)/1.5748])
TI = np.linalg.inv(T)
AX = np.array([32,64,128,192,224])/256.
K = np.linspace(0,1,17)
C = np.linspace(0,1,65)

def interp(x, curves):
    return np.column_stack([np.interp(x[:,i],C,curves[i]) for i in range(3)])

def sector(z, hs):
    y,u,v=z.T
    angle=np.arctan2(v,u)*(16/np.pi)
    j=np.floor(angle).astype(int)
    f=angle-j
    a,b,_,_,e,g=(hs[:,HW[j%32]]*(1-f)+hs[:,HW[(j+1)%32]]*f)/256.
    return np.column_stack((y+e*u+g*v,a*u+b*v,-b*u+a*v))

def finish(z, hs, gains):
    v=sector(z,hs)
    v[:,1:]*=np.interp(v[:,0],AX,gains)[:,None]
    return np.clip(v@TI.T,0,1)

def forward(x, profile):
    mat,curves,hs,gains=profile
    return finish(interp(x,curves)@T.T@mat.T,hs,gains)

def fit_gain(z, hs, target):
    v=sector(z,hs)
    w=np.stack([np.interp(v[:,0],AX,r) for r in np.eye(5)],axis=1)
    d=np.diff(np.eye(5),axis=0)
    a=((v[:,1:]@TI[:,1:].T)[:,:,None]*w[:,None,:]).reshape(-1,5)
    r=(target-v[:,0,None]).ravel()
    return np.linalg.solve(a.T@a+.5*d.T@d+.3*np.eye(5),a.T@r+.3).clip(.6,1.4)

def early(params):
    # Preserve neutral greys in the matrix. Curve differences carry casts.
    m=np.eye(3)
    m[:,1:]+=params[:6].reshape(3,2)
    knots=params[6:].reshape(3,17)
    return m,np.stack([np.interp(C,K,r) for r in knots])

def refine(x,target,p,hs,gain):
    # RGB derivatives are local to each channel, so 6 forward calls suffice
    # for the Jacobian of all 51 knots. Keep bounds and a smoothness prior.
    mat,cv=early(p)
    base=interp(x,cv)
    z=base@T.T
    f=lambda q: finish(q,hs,gain)
    out=f(z@mat.T)
    jac=[]
    for i in range(3):
        for j in [1,2]:
            h=z[:,j,None]*np.eye(3)[i]*.001
            jac.append(((f(z@mat.T+h)-f(z@mat.T-h))*500).ravel()[:,None])
    for i in range(3):
        h=(mat@T)[:,i]*.001
        g=(f(z@mat.T+h)-f(z@mat.T-h))*500
        w=np.stack([np.interp(x[:,i],K,r) for r in np.eye(17)],axis=1)
        jac.append((g[:,:,None]*w[:,None,:]).reshape(-1,17))
    J=np.column_stack(jac)
    R=np.diag([3.]*6+[.15]*51)
    D=np.kron(np.eye(3),np.diff(np.eye(17),2,axis=0))
    R[6:,6:]+=D.T@D*4
    prior=np.r_[np.zeros(6),np.tile(K,3)]
    step=np.linalg.solve(J.T@J+R+np.eye(57),J.T@(target-out).ravel()-R@(p-prior))
    p=p+.75*step
    p[:6]=p[:6].clip(-.15,.15)
    p[6:]=np.maximum.accumulate(p[6:].reshape(3,17).clip(0,1),axis=1).ravel()
    return p

def quantize(m,cv,hs,g):
    return np.rint(m*1024)/1024,np.rint(cv*4096)/4096,hs,np.rint(g*1024)/1024

def fit(x,y):
    # All candidates and model selection use training samples only.
    p=np.r_[np.zeros(6),np.tile(K,3)]
    hs=_solve(x,y)
    g=np.ones(5)
    best=(*early(p),hs,g)
    score=np.mean((forward(x,best)-y)**2)
    subset=np.random.default_rng(50).choice(len(x),4096,replace=False)
    for i in range(7):
        p=refine(x[subset],y[subset],p,hs,g)
        mat,cv=early(p)
        z=interp(x,cv)@T.T@mat.T
        dest=y@T.T
        dest[:,1:]/=np.interp(dest[:,0],AX,g)[:,None]
        hs=_solve(z@TI.T,dest@TI.T)
        g=fit_gain(z,hs,y)
        q=quantize(mat,cv,hs,g)
        err=np.mean((forward(x,q)-y)**2)
        if err<score:score,best=err,q
    return best

def encode(crc,profile):
    mat,cv,h,g=profile
    buf=b'D4P1'+crc
    for v,k in [(mat,1024),(cv,4096),(h,1),(g,1024)]:
        buf+=np.rint(v*k).astype('<i2').tobytes()
    buf+=b'\0\0'
    assert len(buf)==812
    return buf+struct.pack('<I',binascii.crc32(buf))

def decode(buf):
    if len(buf)!=816 or buf[:4]!=b'D4P1' or struct.unpack_from('<I',buf,812)[0]!=binascii.crc32(buf[:-4]):
        raise ValueError('bad D4P')
    a=np.frombuffer(buf,'<i2',402,8)
    return a[:9].reshape(3,3)/1024,a[9:204].reshape(3,65)/4096,a[204:396].reshape(6,32),a[396:401]/1024

def compile_one(path):
    data=path.read_bytes()
    x,y=samples(path)
    profile=fit(x,y)
    blob=encode(data[-4:],profile)
    check=decode(blob)
    for a,b in zip(profile,check):assert np.array_equal(a,b)
    val,ref=samples(path,np.random.default_rng(260).random((32768,3)))
    if data!=path.read_bytes():raise ValueError('Z3D changed')
    rms=lambda a:float(255*np.sqrt(np.mean((a-ref)**2)))
    pred=forward(val,check)
    base=hue_only(val,_solve(x,y))
    m,c,h,g=check
    return blob,dict(h32=rms(base),direct4=rms(pred),matrix=m.tolist(),gain=g.tolist(),
        p95_abs=float(np.percentile(np.abs(pred-ref)*255,95)),
        curve_max_delta=float(np.max(abs(c-C))),sha256=hashlib.sha256(blob).hexdigest())

def generate():
    out=ROOT/'out/direct'
    out.mkdir(exist_ok=True)
    records={}
    for p in [*sorted((ROOT/'card').glob('*.Z3D')),ROOT/'out/library/LUT01.Z3D']:
        blob,r=compile_one(p)
        records[p.name]=r
        (out/(p.stem+'.D4P')).write_bytes(blob)
        print(p.name,round(r['h32'],3),round(r['direct4'],3),flush=True)
    (ROOT/'report/direct-fit.json').write_text(json.dumps(dict(
        model='Relative full-range BT.709, RGB65 then YCC matrix, HS and Y2C. No camera calibration.',
        validation='32768 random RGB, seed 260, RMSE 0..255',profiles=records),indent=2))

if __name__=='__main__':
    import sys
    if len(sys.argv)==1: generate()
    else:
        for file in sys.argv[1:]:
            p=Path(file)
            if p.suffix.upper()!='.Z3D':raise ValueError('Pass .Z3D')
            blob,r=compile_one(p)
            p.with_suffix('.D4P').write_bytes(blob)
            print(p.name,r)
