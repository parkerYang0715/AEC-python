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

import timeit

def lms(x, d, tap, mu,thresh,Loop):
    L = min(len(x),len(d))
    h = np.zeros(tap)
    for k in range(0,Loop):
        err = np.zeros(L)
        for n in range(L-tap):  # n = 0 : L-tap
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n],x[tap+n-1],x[tap+n-2],...,x[n]  ]
            d_n = d[n+tap] 
            y_n = np.dot(h, x_n.T)  #x: far_end
            e_n = d_n - y_n  #d: near_end
            far_end_abs_max = max(map(abs, x_n[0:32]  ))
            if( far_end_abs_max > thresh*abs(d[n]) ):
                h = h + 2*mu *e_n * x_n
            err[n+tap] = e_n
    return err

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
LOOP = 1

start = timeit.default_timer()
for k in range(1,10):
    aec_out=LMS_loop(far_end,near_end_offset,order,step,threshold,LOOP)
end = timeit.default_timer()
print('way 1 elapsed time = '+ str(end-start))

start = timeit.default_timer()
for k in range(1,10):
    aec_out2=lms(far_end,near_end_offset,order,step,threshold,LOOP)
end = timeit.default_timer()
print('way 2 elapsed time = '+ str(end-start))

AEC_out=aec_out*ii16.max
outfile = targetfile+'_AEC_err_out.wav'
write(outfile,SR, AEC_out.astype(np.int16))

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
axs2[1].plot(t2, near_end_offset[0:sigLen2], color='red', linestyle='dashed', linewidth = 1,label = "near_end");

axs2[2].plot(t2, near_end_offset[0:sigLen2], color='red', linestyle='dashed', linewidth = 1,label = "near_end");
axs2[2].plot(t2, aec_out2, color='blue', linestyle='dashed', linewidth = 1,label = "err");
#plt.plot(t2[5000:9000], aec_out[5000:9000], color='black')
#plt.plot(t2[5000:9000], aec_out2[5000:9000], color='red', linestyle='--')
plt.show();
