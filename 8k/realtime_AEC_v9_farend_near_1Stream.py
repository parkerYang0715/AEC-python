# 2021/10/20 combine far-end and near-end in 1 stream
# Far-end input 8k wav sample
# Echo noise gate is implemented
# Output the result (err) at speaker CH2 (not headset)
import PySimpleGUI as sg
import pyaudio  #record /play stream
import numpy as np
import wave  # read far end wav file
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from scipy.io import wavfile
# VARS CONSTS:
_VARS = {'window': False,
         'recordStream': False,        # near end recording
         'playStream': False,  # far end playing
         'errOutStream': False,  # err out playing at headset
         'NearEndData': np.array([]), #near end (plot)  # from recording
         'NearEndData_acc': np.array([]), #near end (plot)   for subplot(212)
         'FarEndData_acc': np.array([]), #far end (plot)   for subplot(211)
         'FarEndData': np.array([]), #far end (plot)       # from wav file
         'offline_far': np.array([]),  #open by scipy.io wavfile
         'offline_CNT': False,
         'preFAR_PLT': np.array([]),
         'FarEndPrev1': np.array([]),  # for far end offset
         'far_debug': np.array([]), # for debug
         'near_debug': np.array([]), # for debug
         'testFAR': False,
         'testNEAR': False,
         'nearend_all': np.array([]),  # for debug
         'errOut': np.array([]),  #AEC output
         'errOut_acc': np.array([]),  #AEC output (plot) for subplot(212)
         'pltCNT': False,  #count for subplot(212)
         'wf_far': False,   #far end wav file object
         'fig_agg': False,
         'pltFig': False,
         'ax': False,
         'ax2': False,
         'xData': False,
         'xData_acc': False,  #for subplot(212)
         'Line_h_lms': False,
         'h_lmsPLT': False,
         'Line_far': False,
         'Line_near': False,
         'Line_near2': False,
         'Line_err': False,
         'pltRANGE': False,
         'h_LMS': np.zeros(128),
         'env_d': False,
         'env_x': False,
         'env_e': False,
         'GATE_state': False,
         'prev_GATE_state': False,
         'state0_CNT': False,
         'state1_CNT': False,
         'state0_CNT_LIM': False,
         'state1_CNT_LIM': False,
         'delaySample': 0,
         'shiftSample': 0,
         'shift128': 0,
         'shift100': 0,
         'shift160': 0,
         'shiftEND': 0,
         'frameCNT': False,
         'playFrameCNT': False,
         'errFrameCNT': False
         }

# pysimpleGUI INIT:
AppFont = 'Any 16'
sg.theme('LightBlue3') # LightBlue3 # DarkBlack  #DarkBlue3
# INIT vars:
CHUNK = 1024  # Samples: 1024,  512, 256, 128
#RATE =16000# 44100  # according to the wav file
INTERVAL = 1  # Sampling Interval in Seconds ie Interval to listen
TIMEOUT = 20  # In ms for the event loop
SIZE_X= CHUNK
SIZE_Y=33500

