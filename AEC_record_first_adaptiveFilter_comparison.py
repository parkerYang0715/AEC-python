import numpy as np
import sounddevice as sd
from scipy.io import wavfile
from scipy.io.wavfile import write
ii16 = np.iinfo(np.int16)    #32767
fs = 16000  # Sampling frequency
duration = 11  # Recording duration

import simpleaudio as sa
#target = 'Another_One_Bites_CUT'
#target = 'pno'
#target = 'sineWav400Hz'
target = 'sp01_speech_16k'
far_end_file = target+'.wav'
wave_obj = sa.WaveObject.from_wave_file( far_end_file )

near_end = sd.rec(int(duration * fs), samplerate=fs, channels=1)  #record
play_obj = wave_obj.play()  #play

sd.wait()   # wait for recording completed
nearend_room=near_end*ii16.max

nearEndfile=target+'_nearEnd_record.wav'
write(nearEndfile, fs, nearend_room.astype(np.int16))
print("---output nearend_record---")
## -------------- end output of near_end -------------------
def rls(x, d,  tap, lmbd , delta, thresh,Loop):
    L = min(len(x),len(d))
    lmbd_inv = 1/lmbd
    h = np.zeros((tap, 1))
    P = np.eye(tap)*delta
    for k in range(0,Loop):
        e = np.zeros(L-tap)
        for n in range(L-tap):
            x_n = np.array(x[n:n+tap][::-1]).reshape(tap, 1)
            d_n = d[n] 
            y_n = np.dot(x_n.T, h)
            e_n = d_n - y_n
            far_end_abs_max=abs(max(x_n[0:32], key=abs))
            if( far_end_abs_max > thresh*abs(d[n]) ):
                g = np.dot(P, x_n)
                g = g / (lmbd + np.dot(x_n.T, g))
                h = h + e_n * g
                P = lmbd_inv*(P - np.dot(g, np.dot(x_n.T, P)))
            e[n] = e_n
    return e

def kalman(x, d, tap, sgm2v, Loop):
    L = min(len(x),len(d))
    Q = np.eye(tap)*sgm2v
    H = np.zeros((tap, 1))
    P = np.eye(tap)*sgm2v
    I = np.eye(tap)
    
    for k in range(0,Loop):
        e = np.zeros(L-tap)
        for n in range(L-tap):
            x_n = np.array(x[n:n+tap][::-1]).reshape(1, tap)
            d_n = d[n] 
            y_n = np.dot(x_n, H)
            e_n = d_n - y_n
            R = e_n**2+1e-10
            Pn = P + Q
            K = np.dot(Pn, x_n.T) / (np.dot(x_n, np.dot(Pn, x_n.T)) + R)
            H = H + np.dot(K, e_n)
            P = np.dot(I - np.dot(K, x_n), Pn)
            e[n] = e_n
    return e


def nlms(x, d,  tap, mu, thresh, Loop):
    L = min(len(x),len(d))
    h = np.zeros(tap)
    for k in range(0,Loop):
        e = np.zeros(L-tap)
        for n in range(L-tap):
            x_n = x[n:n+tap][::-1]
            d_n = d[n] 
            y_n = np.dot(h, x_n.T)
            e_n = d_n - y_n
            far_end_abs_max=abs(max(x_n[0:32], key=abs))
            if( far_end_abs_max > thresh*abs(d[n]) ):
                h = h + 2*mu * e_n * x_n / (np.dot(x_n,x_n)+1e-5)
            e[n] = e_n
    return e

def lms(x, d, tap, mu,thresh,Loop):
    L = min(len(x),len(d))
    h = np.zeros(tap)
    for k in range(0,Loop):
        e = np.zeros(L-tap)
        for n in range(L-tap):  # n = 0 : L-tap
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n],x[tap+n-1],x[tap+n-2],...,x[n]  ]
            d_n = d[n] 
            y_n = np.dot(h, x_n.T)  #x: far_end
            e_n = d_n - y_n  #d: near_end

            #far_end_abs_max=abs(max(x_n[0:32], key=abs))
            far_end_abs_max = max( map(abs, x_n[0:32]) ) #way 2 to find max( abs(arr) )
            if( far_end_abs_max > thresh*abs(d[n]) ):
                h = h + 2*mu *e_n * x_n
            e[n] = e_n
    return e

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
SR_near, near_end = wavfile.read(nearEndfile)  
near_end = near_end/ii16.max
sigLen_near_end=len(near_end)

offset=1370
#near_end_offset=np.zeros(sigLen_near_end+offset)
#near_end_offset[offset:sigLen_near_end+offset]= near_end[0:sigLen_near_end]  # move before
near_end_offset=near_end[offset:sigLen_near_end]
nearend_room=near_end_offset*ii16.max
nearEndfile=target+'_nearEnd_record_offset.wav'
write(nearEndfile, fs, nearend_room.astype(np.int16))

