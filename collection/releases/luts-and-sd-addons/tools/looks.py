"""Original display-referred creative transforms for the Z50 lab. Red-fast CUBE."""
from pathlib import Path
import numpy as np
from pack_cube import pack
ROOT=Path(__file__).resolve().parent
LOOKS={'IRVIBES':'INFRARED VIBES','NORDIC':'NORDIC PORTRAIT','EMBER':'AMBER DUSK','SILVER':'SILVER MONO'}

def grade(name,rgb):
    r,g,b=np.moveaxis(rgb,-1,0)
    y=.2126*r+.7152*g+.0722*b
    lum=y[...,None]
    chroma=rgb-lum
    tone=lambda val,s:val+s*val*(1-val)*(2*val-1)
    if name=='IRVIBES':
        # False colour foliage. Visible RGB cannot recover infrared radiation.
        foliage=np.clip((g-.75*r-.25*b)*3.2,0,1)
        foliage=(foliage**2*(3-2*foliage))[...,None]
        sky=np.clip((b-r)*1.6,0,1)[...,None]
        crimson=np.stack((.55+.45*g,.09+.45*r,.23+.50*b),axis=-1)
        out=tone(lum,.33)+chroma*.8+sky*np.array([-.07,.04,.04])
        out=out*(1-foliage)+crimson*foliage
    elif name=='NORDIC':
        # Warm midtones, subdued yellow-green, cooler shadows and a soft shoulder.
        skin=np.clip((r-b)*2.0,0,1)[...,None]
        greens=np.clip((g-r)*1.8,0,1)[...,None]
        out=.012+.975*tone(lum,.17)+chroma*(.94+.04*skin-.12*greens)
        out+=lum*(1-lum)*(np.array([.10,.013,-.045])*(.5+skin)+
                           np.array([-.09,.015,.115])*(1-lum)**2)
    elif name=='EMBER':
        out=.024+.944*tone(lum,.38)+.88*chroma
        out+=lum*(1-lum)*(np.array([-.26,.09,.21])*(1-lum)+np.array([.35,.04,-.32])*lum)
    elif name=='SILVER':
        v=.32*r+.59*g+.09*b
        out=.013+.977*tone(v[...,None],.55)*np.ones(3)
    else:raise ValueError(name)
    return np.clip(out,0,1)

def generate():
    folder=ROOT/'looks'
    folder.mkdir(exist_ok=True)
    b,g,r=np.indices((33,33,33))/32.
    rgb=np.stack((r,g,b),axis=-1)
    for name,title in LOOKS.items():
        src=folder/(name+'.cube')
        with src.open('w',encoding='ascii',newline='\n') as f:
            f.write(f'TITLE "{title}"\nLUT_3D_SIZE 33\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
            np.savetxt(f,grade(name,rgb).reshape(-1,3),fmt='%.8f')
        (ROOT/'card'/(name+'.Z3D')).write_bytes(pack(src))
if __name__=='__main__':generate()

