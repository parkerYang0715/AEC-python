import matplotlib.pyplot as plt  ## for plot
#from math import sin,pi
import numpy as np

def AEC(far_end,near_end,tap,mu):
    AEC_out = np.zeros(len(near_end))
    h=np.zeros( tap )
    sig_len = len(near_end)
    for i in range(tap-1,sig_len):
        y=0
        err=0
        for j in range(0,tap):
               y=y+h[j]*far_end[i-j]
        err = near_end[i] - y
        far_end_abs_max = abs(far_end[i]);
        for j in range(1,32):
               if( abs(far_end[i-j]) >  far_end_abs_max):
                       far_end_abs_max = abs(far_end[i-j])

        if( far_end_abs_max > 0.5*abs(near_end[i]) ):
               for j in range(0,tap):
                       product = err * far_end[i-j]
                       h[j]=h[j]+2*mu*product

        AEC_out[i]=err

    return AEC_out

from scipy.io import wavfile
samplerate, data = wavfile.read('far_end.wav')
print(samplerate)


from scipy.io.wavfile import read
from scipy.io.wavfile import write


far = read("far_end.wav")
far_end=np.array(far [1],dtype=float)

room_src = read("room_src.wav")
near_end=np.array(room_src[1],dtype=float)

near_end=near_end/32767
far_end = far_end/32767

aec_out=AEC(far_end,near_end,128,0.004)
aec_out=aec_out*32767
write("aec_out2.wav",samplerate, aec_out.astype(np.int16))

