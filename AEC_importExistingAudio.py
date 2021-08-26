import numpy as np
from scipy.io import wavfile
from scipy.io.wavfile import write
ii16 = np.iinfo(np.int16)    #32767
fs = 16000  # Sampling frequency
duration = 10  # Recording duration
#far_endFile = 'far_end.wav'
far_endFile = 'sp01_speech_16k.wav'
## ----- convert the NumPy array to an audio (Scipy)-------------
## file with the given sampling frequency
nearEndfile='nearend_record_room_sp01.wav'

print("---output nearend_record---")
## -------------- end output of near_end -------------------

def AEC(far_end,near_end,tap,mu,thresh):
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

        if( far_end_abs_max > thresh*abs(near_end[i]) ):
               for j in range(0,tap):
                       product = err * far_end[i-j]
                       h[j]=h[j]+2*mu*product

        AEC_out[i]=err

    return AEC_out

def AEC_loop(far_end,near_end,tap,mu,thresh,Loop):
    #Loop = int(Loop)
    h=np.zeros( tap )
    sig_len = len(near_end)
    for k in range(0,Loop):
        AEC_out = np.zeros(len(near_end))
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
            if( far_end_abs_max > thresh*abs(near_end[i]) ):
                for j in range(0,tap):
                    product = err * far_end[i-j]
                    h[j]=h[j]+2*mu*product

            AEC_out[i]=err

    return AEC_out

SR_near, near = wavfile.read(nearEndfile)  
near = near/ii16.max
sigLen_near_end=len(near)
offset=180
near_end_offset=np.zeros(sigLen_near_end+offset)
near_end_offset[offset:sigLen_near_end+offset]= near[0:sigLen_near_end]  # move before

SR, far = wavfile.read(far_endFile)
far_end = far/ii16.max
order = 128
step = 0.004
threshold = 0.5
LOOP = 3
#aec_out=AEC(far_end,near_end,order,step,threshold)
#aec_out2=AEC(far_end,near_end_offset,order,step,threshold)
aec_out2=AEC_loop(far_end,near_end_offset,order,step,threshold,LOOP)
#AEC_out=aec_out*ii16.max
AEC_out2=aec_out2*ii16.max
#write("aec_out_desktop_PIANO.wav",SR, AEC_out.astype(np.int16))
write("aec_out_desktop_sp01_offset_180_Loop3.wav",SR, AEC_out2.astype(np.int16))
#write("aec_out_desktop_sp01_16k.wav",SR, AEC_out.astype(np.int16))
#write("aec_out_desktop_sp01_16k_offset.wav",SR, AEC_out2.astype(np.int16))

#---------------- plot result---------------------
import matplotlib.pyplot as plt  ## for plot (should be imported after numpy)
#---------------- plot result---offset------------------
sigLen2=len(aec_out2)
t2=np.zeros( sigLen2 )
for i in range(0,sigLen2):
    t2[i]=i/SR
#plot2 = plt.figure(2)
fig2,axs2 = plt.subplots(3)
axs2[0].plot(t2, far_end[0:sigLen2], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
axs2[0].plot(t2, aec_out2, color='blue', linestyle='dashed', linewidth = 1,label = "err");

axs2[1].plot(t2, far_end[0:sigLen2], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
axs2[1].plot(t2, near_end_offset, color='red', linestyle='dashed', linewidth = 1,label = "near_end");

axs2[2].plot(t2, near_end_offset, color='red', linestyle='dashed', linewidth = 1,label = "near_end");
axs2[2].plot(t2, aec_out2, color='blue', linestyle='dashed', linewidth = 1,label = "err");
plt.show();

#plt.plot(far_end[2000:5000], color='green',  linewidth = 1,label = "far_end");
#plt.plot(near[2000:5000], color='red', linestyle='dashed', linewidth = 1,label = "near_end");
#plt.legend(fontsize=16);
#plt.xlim([0, 3000]);
#plt.show();

#plt.plot(far_end[2000:5000], color='green',  linewidth = 1,label = "far_end");
#plt.plot(near_end_offset[2000:5000], color='red', linestyle='dashed', linewidth = 1,label = "near_end");
#plt.legend(fontsize=16);
#plt.xlim([0, 3000]);
#plt.show();
