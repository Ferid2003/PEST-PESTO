"""Combine clean MP4 clips. Add synthesized sound and label the three-action reel."""
import subprocess, tempfile
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io.wavfile import write
folder=Path(__file__).resolve().parent
rate=48000
rng=np.random.default_rng(7)
mix=np.zeros((rate*214//30,2))
def sound(frame,dur,lo,hi,level,attack,decay,pan=0,air=False):
    a=round(rate*frame/30)
    t=np.arange(min(round(dur*rate),len(mix)-a))/rate
    u=t/dur
    env=np.minimum(t/attack,1)**1.4*np.exp(-decay*t)*np.minimum(1,(dur-t)*35)
    if air:
        sos=signal.butter(2,[lo,hi],fs=rate,btype='bandpass',output='sos')
        y=signal.sosfilt(sos,rng.normal(size=len(u)))
        y=y/(2.8*np.std(y))
    else:
        phase=np.cumsum(hi+(lo-hi)*(1-u)**3)*2*np.pi/rate
        y=np.sin(phase+.12*np.sin(phase*1.998))+.16*np.sin(phase*2.013)
    mix[a:a+len(t)]+=np.outer(y*env*level,[1-pan,1+pan])
# Soft fabric and a distant two-note voice for the eye.
for n,d,p in [(8,.76,-.22),(51,.62,.18),(79,.91,.16),(148,.4,-.1),(160,.37,-.34),(171,.51,-.29),(194,.45,-.12)]:
    sound(n,d,170,1700,.16,.22,4,p,True)
    sound(n,d,45,280,.29,.21,4,p,True)
for n in [16,54,79,159]:
    sound(n,.24,420,102,.05,.024,18,.1)
    sound(n,.21,650,2850,.098,.021,25,.07,True)
for n,k in [(20,146.8),(54,110)]:
    sound(n,1.3,k*.6,k,.097,.28,2.4,-.14)
    sound(n,1.12,k*1.7,k*2,.034,.32,2,.22)
# Compressed amber pulse and a short glassy tail.
sound(119,.87,198,43,.83,.003,6)
sound(119,.45,2100,79,.22,.001,21)
sound(119,.53,72,970,.71,.003,7,0,True)
sound(119,.28,1300,8100,.27,.001,21,0,True)
for k,p in [(587,-.29),(879,.31),(1176,-.13)]:
    sound(120,.72,k*1.75,k,.074,.012,6,p)
sound(129,.38,96,44,.16,.025,11)
# Short, dry percussive accents from the glove, shell and wrist.
def accent(f,level,pitch,pan):
    t=148+f
    sound(t,.14,450*pitch,115*pitch,.33*level,.001,35,pan)
    sound(t,.1,730,7300,.55*level,.0006,55,pan,True)
    sound(t+.31,.08,1100,4900,.29*level,.002,58,pan,True)
    for k in (803,1427,2203):
        sound(t+.08,.15,k*pitch,k*pitch*.98,.045*level,.0013,34,pan)
    sound(t+.64,.18,60,520,.37*level,.004,23,pan,True)
for args in [(9,.49,.8,-.1),(12,1,1.3,-.17),(14,.64,1,-.23),
             (23,.39,.86,-.4),(26,.34,1.38,-.37),(37,.45,1.58,-.12),
             (40,1.32,.82,-.04),(41.65,.85,1.3,-.04),(46,.32,1.24,-.14),
             (57,.77,.78,-.18),(59,.37,1.06,-.1)]:
    accent(*args)
sound(161,.21,670,3200,.34,.029,11,-.19,True)
sound(173,.38,120,1650,.39,.16,4,-.31,True)
sound(184,.16,460,3700,.28,.09,7,-.14,True)
sound(188,.42,182,54,.36,.003,10)
sound(189,.56,89,145,.13,.033,6,.12)
sound(190,.42,319,438,.043,.039,6,.21)
sound(201,.31,90,940,.29,.12,6,-.2,True)
for t,gain in [(.063,.13),(.112,.097),(.19,.064),(.26,.044)]:
    n=int(t*rate)
    mix[n:]+=mix[:-n,::-1]*gain
mix[-4800:]*=np.linspace(1,0,4800)[:,None]
mix=np.tanh(1.38*mix)
pcm=(mix*(27400/np.max(np.abs(mix)))).astype('int16')
font='/usr/share/fonts/truetype/dejavu/DejaVuSans'
names=['Inspect','Recoil','Reload']
filters=['[2:v]fps=30[reload];[0:v][1:v][reload]concat=n=3:v=1:a=0,drawbox=x=46:y=43:w=4:h=44:c=0xff6727:t=fill',
         f"drawtext=fontfile={font}Mono.ttf:text='V E S P E R    /    0 7':fontsize=13:fontcolor=0xc9ccd1:x=64:y=43"]
for i,(a,b) in enumerate([(0,113),(114,147),(148,213)]):
    filters.append(f"drawtext=fontfile={font}-Bold.ttf:text='{names[i].upper()}':fontsize=25:fontcolor=0xfff6df:x=63:y=68:enable='between(n,{a},{b})'")
with tempfile.TemporaryDirectory() as tmp:
    wav=Path(tmp)/'fx.wav'
    write(wav,rate,pcm)
    files=[arg for name in names for arg in ['-i',folder/f'Vesper_{name}.mp4']]
    subprocess.run(['ffmpeg','-v','error','-y',*files,'-i',wav,'-filter_complex',','.join(filters)+'[v]',
        '-map','[v]','-map','3:a','-c:a','aac','-b:a','192k','-c:v','libx264','-preset','veryfast',
        '-threads','2','-crf','15','-movflags','+faststart',folder/'Vesper_Actions.mp4'],check=True)

    # Standalone action with synchronized effects and no overlay.
    write(wav,rate,pcm[148*rate//30:])
    subprocess.run(['ffmpeg','-v','error','-y','-i',folder/'Vesper_Reload.mp4','-i',wav,
        '-map','0:v','-map','1:a','-c:a','aac','-b:a','192k','-c:v','copy',
        '-movflags','+faststart',folder/'Vesper_Reload_SFX.mp4'],check=True)

    # Loop from the middle of Hold so its matching end poses touch Reload.
    write(wav,rate,np.pad(pcm[148*rate//30:],((rate,rate),(0,0))))
    player=('[0:v]split=2[a][b];'
            '[a]trim=start_frame=60:end_frame=120,setpts=PTS-STARTPTS[before];'
            '[b]trim=start_frame=0:end_frame=60,setpts=PTS-STARTPTS[after];'
            '[before][1:v][after]concat=n=3:v=1:a=0[v]')
    subprocess.run(['ffmpeg','-v','error','-y','-i',folder/'Vesper_Hold.mp4',
        '-i',folder/'Vesper_Reload.mp4','-i',wav,'-filter_complex',player,
        '-map','[v]','-map','2:a','-r','60','-c:a','aac','-b:a','192k','-c:v','libx264',
        '-preset','veryfast','-threads','2','-crf','15','-movflags','+faststart',
        folder/'Vesper_Player.mp4'],check=True)

    # Play every rendered subframe at 30 fps for a silent half-speed review.
    subprocess.run(['ffmpeg','-v','error','-y','-i',folder/'Vesper_Reload.mp4',
        '-vf','setpts=2*PTS','-r','30','-an','-c:v','libx264','-preset','veryfast',
        '-threads','2','-crf','15','-movflags','+faststart',folder/'Vesper_Reload_Slow.mp4'],check=True)
