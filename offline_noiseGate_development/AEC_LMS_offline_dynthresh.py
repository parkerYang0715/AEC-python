# AEC LMS solver validation
import numpy as np
from scipy import signal
from scipy.io import wavfile
import matplotlib.pyplot as plt
from scipy.io.wavfile import write

def lms_DTD_signalEnv_CNT(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC 
    L = min(len(x)-tap+1,len(d))  
    for jj in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        LMS_update = np.zeros(L)
        env_d = 0.001
        env_x = 0.001
        env_e = 0.001
        env_y = 0.001
        GATE_state = 0
        h_LMS = np.zeros(tap)
        CNT_LIM = 2500
        CNT = CNT_LIM + 1
        ENVD =  np.zeros(L)
        ENVX =  np.zeros(L)
        ENVE =  np.zeros(L)
        ENVY =  np.zeros(L) 
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            y_n = np.dot( h_LMS, x_n.T)  #x: far_end
            e_n = d[n]- y_n  #d: near_end

            env_d = 0.99*env_d + 0.01 * abs(d[n])
            env_x = 0.99*env_x + 0.01 * abs(x_n[0])
            env_e = 0.99*env_e + 0.01 * abs(e_n)
            env_y = 0.99*env_y + 0.01 * abs(y_n)            
            ENVD[n] = env_d
            ENVX[n] = env_x
            ENVE[n] = env_e
            ENVY[n] = env_y
            
            if CNT >CNT_LIM:
                #dynamic thresh.
                dynT = env_y /( env_x +0.05 ) + 0.08
                if dynT>2.5:
                    dynT=2.5
                    print('dynT = '+ str(dynT))
                if dynT<0.03:
                    dynT = 0.03
                    print('dynT = '+ str(dynT))

                if env_d/(env_x+0.05) <= dynT: #dynamic thresh.
                #if env_d <= thresh * (env_x+0.01) : #static thresh.
                #if env_e<0.05:
                    h_LMS = h_LMS + 2*mu *e_n * x_n
                    LMS_update[n] = 1
                    err[n] = e_n
                else:
                    CNT = 0
                    err[n] = e_n
            else:
                CNT = CNT +1

        #end noise gate
    fig, axs = plt.subplots(2)
    axs[0].plot(ENVX,'k')
    axs[0].plot(ENVD,'r--')
    axs[0].plot(ENVE,'b-.')
    #plt.plot(err,'--')
    axs[0].plot(LMS_update,'g')
    axs[1].plot(h_LMS)
    print(h_LMS[2:30])
    plt.show()
    
    return err

def nlms_DTD_signalEnv_CNT(x, d, tap, mu,thresh,Loop):  #NLMS adaptive filter for AEC 
    L = min(len(x)-tap+1,len(d))  
    for jj in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        LMS_update = np.zeros(L)
        env_d = 0.001
        env_x = 0.001
        env_e = 0.001
        env_y = 0.001
        GATE_state = 0
        h_LMS = np.zeros(tap)
        CNT_LIM = 2500
        CNT = CNT_LIM + 1
        ENVD =  np.zeros(L)
        ENVX =  np.zeros(L)
        ENVE =  np.zeros(L)
        ENVY =  np.zeros(L) 
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            y_n = np.dot( h_LMS, x_n.T)  #x: far_end
            e_n = d[n]- y_n  #d: near_end

            env_d = 0.99*env_d + 0.01 * abs(d[n])
            env_x = 0.99*env_x + 0.01 * abs(x_n[0])
            env_e = 0.99*env_e + 0.01 * abs(e_n)
            env_y = 0.99*env_y + 0.01 * abs(y_n)            
            ENVD[n] = env_d
            ENVX[n] = env_x
            ENVE[n] = env_e
            ENVY[n] = env_y
            if CNT >CNT_LIM:
                #dynamic thresh.
                dynT = env_y /( env_x +0.03 ) + 0.04
                if dynT>2.5:
                    dynT=2.5
                if dynT<0.03:
                    dynT = 0.03

                #if env_d/(env_x+0.03) <= dynT: #dynamic thresh.
                #if env_d <= thresh * (env_x+0.01): #static thresh.
                #if env_e<0.05:
                    #NLMS
                    temp =1/(0.0001 + np.dot( x_n, x_n) ) # dynamic step size
                    k = mu*temp
                    h_LMS = h_LMS + 2*k*e_n*x_n
                    
                    LMS_update[n] = 1
                    err[n] = e_n
                else:
                    CNT = 0
                    err[n] = e_n
            else:
                CNT = CNT +1

        #end noise gate
    fig, axs = plt.subplots(2)
    axs[0].plot(ENVX,'k')
    axs[0].plot(ENVD,'r--')
    axs[0].plot(ENVE,'b-.')
    #plt.plot(err,'--')
    axs[0].plot(LMS_update,'g')
    axs[1].plot(h_LMS)
    print(h_LMS[2:30])
    plt.show()
    
    return err

SR, far = wavfile.read( 'far_realtimeData1108.wav')
SR, near = wavfile.read( 'near_realtimeData1108.wav')
#near= near[390:]
near=near-250
far=far[:len(far)]
#plt.plot(far,'k')
#plt.plot(near,'r--')
#plt.show()
#near=near-70
far=far/32768
near=near/32768
tap = 160
farINPUT = np.concatenate(( np.zeros(tap-1), far ) )

#err =nlms_DTD_signalEnv_CNT(farINPUT[:135159], near[:135000], tap, 0.1, 1.25 ,1)

err =lms_DTD_signalEnv_CNT(farINPUT[:135159], near[:135000], tap, 0.01, 1.25 ,1)
#err =lms_DTD_signalEnv_CNT(farINPUT[:30159], near[:30000], tap, 0.02, 1.25 ,1)
#ERR=np.int16(err*32767)
#write('offline_errOUT_TAP128_mu002_vol20_dynTh.wav',8000, ERR)

#------calculate dB value-------
temp1 = sum(map(lambda x:abs(x), near[18000:24000] ))
temp2 = sum(map(lambda x:abs(x), err[18000:24000] ))
db = 20*np.log10(temp1) - 20*np.log10(temp2)
print(db)