SR, far_end= wavfile.read( far_end_file )
far_end = far_end/ii16.max
sigLen_far=len(far_end )
t_far=np.zeros( sigLen_far )
for i in range(0,sigLen_far):
    t_far[i]=i/SR
order = 128
step = 0.004
threshold = 0.5

err_LMS = lms(far_end, near_end_offset, order, step,threshold,2)

err_NLMS = nlms(far_end, near_end_offset, order, step,threshold,2)
lmbd = 0.999
delta = 0.01
err_RLS = rls(far_end, near_end_offset, order, lmbd , delta, threshold, 2 )

sgm2v=1e-4
err_kalman = kalman(far_end, near_end_offset, order, sgm2v, 2)

err_LMS_out = err_LMS*ii16.max
err_NLMS_out = err_NLMS*ii16.max
err_RLS_out=err_RLS*ii16.max
err_kalman_out = err_kalman*ii16.max

outputfile_offset=target+'_out_LMS.wav'
write(outputfile_offset,SR, err_LMS_out.astype(np.int16))
outputfile_offset=target+'_out_NLMS.wav'
write(outputfile_offset,SR, err_NLMS_out.astype(np.int16))
outputfile_offset=target+'_out_RLS.wav'
write(outputfile_offset,SR, err_RLS_out.astype(np.int16))

outputfile_offset=target+'_out_kalman.wav'
write(outputfile_offset,SR, err_kalman_out.astype(np.int16))

#---------------- plot result---------------------
import matplotlib.pyplot as plt  ## for plot (should be imported after numpy)

fig1,axs1 = plt.subplots(2)
axs1[0].plot(t_far[500:5500],near_end[500:5500], color='black', linestyle='dashed', linewidth =0.8,label = 'near_end')
axs1[0].plot(t_far[500:5500],far_end[500:5500], color='green', linewidth =0.8,label = 'far_end')
axs1[0].legend( loc='upper left' )

axs1[1].plot(t_far[500:5500],near_end_offset[500:5500], color='black', linestyle='dashed', linewidth =0.8,label = 'near_end_offset')
axs1[1].plot(t_far[500:5500],far_end[500:5500], color='green', linewidth =0.8,label = 'far_end')
axs1[1].legend( loc='upper left' )


#---------------- plot result---offset------------------
sigLen=len(near_end_offset)
t=np.zeros( sigLen )
for i in range(0,sigLen):
    t[i]=i/SR

sigLen2=len(err_LMS )
t2=np.zeros( sigLen2 )
for i in range(0,sigLen2):
    t2[i]=i/SR

fig2,axs2 = plt.subplots(5)
axs2[0].plot(t2, err_LMS , color='blue', linestyle='--', linewidth = 1,label = "err LMS");
#axs2[0].plot(t2, err_NLMS , color='red', linestyle='-.', linewidth = 1,label = "err NLMS");
axs2[0].plot(t2, err_kalman, color='red', linestyle='-.', linewidth = 1,label = "err Kalman");
axs2[0].plot(t2, err_RLS , color='green', linestyle='-.', linewidth = 1,label = "err RLS");
axs2[0].legend(loc='upper right')

axs2[1].plot(t, near_end_offset, color='black', linewidth = 1,label = "near_end");
axs2[1].plot(t2, err_LMS , color='blue', linestyle='--', linewidth = 1,label = "err LMS");
axs2[1].legend(loc='upper right')

#axs2[2].plot(t, near_end_offset, color='black', linewidth = 1,label = "near_end");
#axs2[2].plot(t2, err_NLMS , color='red', linestyle='-.', linewidth = 1,label = "err NLMS");
#axs2[2].legend(loc='upper right')
axs2[2].plot(t2, err_LMS , color='blue', linestyle='--', linewidth = 1,label = "err LMS");
axs2[2].plot(t2, err_RLS , color='green', linestyle='-.', linewidth = 1,label = "err RLS");
axs2[2].legend(loc='upper right')

axs2[3].plot(t, near_end_offset, color='black', linewidth = 1,label = "near_end");
axs2[3].plot(t2, err_RLS , color='green', linestyle='-.', linewidth = 1,label = "err RLS");
axs2[3].legend(loc='upper right')

axs2[4].plot(t2, err_kalman, color='black', linewidth = 1,label = "err kalman");
axs2[4].plot(t2, err_RLS , color='green', linestyle='-.', linewidth = 1,label = "err RLS");
axs2[4].legend(loc='upper right')
plt.show();