layout = [  [sg.Canvas(key='figCanvas')],   # for matplotlib        
            [sg.Button('Start', font=AppFont),
            sg.Button('Stop', font=AppFont, disabled=True),
            sg.Button('Exit', font=AppFont),
            sg.Text('AEC ON:1 OFF:0',size=(13, 1), font=AppFont),
            sg.Combo(['1','0'], default_value='1',size=(8, 1), font=AppFont, key='ON_OFF'),
            sg.Text('Choose wav files',size=(15, 1), font=AppFont),
            sg.Combo(['bumbleBEE_8k_short','SP03_8k','SP02_8k',
            'SP01_8k','bumbleBEE_8k','TakeOn_Me_8k'], default_value='SP01_8k',
            size=(18, 1), font=AppFont, key='farendFile') ],
            [sg.Text('Adaptive filter order',size=(18, 1), font=AppFont),
            sg.Combo(['100','128','160'], default_value='128',size=(7, 1), font=AppFont, key='order') ,
            sg.Text('Step size',size=(7, 1), font=AppFont),
            sg.Combo(['0.005','0.01','0.02','0.04'], default_value='0.01',size=(7, 1), font=AppFont, key='mu'),
            sg.Text('Loop',size=(7, 1), font=AppFont),
            sg.Combo(['1','2','3','4'], default_value='1',size=(7, 1), font=AppFont, key='AEC_Loop')],
            [sg.Text('farend play Device',size=(15, 1), font=AppFont),
            sg.Combo(['2','3','4','5','6','7','8','9','10','11','12'], default_value='5',size=(3, 1), font=AppFont, key='farOutID') ,
            sg.Text('output Device 2',size=(12, 1), font=AppFont),
            sg.Combo(['2','3','4','5','6','7','8','9','10','11','12'], default_value='7',size=(3, 1), font=AppFont, key='outID2'),
            sg.Text('Mic.',size=(7, 1), font=AppFont),
            sg.Combo(['1','2','3','4','5','6','7'], default_value='1',size=(3, 1), font=AppFont, key='inID')]
            ]

_VARS['window'] = sg.Window('System Elite AEC(8k) real time DEMO (headset output)',
            layout, finalize=True,
            location=(400, 120), icon='SE.ico' )

# \\  -------- PYPLOT -------- //  # for matplotlib
def draw_figure(canvas, figure):
    figure_canvas_agg = FigureCanvasTkAgg(figure, canvas)
    figure_canvas_agg.draw()
    figure_canvas_agg.get_tk_widget().pack(side='top', fill='both', expand=1)  
    return figure_canvas_agg

def drawPlot():
    _VARS['pltFig'] = plt.figure( figsize=(10.3, 4.5))

    _VARS['ax'] = _VARS['pltFig'].add_subplot(211)
    _VARS['Line_h_lms'],=_VARS['ax'].plot(_VARS['xData_acc'][:160:], _VARS['h_lmsPLT'], 'k', label = 'Coefficients of adaptive filter')
    plt.xlim(-2, 161)
    plt.ylim(-0.08, 0.08)
    plt.yticks(np.arange(-0.08, 0.09, 0.04))
    _VARS['ax'].legend(loc='upper left')
    
    _VARS['ax2'] = _VARS['pltFig'].add_subplot(212)
    _VARS['Line_near2'], = _VARS['ax2'].plot(_VARS['xData_acc'], _VARS['NearEndData_acc'], 'r--', label = 'near_end')
    _VARS['Line_err'], = _VARS['ax2'].plot(_VARS['xData_acc'], _VARS['errOut_acc'], 'g-.', label = 'err')
    plt.xlim(-2,_VARS['pltRANGE']*SIZE_X+2)
    plt.ylim(-SIZE_Y, SIZE_Y)
    plt.yticks(np.arange(-32768, 32769, 16384))

    _VARS['ax2'].legend(loc='upper left')

    plt.tight_layout()
    _VARS['fig_agg'] = draw_figure( _VARS['window']['figCanvas'].TKCanvas, _VARS['pltFig'])

def updatePlot(nearend, farend,err):
    _VARS['h_lmsPLT'][:int(values['order']):]=_VARS['h_LMS']
    _VARS['Line_h_lms'].set_ydata(_VARS['h_lmsPLT'])
    if(_VARS['pltCNT']>_VARS['pltRANGE']-1):
        _VARS['pltCNT']=0
        _VARS['NearEndData_acc'] = np.zeros( _VARS['pltRANGE']*CHUNK).astype(np.int16)  # reset
        _VARS['errOut_acc'] = np.zeros( _VARS['pltRANGE']*CHUNK).astype(np.int16)  # reset

    _VARS['NearEndData_acc'][ _VARS['pltCNT']*CHUNK : (_VARS['pltCNT']+1)*CHUNK : ] = nearend
    _VARS['errOut_acc'][ _VARS['pltCNT']*CHUNK : (_VARS['pltCNT']+1)*CHUNK : ] = err

    _VARS['Line_near2'].set_ydata(_VARS['NearEndData_acc'])  
    _VARS['Line_err'].set_ydata(_VARS['errOut_acc'])  

    _VARS['pltCNT']=_VARS['pltCNT']+1
    
    _VARS['pltFig'].canvas.draw()
    _VARS['pltFig'].canvas.flush_events()


