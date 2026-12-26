"""check_music.py ПАПКА : громкость и доли частот каждого трека, чтобы инструменты не тонули в басе."""
import sys,wave,glob,os,numpy as np
for f in sorted(glob.glob(sys.argv[1]+'/m_*.wav')):
    w=wave.open(f); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768; m=x.mean(1); P=np.abs(np.fft.rfft(m))**2; q=np.fft.rfftfreq(len(m),1/44100); T=P.sum()
    b=[P[(q>=a)&(q<z)].sum()/T*100 for a,z in((0,120),(120,500),(500,2000),(2000,6000),(6000,22000))]; print(f"{os.path.basename(f):13} {len(m)/44100:5.1f} rms {np.sqrt((x**2).mean()):.3f} peak {np.abs(x).max():.2f} | "+' '.join(f'{v:5.1f}' for v in b))
