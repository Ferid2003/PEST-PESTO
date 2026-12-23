"""Valley ground height in plan metres (north +y). Copied from Unreal/Content/Python/valley.py so buildings sit on the same ground."""
import math
from math import sin, cos, sqrt


def smooth(z):
    t=max(0,min(1,z));return t*t*(3-2*t)


def shore(x):
    return -110-min(170,max(abs(x)-25,0)**1.29*.35)+smooth((abs(x)-20)/28)*(8*sin(x/11)+4*cos(x/5))


def noise(x,y):
    i=math.floor(x);j=math.floor(y)
    a=smooth(x-i);b=smooth(y-j)
    def rand(p,q):
        n=sin(p*43.53+q*127.1)*43758.5453
        return n-math.floor(n)
    return ((1-a)*rand(i,j)+a*rand(i+1,j))*(1-b)+((1-a)*rand(i,j+1)+a*rand(i+1,j+1))*b


def H(x,y):
    d=y-shore(x)
    if d<-9:return -9
    # Keep the footprint flat. Begin both ramps outside the graded bench masks.
    west=smooth((abs(x)-136)/103)
    start=89+33*(1-smooth((abs(x)-12)/36))
    north=smooth((y-start)/(215-start))
    edge=west+north-west*north
    h=(1.25*sin(x*.077)+1.75*cos(y*.095)+.5*sin(.2*x+.19*y))*smooth(max((abs(x)-80)/49,(y-37)/57,(-y-32)/40))*smooth((abs(x)-4)/43)
    h+=7*smooth((x-22)/40)*smooth((y-26)/32)
    if edge>0:
        cliff=24+34*noise(x/83,y/106)+16*noise(x/38,y/35)+5*noise(x/16,y/13)+1.6*noise(x/6,y/7)
        gorge=(x-17*sin((y-110)/50))/(24+.16*max(0,y-100))
        h+=edge*cliff*(1-.72*math.exp(-gorge*gorge)*smooth((259-y)/96))
    # Blend to graded carry routes and two level vineyard benches.
    h*=1-smooth((x+136)/10)*smooth((127-x)/10)*smooth((y+40)/12)*smooth((32-y)/12)
    h*=1-smooth((-x-2)/10)*smooth((130+x)/10)*smooth((y-9)/11)*smooth((85-y)/10)
    h+=1.28*smooth((-y-8)/18)*smooth((-x-56)/8)*smooth((x+82)/10)*smooth((y+53)/13)
    h+=(1.48+1.2*smooth((y-47)/4))*smooth((-x-37)/34)*smooth((y-16)/12)*smooth((124+x)/14)*smooth((85-y)/12)
    # Break up the evenly spaced coastal washboard. Fade inside the
    # gameplay and tile borders to keep fields and offshore joins unchanged.
    headland=smooth((abs(x)-83)/35)*smooth((289-abs(x))/51)*smooth((281+y)/36)
    wave=.3*sin(.15*x+.19*y)
    rough=.48*(noise(x/53,y/42)-.5)+.22*(noise(x/19,y/21)-.5)
    h+=smooth(((-y)-42)/50)*min(26,max(0,abs(x)-48)*.27)*(1+wave*(1-headland)+rough*headland)
    h-=4.4*smooth((-y-42)/60)
    h*=smooth((d-1)/21)
    return max(h,-3.95)-4.4*(1-smooth((d-1)/21))-max(0,4-d)*.25 if d>25 else max(-4.4,h-4.4*(1-smooth((d-1)/21)))-max(0,4-d)*.25
