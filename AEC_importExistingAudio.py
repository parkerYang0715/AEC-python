import numpy as np
from scipy.io import wavfile
from scipy.io.wavfile import write
ii16 = np.iinfo(np.int16)    #32767
fs = 16000  # Sampling frequency
duration = 10  # Recording duration
targetfile = 'sp01_speech_16k'
far_endFile = targetfile + '.wav'
nearEndfile = targetfile + '_nearEnd_record_offset.wav'
#nearEndfile='sp01_speech_16k_nearEnd_record_offset.wav'

def LMS_loop(far_end,near_end,tap,mu,thresh,Loop):
    h=np.zeros( tap )
    sig_len = len(near_end)
    for k in range(0,Loop):
        err = np.zeros(len(near_end))
        for i in range(tap-1,sig_len):
            y=0
            e=0
            for j in range(0,tap):
                y=y+h[j]*far_end[i-j]
            e = near_end[i] - y
            far_end_abs_max = max(map(abs, far_end[i-32:i]  ))
            if( far_end_abs_max > thresh*abs(near_end[i]) ):
                for j in range(0,tap):
                    product = e * far_end[i-j]
                    h[j]=h[j]+2*mu*product
            err[i]=e
    return err

SR_near, near = wavfile.read(nearEndfile)  
near = near/ii16.max
sigLen_near_end=len(near)

offset=0
near_end_offset=np.zeros(sigLen_near_end+offset)
near_end_offset[offset:sigLen_near_end+offset]= near[0:sigLen_near_end]  # move before

SR, far = wavfile.read(far_endFile)
far_end = far/ii16.max
order = 128
step = 0.004
threshold = 0.5
LOOP = 2
aec_out2=LMS_loop(far_end,near_end_offset,order,step,threshold,LOOP)
AEC_out2=aec_out2*ii16.max
outfile = targetfile+'_AEC_err_out.wav'
write(outfile,SR, AEC_out2.astype(np.int16))

#---------------- plot result---------------------
import matplotlib.pyplot as plt  ## for plot (should be imported after numpy)
#---------------- plot result---offset------------------
sigLen2=len(aec_out2)
t2=np.zeros( sigLen2 )
for i in range(0,sigLen2):
    t2[i]=i/SR

fig2,axs2 = plt.subplots(3)
axs2[0].plot(t2, far_end[0:sigLen2], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
axs2[0].plot(t2, aec_out2, color='blue', linestyle='dashed', linewidth = 1,label = "err");

axs2[1].plot(t2, far_end[0:sigLen2], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
axs2[1].plot(t2, near_end_offset, color='red', linestyle='dashed', linewidth = 1,label = "near_end");

axs2[2].plot(t2, near_end_offset, color='red', linestyle='dashed', linewidth = 1,label = "near_end");
axs2[2].plot(t2, aec_out2, color='blue', linestyle='dashed', linewidth = 1,label = "err");
plt.show();
