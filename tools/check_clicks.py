"""check_clicks.py ПАПКА... : ищет щелчки: всплески выше 9 кГц короче 2 мс, которые стоят не на сетке шестнадцатых и триолей."""
import sys,wave,glob,os,re,numpy as np
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../ui/snd.gd'),encoding='utf8').read(); BPM={k:int(v) for k,v in re.findall(r'"(\w+)": (\d+)',src.split('static var lists')[0])}
for d in sys.argv[1:]:
    for f in sorted(glob.glob(d+'/m_*.wav')):
        n=os.path.basename(f)[2:-4]
        if n not in BPM: continue
        w=wave.open(f); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).mean(1)/32768; X=np.fft.rfft(x); q=np.fft.rfftfreq(len(x),1/44100); h=np.fft.irfft(X*(q>9000),len(x))
        k=44; e=np.sqrt((h[:len(h)//k*k].reshape(-1,k)**2).mean(1)); b=np.maximum(np.roll(e,3),np.roll(e,-3)); bg=np.median(e)+1e-5; hit=np.where((e>4*b)&(e>6*bg)&(e>np.roll(e,1))&(e>=np.roll(e,-1)))[0]
        u=(hit*k/44100)/(60/BPM[n]); off=[t for t in u if min(abs(t*g-round(t*g))/g for g in (4,3,8,12))>.035]; print(f"{n:8} всплесков {len(hit):4}, не на сетке {len(off):4}")