# INIT
rec_pAud = pyaudio.PyAudio()  # combine near-end recording and far-end playing
rec_pAud.get_default_output_device_info()
info = rec_pAud.get_host_api_info_by_index(0)
numdevices = info.get('deviceCount')
for i in range (0,numdevices):
    if rec_pAud.get_device_info_by_host_api_device_index(0,i).get('maxInputChannels')>0:
        print("Input Device id ", i, " - ", rec_pAud.get_device_info_by_host_api_device_index(0,i).get('name'))

    if rec_pAud.get_device_info_by_host_api_device_index(0,i).get('maxOutputChannels')>0:
        print("Output Device id ", i, " - ", rec_pAud.get_device_info_by_host_api_device_index(0,i).get('name'))

#farpAud  = pyaudio.PyAudio()  
errpAud = pyaudio.PyAudio()  #for err output playing

_VARS['delaySample'] = 0

# INIT Pyplot:
_VARS['pltRANGE']=50
_VARS['pltCNT'] =0# _VARS['pltRANGE']-2   # range from 0~53
plt.style.use( 'seaborn-white')   #'dark_background' 'ggplot' , 'seaborn-darkgrid'
#https://matplotlib.org/stable/gallery/style_sheets/style_sheets_reference.html
_VARS['FarEndData'] = np.zeros(CHUNK).astype(np.int16)  # INIT
_VARS['preFAR_PLT'] = np.zeros(CHUNK).astype(np.int16)   # INIT
_VARS['NearEndData'] = np.zeros(CHUNK).astype(np.int16)  # INIT
_VARS['errOut'] = np.zeros(CHUNK).astype(np.int16)  # INIT
_VARS['xData'] = np.linspace(0, CHUNK, num=CHUNK, dtype=int)
_VARS['xData_acc'] = np.linspace(0, _VARS['pltRANGE']*CHUNK, num=_VARS['pltRANGE']*CHUNK, dtype=int)
_VARS['NearEndData_acc'] = np.zeros(_VARS['pltRANGE']*CHUNK).astype(np.int16)  # INIT
_VARS['FarEndData_acc'] = np.zeros(_VARS['pltRANGE']*CHUNK).astype(np.int16)  # INIT
_VARS['errOut_acc'] = np.zeros(_VARS['pltRANGE']*CHUNK).astype(np.int16)  # INIT
_VARS['h_lmsPLT']=np.zeros(160)
drawPlot()   

