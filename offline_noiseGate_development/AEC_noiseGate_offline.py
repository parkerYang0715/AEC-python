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
        GATE_state = 0
        h_LMS = np.zeros(tap)
        CNT_LIM = 2400
        CNT = CNT_LIM + 1
        ENVD =  np.zeros(L)
        ENVX =  np.zeros(L)
        ENVE =  np.zeros(L) 
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            y_n = np.dot( h_LMS, x_n.T)  #x: far_end
            e_n = d[n]- y_n  #d: near_end

            env_d = 0.99*env_d + 0.01 * abs(d[n])
            env_x = 0.99*env_x + 0.01 * abs(x_n[0])
            env_e = 0.99*env_e + 0.01 * abs(e_n)            
            ENVD[n] = env_d
            ENVX[n] = env_x
            ENVE[n] = env_e
            if CNT >CNT_LIM:
                #if env_d <= thresh * (env_x+0.01):
                if env_e<0.05:
                    h_LMS = h_LMS + 2*mu *e_n * x_n
                    LMS_update[n] = 1
                    err[n] = e_n/4
                else:
                    CNT = 0
                    err[n] = e_n
            else:
                CNT = CNT +1


        #end noise gate
    plt.plot(ENVX,'k')
    plt.plot(ENVD,'r--')
    plt.plot(ENVE,'b-.')
    #plt.plot(err,'--')
    plt.plot(LMS_update,'g')
    plt.show()
    return err

def lms_DTD_signalEnv(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC 
    L = min(len(x)-tap+1,len(d))  
    for jj in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        LMS_update = np.zeros(L)
        env_d = 0.001
        env_x = 0.001
        env_e = 0.001
        GATE_state = 0
        h_LMS = np.zeros(tap)
        state0_CNT_LIM = 2400
        state0_CNT = state0_CNT_LIM + 1
        state1_CNT_LIM = 1600
        state1_CNT = state1_CNT_LIM + 1 
        prev_GATE_state = GATE_state
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            y_n = np.dot( h_LMS, x_n.T)  #x: far_end
            e_n = d[n]- y_n  #d: near_end

            env_d = 0.99*env_d + 0.01 * abs(d[n])
            env_x = 0.99*env_x + 0.01 * abs(x_n[0])
            env_e = 0.99*env_e + 0.01 * abs(e_n)            
            err[n] = e_n
            if(env_x > 0.012):
                if env_d  <= thresh * ( env_x + 0.012 ):
                    h_LMS = h_LMS + 2*mu *e_n * x_n
                    LMS_update[n] = 1

            if(env_e > 0.012 or  state0_CNT < state0_CNT_LIM ): #echo noise gate
                GATE_state= 0
            else:
                GATE_state = 1 
        
            if(state1_CNT < state1_CNT_LIM):
                GATE_state = 1 

            if (GATE_state==0) :  # state = 0  output=e
                if( prev_GATE_state ==1):  # need to be done    10/08
                    state0_CNT  = 0
                #err[n] = err[n]
                state0_CNT  = state0_CNT + 1
            
            else:            # state = 1  output=e/16
                if( prev_GATE_state ==0):
                    state1_CNT = 0
                err[n] = e_n/4
                state1_CNT  = state1_CNT  + 1

            prev_GATE_state = GATE_state

        #end noise gate
    plt.plot(d,'k')
    plt.plot(err,'--')
    plt.plot(LMS_update,'g')
    plt.show()
    return err


def lms_Geigel(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC  
    L = min(len(x)-tap+1,len(d))  
    for k in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        h_LMS = np.zeros(tap)
        LMS_update = np.zeros(L)
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            d_n = d[n]   # n = 0 : frame_count-1
            y_n = np.dot( h_LMS, x_n.T)  #x: far_end
            e_n = d_n - y_n  #d: near_end
            
            far_end_abs_max = max(map(abs, x_n[0:32]  ))
            if( far_end_abs_max > thresh*abs(d[n]) ):
                h_LMS = h_LMS + 2*mu *e_n * x_n
                LMS_update[n] = 1
            err[n] = e_n   
            
    plt.plot(d,'k')
    plt.plot(err,'--')
    plt.plot(LMS_update,'g')
    plt.show()
    return err


SR, far = wavfile.read( 'farOUT7.wav')
SR, near = wavfile.read( 'nearOUT7.wav')
near= near[390:]
far=far[:len(far)]
#plt.plot(far,'k')
#plt.plot(near,'r--')
#plt.show()
#near=near-70
far=far/32768
near=near/32768
tap = 128
farINPUT = np.concatenate(( np.zeros(tap-1), far ) )

#err = lms_Geigel(farINPUT, near, tap, 0.08,0.5,1)
#ERR=np.int16(err*32767)
#write('offline_errOUT_TAP128_mu008.wav',8000, ERR)

#err =lms_DTD_signalEnv(farINPUT, near, tap, 0.08, 1.25 ,1)
#ERR=np.int16(err*32767)
#write('offline_errOUT_TAP128_mu008_noiseGate_2state.wav',8000, ERR)

err =lms_DTD_signalEnv_CNT(farINPUT, near, tap, 0.08, 1.25 ,1)
ERR=np.int16(err*32767)
write('offline_errOUT_TAP128_mu008_noiseGate_1state.wav',8000, ERR)

#------calculate dB value-------
temp1 = sum(map(lambda x:abs(x), near[4360:5280] ))
temp2 = sum(map(lambda x:abs(x), err[4360:5280] ))
db = 20*np.log10(temp1) - 20*np.log10(temp2)
print(db)
temp1 = sum(map(lambda x:abs(x), near[29000:31000] ))
temp2 = sum(map(lambda x:abs(x), err[29000:31000] ))
db = 20*np.log10(temp1) - 20*np.log10(temp2)
print(db)