def lms_DTD_signalEnv(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC 
    L = min(len(x)-tap+1,len(d))  
    for k in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            y_n = int(values['ON_OFF']) * np.dot( _VARS['h_LMS'], x_n.T)  #x: far_end
            err[n] = d[n]- y_n  #d: near_end

            _VARS['env_d'] = 0.99*_VARS['env_d'] + 0.01 * abs(d[n])
            _VARS['env_x'] = 0.99*_VARS['env_x'] + 0.01 * abs(x[n])
            _VARS['env_e'] = 0.99*_VARS['env_e'] + 0.01 * abs(err[n])            
            #far_end_abs_max = max(map(abs, x_n[0:32]  ))
            #if( far_end_abs_max > thresh*abs(d[n]) ):
            if(_VARS['env_x']>0.012):
                if _VARS['env_d']  <= thresh * ( _VARS['env_x'] + 0.012 ):
                    _VARS['h_LMS'] = _VARS['h_LMS'] + int(values['ON_OFF']) *2*mu *err[n] * x_n

            if(_VARS['env_e']> 0.012 or  _VARS['state0_CNT']  < _VARS['state0_CNT_LIM'] ): #echo noise gate
                _VARS['GATE_state']= 0
            else:
                _VARS['GATE_state'] = 1 
        
            if(_VARS['state1_CNT'] < _VARS['state1_CNT_LIM']):
                _VARS['GATE_state'] = 1 

            if (_VARS['GATE_state']==0) :  # state = 0  output=e
                if( _VARS['prev_GATE_state'] ==1):  
                    _VARS['state0_CNT']  = 0
                #err[n] = err[n]
                _VARS['state0_CNT']  = _VARS['state0_CNT'] + 1
            
            else:            # state = 1  output=e/16
                if( _VARS['prev_GATE_state'] ==0):
                    _VARS['state1_CNT'] = 0
                err[n] = err[n]/16
                _VARS['state1_CNT']  = _VARS['state1_CNT']  + 1

            _VARS['prev_GATE_state'] = _VARS['GATE_state']

        #end noise gate
    return err


def lms_Geigel(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC  
    L = min(len(x)-tap+1,len(d))  
    for k in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            d_n = d[n]   # n = 0 : frame_count-1
            y_n = int(values['ON_OFF']) * np.dot( _VARS['h_LMS'], x_n.T)  #x: far_end
            e_n = d_n - y_n  #d: near_end
            
            far_end_abs_max = max(map(abs, x_n[0:32]  ))
            if( far_end_abs_max > thresh*abs(d[n]) ):
                _VARS['h_LMS'] = _VARS['h_LMS'] + int(values['ON_OFF'])*2*mu *e_n * x_n
            err[n] = e_n   
    return err

def resetGlobalVar():
    # Reset global var
    _VARS['frameCNT'] = 0
    _VARS['playFrameCNT'] = 0
    _VARS['errFrameCNT'] = 0
    _VARS['far_debug']= np.array([]).astype(np.int16)
    _VARS['near_debug']= np.array([]).astype(np.int16)
    _VARS['NearEndData']= np.zeros(CHUNK).astype(np.int16) 
    _VARS['FarEndData']=np.zeros(CHUNK).astype(np.int16) 
    _VARS['preFAR_PLT'] = np.zeros(CHUNK).astype(np.int16) 
    _VARS['errOut']=np.zeros(CHUNK).astype(np.int16) 
    _VARS['FarEndPrev1'] = np.zeros(3*CHUNK).astype(np.int16)  # for offset
    _VARS['h_LMS'] = np.zeros( int(values['order']) )
    _VARS['nearend_all'] = np.array([]).astype(np.int16)  # for debug

# GUI functions: 
def stop():
    if _VARS['recordStream']:
        _VARS['recordStream'].stop_stream()
        _VARS['recordStream'].close()

    #if _VARS['playStream']:
    #    _VARS['playStream'].stop_stream()
    #    _VARS['playStream'].close()

    if _VARS['errOutStream']:
        _VARS['errOutStream'].stop_stream()
        _VARS['errOutStream'].close()
    
    _VARS['window'].FindElement('Stop').Update(disabled=True)
    _VARS['window'].FindElement('Start').Update(disabled=False)


def recordCallback(in_data, frame_count, time_info, status):
    _VARS['NearEndData'] = np.frombuffer(in_data, dtype=np.int16)

    # ---------- get far-end data from wav file ----------
    data = _VARS['wf_far'].readframes(frame_count)  
    _VARS['FarEndData'] = np.frombuffer(data, dtype=np.int16)  

# Method 2: zero-cross
    if(_VARS['frameCNT']==3):
        for n in range(2280,2960,1):
            if ( abs(_VARS['near_debug'][n+1]) >500 ):
                zc1 = np.nonzero(np.diff(_VARS['near_debug'][n+5:n+155] > 0))[0]
                zc1=zc1.size
                zc2 = np.nonzero(np.diff(_VARS['near_debug'][n+165:n+315] > 0))[0]
                zc2=zc2.size
                if (zc1<0.5*zc2):
                    _VARS['delaySample'] = n-42
                    print(_VARS['delaySample'] )
                    _VARS['shiftSample'] = 2372 - _VARS['delaySample']
                    _VARS['shift128'] = 644+_VARS['shiftSample']
                    _VARS['shift100'] = 672+_VARS['shiftSample']
                    _VARS['shift160'] = 612+_VARS['shiftSample']
                    _VARS['shiftEND'] = 1795+_VARS['shiftSample']
                    break
    
    if _VARS['frameCNT']<12:
        _VARS['far_debug'] = np.concatenate(( _VARS['far_debug'] , _VARS['FarEndData'] ) )    # for debug   
        _VARS['near_debug'] = np.concatenate(( _VARS['near_debug'] , _VARS['NearEndData'] ) ) # for debug   
        
    # take previous far end samples as input?????
    if(int(values['order']) == 128):
        farend = _VARS['FarEndPrev1'][ _VARS['shift128'] : _VARS['shiftEND'] ]
        _VARS['preFAR_PLT'] = farend[127::]
        #print(len(farend))
    elif(int(values['order']) == 100):
        farend = _VARS['FarEndPrev1'][ _VARS['shift100'] : _VARS['shiftEND'] ]
        _VARS['preFAR_PLT'] = farend[99::]
    elif(int(values['order']) == 160):
        farend = _VARS['FarEndPrev1'][ _VARS['shift160'] : _VARS['shiftEND'] ]
        _VARS['preFAR_PLT'] = farend[159::]

    if _VARS['frameCNT'] == 3:
        _VARS['testFAR'] = _VARS['preFAR_PLT']
        _VARS['testNEAR'] = _VARS['NearEndData']

    # Acoustic echo cancellation by LMS adaptive filter with envelope-based DTD

    err = lms_DTD_signalEnv(farend/32767, _VARS['NearEndData']/32767, int(values['order']), float(values['mu']) ,1.25, int( values['AEC_Loop'] ) )
    _VARS['errOut'] =np.int16(err*32767) 

    try:
        # len according to far end wav file
        data = _VARS['FarEndData']
        data = np.chararray.tobytes(data.astype(np.int16))

        # ----------update buffer----------   #new way
        _VARS['FarEndPrev1'] = np.concatenate(( _VARS['FarEndPrev1'] [CHUNK:] , _VARS['FarEndData'] ))
    except:
        data = np.zeros(len(data)).astype(np.int16)
        data[::2]=_VARS['FarEndData']

    _VARS['frameCNT'] = _VARS['frameCNT'] + 1
    return (data, pyaudio.paContinue)

def play_Err_NearEnd_Callback(in_data, frame_count, time_info, status):
    try:
        # len according to far end wav file
        data = np.zeros(2*len(_VARS['NearEndData'])).astype(np.int16)
        #data[::2]=_VARS['NearEndData']
        data[::2]=_VARS['errOut']
        data[1::2]=_VARS['errOut']
        data = np.chararray.tobytes(data.astype(np.int16))
    except:
        data = np.zeros(2*len(_VARS['NearEndData'])).astype(np.int16)
        data[::2]=_VARS['NearEndData']
        #errLen = len(_VARS['errOut'])
        #data[1:2*errLen:2]=_VARS['errOut']
        data = np.chararray.tobytes(data.astype(np.int16))

    #_VARS['errFrameCNT'] = _VARS['errFrameCNT']+1
    #print(_VARS['errFrameCNT'])
    return (data, pyaudio.paContinue)

def record_and_play():
    _VARS['window'].FindElement('Stop').Update(disabled=False)
    _VARS['window'].FindElement('Start').Update(disabled=True)

    # -----------INIT AEC-----------
    resetGlobalVar()
    
    # ---------Offset Initialization/Reset------------
    _VARS['delaySample'] = 0
    _VARS['shiftSample'] = 0
    _VARS['shift128'] = 644
    _VARS['shift100'] = 672
    _VARS['shift160'] = 612
    _VARS['shiftEND'] = 1795
    
    # ---------Envelope Initialization/Reset---------
    _VARS['env_d']=0.000001
    _VARS['env_x']=0.000001
    _VARS['env_e']=0.000001
    
    FARENDfile = values['farendFile']+'.wav'  # prepare for playing far end wav file
    _VARS['wf_far'] = wave.open(FARENDfile, 'rb')
    fs = _VARS['wf_far'].getframerate()
    print('fs = '+ str(fs) + ' (Hz)')
    SR, _VARS['offline_far'] = wavfile.read( FARENDfile )
    _VARS['offline_CNT'] = int( len(_VARS['offline_far'])/CHUNK )

    # ---------Noise Gate Initialization/Reset-------
    _VARS['GATE_state'] = 0
    _VARS['prev_GATE_state'] = 0
    _VARS['state0_CNT_LIM'] = int(fs/8)+1
    _VARS['state0_CNT'] = _VARS['state0_CNT_LIM']
    _VARS['state1_CNT_LIM'] = int(fs/16)+1
    _VARS['state1_CNT'] = _VARS['state1_CNT_LIM']
    #-------------------------------------------
        
    _VARS['recordStream'] = rec_pAud.open(
                format=pyaudio.paInt16,  # prepare for record near end in real time
                channels=1,
                rate=fs,
                input=True,
                input_device_index =int(values['inID']),
                output=True,
                output_device_index =int(values['farOutID']),
                frames_per_buffer=CHUNK,
                stream_callback=recordCallback)
    
    
    #_VARS['playStream'] = farpAud.open(
    #            format=farpAud.get_format_from_width(_VARS['wf_far'].getsampwidth()),# prepare for far end playing
    #            channels=2,
    #            # because I want to write AEC err output on CH2
    #            rate=fs,  
    #            output=True,
    #            output_device_index =int(values['farOutID']),
    #            stream_callback=playFarend_Callback)

    _VARS['errOutStream'] = errpAud.open(
                format=pyaudio.paInt16,# prepare for err out playing
                channels=2,
                rate=fs,  
                output=True,
                output_device_index =int(values['outID2']),
                stream_callback=play_Err_NearEnd_Callback)
    
    _VARS['recordStream'].start_stream()
    #_VARS['playStream'].start_stream()
    _VARS['errOutStream'].start_stream()


# MAIN LOOP
while True:
    event, values = _VARS['window'].read(timeout=TIMEOUT)
    if event == sg.WIN_CLOSED or event == 'Exit':
        stop()
        rec_pAud.terminate()
        #farpAud.terminate()
        errpAud.terminate()
        break
    if event == 'Start':
        record_and_play()
    if event == 'Stop':
        stop()

    #elif _VARS['NearEndData'].size != 0:
    elif _VARS['FarEndData'].size >1020 :
        updatePlot(_VARS['NearEndData'],_VARS['preFAR_PLT'],_VARS['errOut'])     # for accumulation plot

    if _VARS['FarEndData'].size <1023 :
        _VARS['recordStream'].stop_stream()
        _VARS['recordStream'].close()
        _VARS['errOutStream'].stop_stream()
        _VARS['errOutStream'].close()
        #print('finish')

    if max(map(abs,_VARS['h_LMS']))>3:
        _VARS['h_LMS'] = np.zeros( int(values['order']) )
        print('Reset adaptive filter coefficients!!!')
_VARS['window'].close()


# NOTE: if you want to store the stream data (either play or record)
# create a global var:  eg. _VARS['nearend_all'] = []
# while stream:
#       _VARS['NearEndData'] = np.frombuffer(in_data, dtype=np.int16)
#       _VARS['nearend_all'].append(_VARS['NearEndData'])
# Then we get all near-end data during the stream
#find offset in shell

#from scipy.io import wavfile
#SR, far = wavfile.read( 'SP01_8k.wav ')

#plt.plot(far[0:6500], color='black', linewidth = 0.7,label = "far_end")
#plt.plot(_VARS['nearend_all'][0:6500], color='red', linestyle='dashed',  linewidth = 0.7,label = "near_end")
#plt.legend(loc='upper left')
#plt.show()


#plt.plot(_VARS['far_debug'])
#plt.plot(_VARS['near_debug'])
