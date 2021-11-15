# far-end input 8k wav sample
# echo noise gate is implemented
# output the result (err) at headset
# verified OK @ 2021/11/05
# far-end play (MONO channel)
# notice: the laptop should be plugged when executing this program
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
            'FarEndData': np.array([]), #far end (plot)       # from wav file
            'offline_far': np.array([]),  #open by scipy.io wavfile
            'offline_CNT': False,
            'preFAR_PLT': np.array([]),
            'FarEndBUF': np.array([]),  # for far end offset
            #'farend_all': np.array([]), # for debug
            'nearend_all': np.array([]),  # for debug
            'far_CHECK': np.array([]), # for debug
            'near_CHECK': np.array([]), # for debug
            'err_CHECK': np.array([]),
            'errOut': np.array([]),  #AEC output (plot)
            'errOut_acc': np.array([]),  #AEC output (plot) for subplot(212)
            'DTD_data': np.array([]), 
            'DTD_acc': np.array([]),  #DTD for subplot(212)
            'pltCNT': False,  #count for subplot(212)
            'wf_far': False,   #far end wav file object
            'fig_agg': False,
            'pltFig': False,
            'ax': False,
            'ax2': False,
            'xData': False,
            'xData_acc': False,  
            'Line_h_lms': False,
            'h_lmsPLT': False,

            'Line_near2': False,
            'Line_err': False,
            'Line_DTD': False,
            'pltRANGE': False,
            'h_LMS': False,   #np.zeros(160),

            'env_d': False,
            'env_x': False,
            'env_e': False,
            'env_y': False,
            'GATE_state': False,
            'prev_GATE_state': False,
            'state0_CNT': False,
            'state1_CNT': False,
            'state0_CNT_LIM': False,
            'state1_CNT_LIM': False,
            'delaySample': False,
            'shiftSample': False,
            'shift128': False,
            'shift100': False,
            'shift160': False,
            'shiftEND': False,
            'frameCNT': False,
            #'playFrameCNT': False,
            #'errFrameCNT': False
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
            #[sg.ProgressBar(4000, orientation='h', size=(20, 20), key='-PROG-')],
            [sg.Button('Start', font=AppFont),
            sg.Button('Stop', font=AppFont, disabled=True),
            sg.Button('Exit', font=AppFont),
            sg.Text('Choose wav files',size=(15, 1), font=AppFont),
            sg.Combo(['bumbleBEE_8k_short','SP03_8k','SP02_8k', 'SP01_8k',
                      'bumbleBEE_8k','TakeOn_Me_8k'], default_value='SP01_8k',
            size=(18, 1), font=AppFont, key='farendFile') ,
            
            sg.Text('Choose output',size=(15, 1), font=AppFont),
            sg.Combo(['near_end','err_out'], default_value='near_end',
            size=(18, 1), font=AppFont, key='outChoice') ],
            
            [sg.Text('Adaptive filter order',size=(18, 1), font=AppFont),
            sg.Combo(['100','128','160'], default_value='160',size=(7, 1), font=AppFont, key='order') ,
            sg.Text('Step size',size=(7, 1), font=AppFont),
            sg.Combo(['0.004','0.02','0.04'], default_value='0.02',size=(7, 1), font=AppFont, key='mu'),
            sg.Text('Loop',size=(7, 1), font=AppFont),
            sg.Combo(['1','2','3','4'], default_value='1',size=(7, 1), font=AppFont, key='AEC_Loop')],
            [sg.Text('farend play Device',size=(15, 1), font=AppFont),
            sg.Combo(['2','3','4','5','6','7','8','9','10','11','12'], default_value='5',size=(4, 1), font=AppFont, key='farOutID') ,
            sg.Text('output Device 2',size=(12, 1), font=AppFont),
            sg.Combo(['2','3','4','5','6','7','8','9','10','11','12'], default_value='6',size=(4, 1), font=AppFont, key='outID2'),
            sg.Text('Mic.',size=(7, 1), font=AppFont),
            sg.Combo(['1','2','3','4','5','6','7'], default_value='1',size=(4, 1), font=AppFont, key='inID')]
            ]

_VARS['window'] = sg.Window('System Elite AEC real time DEMO (headphone output)',
            layout, finalize=True,
            location=(400, 120), icon='SE.ico' )

# \\  -------- PYPLOT -------- //  # for matplotlib
def draw_figure(canvas, figure):
    figure_canvas_agg = FigureCanvasTkAgg(figure, canvas)
    figure_canvas_agg.draw()
    figure_canvas_agg.get_tk_widget().pack(side='top', fill='both', expand=1)  
    return figure_canvas_agg

def drawPlot():
    _VARS['pltFig'] = plt.figure( figsize=(10.3, 5.5))

    _VARS['ax'] = _VARS['pltFig'].add_subplot(211)
    _VARS['Line_h_lms'],=_VARS['ax'].plot(_VARS['xData_acc'][:160:], _VARS['h_lmsPLT'], 'k', label = 'Coefficients of adaptive filter')
    plt.xlim(-2, 161)
    plt.ylim(-0.12, 0.12)
    plt.yticks(np.arange(-0.08, 0.09, 0.04))    
    _VARS['ax'].legend(loc='upper left')
    
    # real time (slower)
    _VARS['ax2'] = _VARS['pltFig'].add_subplot(212)
    _VARS['Line_near2'], = _VARS['ax2'].plot(_VARS['xData_acc'], _VARS['NearEndData_acc'], 'k', label = 'near_end')
    _VARS['Line_err'], = _VARS['ax2'].plot(_VARS['xData_acc'], _VARS['errOut_acc'], 'r-.', label = 'err')
    _VARS['Line_DTD'], = _VARS['ax2'].plot(_VARS['xData_acc'], _VARS['DTD_acc'], 'g--', label = 'DTD')
    plt.xlim(-2,_VARS['pltRANGE']*SIZE_X+2)
    plt.ylim(-SIZE_Y, SIZE_Y)
    plt.yticks(np.arange(-32768, 32769, 16384))

    _VARS['ax2'].legend(loc='upper left')

    plt.tight_layout()
    _VARS['fig_agg'] = draw_figure( _VARS['window']['figCanvas'].TKCanvas, _VARS['pltFig'])

def updatePlot(nearend, farend,err,dtd):
    _VARS['h_lmsPLT'][:int(values['order'])]=_VARS['h_LMS']
    _VARS['Line_h_lms'].set_ydata(_VARS['h_lmsPLT'])
    if(_VARS['pltCNT']>_VARS['pltRANGE']-1):
        _VARS['pltCNT']=0
        _VARS['NearEndData_acc'] = np.zeros( _VARS['pltRANGE']*CHUNK).astype(np.int16)  # reset
        _VARS['errOut_acc'] = np.zeros( _VARS['pltRANGE']*CHUNK).astype(np.int16)  # reset
        _VARS['DTD_acc'] = np.zeros( _VARS['pltRANGE']*CHUNK).astype(np.int16)  # reset

    _VARS['NearEndData_acc'][ _VARS['pltCNT']*CHUNK : (_VARS['pltCNT']+1)*CHUNK : ] = nearend
    _VARS['errOut_acc'][ _VARS['pltCNT']*CHUNK : (_VARS['pltCNT']+1)*CHUNK : ] = err
    _VARS['DTD_acc'][ _VARS['pltCNT']*CHUNK : (_VARS['pltCNT']+1)*CHUNK : ] = dtd

    _VARS['Line_near2'].set_ydata(_VARS['NearEndData_acc'])  # subplot(212)
    _VARS['Line_err'].set_ydata(_VARS['errOut_acc'])  # subplot(212)
    _VARS['Line_DTD'].set_ydata(_VARS['DTD_acc'])  # subplot(212)

    _VARS['pltCNT']=_VARS['pltCNT']+1
    
    _VARS['pltFig'].canvas.draw()
    _VARS['pltFig'].canvas.flush_events()
    
    
# \\  -------- PYPLOT -------- //

# INIT
rec_pAud = pyaudio.PyAudio()  #for near end playing
rec_pAud.get_default_output_device_info()
info = rec_pAud.get_host_api_info_by_index(0)
numdevices = info.get('deviceCount')
for i in range (0,numdevices):
    if rec_pAud.get_device_info_by_host_api_device_index(0,i).get('maxInputChannels')>0:
        print("Input Device id ", i, " - ", rec_pAud.get_device_info_by_host_api_device_index(0,i).get('name'))

    if rec_pAud.get_device_info_by_host_api_device_index(0,i).get('maxOutputChannels')>0:
        print("Output Device id ", i, " - ", rec_pAud.get_device_info_by_host_api_device_index(0,i).get('name'))

farpAud  = pyaudio.PyAudio()  #for far end playing
errpAud = pyaudio.PyAudio()  #for err output playing

_VARS['delaySample'] = 0
_VARS['FarEndBUF'] = np.zeros(5*CHUNK).astype(np.int16)  # for offset

# INIT Pyplot:
plot_flag = 1
_VARS['pltRANGE']=54
_VARS['pltCNT'] =0# _VARS['pltRANGE']-2   # range from 0~53
plt.style.use( 'seaborn-white')   #'dark_background' 'ggplot' , 'seaborn-darkgrid'
#https://matplotlib.org/stable/gallery/style_sheets/style_sheets_reference.html
_VARS['FarEndData'] = np.zeros(CHUNK).astype(np.int16)  # INIT
_VARS['preFAR_PLT'] = np.zeros(CHUNK).astype(np.int16)   # INIT
_VARS['NearEndData'] = np.zeros(CHUNK).astype(np.int16)  # INIT
_VARS['errOut'] = np.zeros(CHUNK).astype(np.int16)  # INIT
_VARS['DTD_data'] = np.zeros(CHUNK).astype(np.int16)  # INIT

_VARS['xData'] = np.linspace(0, CHUNK, num=CHUNK, dtype=int)
_VARS['xData_acc'] = np.linspace(0, _VARS['pltRANGE']*CHUNK, num=_VARS['pltRANGE']*CHUNK, dtype=int)
_VARS['NearEndData_acc'] = np.zeros(_VARS['pltRANGE']*CHUNK).astype(np.int16)  # INIT
_VARS['FarEndData_acc'] = np.zeros(_VARS['pltRANGE']*CHUNK).astype(np.int16)  # INIT
_VARS['errOut_acc'] = np.zeros(_VARS['pltRANGE']*CHUNK).astype(np.int16)  # INIT
_VARS['DTD_acc'] = np.zeros(_VARS['pltRANGE']*CHUNK).astype(np.int16)  # INIT
_VARS['h_lmsPLT']=np.zeros(160)
near_buff_outside = np.zeros(2*CHUNK).astype(np.int16)  
drawPlot()   

def nlms_env(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC 
    L = min(len(x)-tap+1,len(d))  
    for jj in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        #_VARS['DTD_data']=np.zeros(CHUNK).astype(np.int16) 
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            y_n = np.dot( _VARS['h_LMS'], x_n.T)  #x: far_end
            e_n = d[n]- y_n  #d: near_end

            _VARS['env_d'] = 0.99*_VARS['env_d'] + 0.01 * abs(d[n])
            _VARS['env_x'] = 0.99*_VARS['env_x'] + 0.01 * abs(x_n[0])
            _VARS['env_e'] = 0.99*_VARS['env_e'] + 0.01 * abs(e_n)
            _VARS['env_y'] = 0.99*_VARS['env_y'] + 0.01 * abs(y_n)  
            if _VARS['state0_CNT'] > _VARS['state0_CNT_LIM']:
                # calculate dynamic threshold
                dynT = _VARS['env_y'] /(_VARS['env_x'] +0.05 )+0.35
                if dynT>2:
                    dynT=2
                if dynT<0.36:
                    dynT = 0.36
                
                #if _VARS['env_d'] <= thresh * (_VARS['env_x']+0.0):   #near end < far end*th
                #if _VARS['env_e']<0.05:
                if _VARS['env_d']/(_VARS['env_x']+0.05) <= dynT: #dynamic thresh.
                    #way 1: LMS
                    #_VARS['h_LMS'] = _VARS['h_LMS'] + 2*mu *e_n * x_n  
                    #way 2: NLMS
                    temp =1/(0.0001 + np.dot( x_n, x_n) )
                    k = mu*temp
                    _VARS['h_LMS'] = _VARS['h_LMS'] + 2*k*e_n*x_n
                    # noise gate
                    err[n] = e_n
                    _VARS['DTD_data'][n] = 0
                else:
                    _VARS['state0_CNT'] = 0
                    err[n] = e_n
                    _VARS['DTD_data'][n] = 32767
            else:
                _VARS['state0_CNT'] = _VARS['state0_CNT'] +1
                err[n] = e_n
                _VARS['DTD_data'][n] =32767
    return err


def lms_Geigel(x, d, tap, mu,thresh):  #LMS adaptive filter for AEC  
    L = min(len(x)-tap+1,len(d))
    err = np.zeros(L)   # L= frame_count
    for n in range(L):  # n = 0 : L-tap-1
        x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
        y_n = np.dot( _VARS['h_LMS'], x_n.T)  #x: far_end
        e_n = d[n] - y_n  #d: near_end  
        far_end_abs_max = max(map(abs, x_n[0:32]  ))
        if( far_end_abs_max > thresh*abs(d[n]) ):
            _VARS['h_LMS'] = _VARS['h_LMS'] + 2*mu *e_n * x_n
        err[n] = e_n   
    return err

def resetGlobalVar():
    # Reset global var
    _VARS['frameCNT'] = 0
    #_VARS['playFrameCNT'] = 0
    #_VARS['errFrameCNT'] = 0
    _VARS['NearEndData']= np.zeros(CHUNK).astype(np.int16) 
    _VARS['FarEndData']=np.zeros(CHUNK).astype(np.int16) 
    _VARS['preFAR_PLT'] = np.zeros(CHUNK).astype(np.int16) 
    _VARS['errOut']=np.zeros(CHUNK).astype(np.int16) 
    _VARS['DTD_data']=np.zeros(CHUNK).astype(np.int16) 

    _VARS['FarEndBUF'] = np.zeros(5*CHUNK).astype(np.int16)  # for offset
    _VARS['h_LMS'] = np.zeros( int(values['order']) )
    _VARS['nearend_all'] = np.array([]).astype(np.int16)  # for debug
    _VARS['far_CHECK']= np.array([]).astype(np.int16)
    _VARS['near_CHECK']= np.array([]).astype(np.int16)
    _VARS['err_CHECK']= np.array([]).astype(np.int16)
    near_buff_outside = np.zeros(2*CHUNK).astype(np.int16)  

# GUI functions: 
def stop():
    if _VARS['recordStream']:
        _VARS['recordStream'].stop_stream()
        _VARS['recordStream'].close()
        #_VARS['window']['-PROG-'].update(0)  #for volume bar

    if _VARS['playStream']:
        _VARS['playStream'].stop_stream()
        _VARS['playStream'].close()

    if _VARS['errOutStream']:
        _VARS['errOutStream'].stop_stream()
        _VARS['errOutStream'].close()
    
    _VARS['window'].FindElement('Stop').Update(disabled=True)
    _VARS['window'].FindElement('Start').Update(disabled=False)


def recordCallback(in_data, frame_count, time_info, status):
    _VARS['NearEndData'] = np.frombuffer(in_data, dtype=np.int16)-255
    _VARS['nearend_all'] = np.concatenate((_VARS['nearend_all'] , _VARS['NearEndData'] ) )  # for debug

#method 2  zero-cross
    if(_VARS['frameCNT']==2):
        for n in range(2300,2700,2):
            zc1 = np.nonzero(np.diff(_VARS['nearend_all'][n:n+160] > 0))[0]
            zc1=zc1.size
            zc2 = np.nonzero(np.diff(_VARS['nearend_all'][n+161:n+320] > 0))[0]
            zc2=zc2.size
            if (zc1<0.5*zc2):
                _VARS['delaySample'] = n-42
                print(_VARS['delaySample'] )
                _VARS['shiftSample'] = 2338 - _VARS['delaySample']
                _VARS['shift128'] = 2660+_VARS['shiftSample']
                _VARS['shift100'] = 2688+_VARS['shiftSample']
                _VARS['shift160'] = 2628+_VARS['shiftSample']
                _VARS['shiftEND'] = 3811+_VARS['shiftSample']
                break
    if (_VARS['frameCNT'] ==4): #reset adaptive filter coefficients
        _VARS['h_LMS'] = np.zeros( int(values['order']) )
    _VARS['frameCNT'] = _VARS['frameCNT']+1
    return (in_data, pyaudio.paContinue)

def playFarend_Callback(in_data, frame_count, time_info, status):
    data = _VARS['wf_far'].readframes(frame_count)  #get current far end data
    _VARS['FarEndData'] = np.frombuffer(data, dtype=np.int16)  #get current far end data

    #_VARS['playFrameCNT'] = _VARS['playFrameCNT']+1
    return (data, pyaudio.paContinue)

def play_Err_NearEnd_Callback(in_data, frame_count, time_info, status):
    try:
        # len according to far end wav file
        data = np.zeros(CHUNK).astype(np.int16)

        #take previous far end samples as input
        if(int(values['order']) == 160):
            farend = _VARS['FarEndBUF'][ _VARS['shift160'] :_VARS['shiftEND']]
            _VARS['preFAR_PLT'] = farend[159::]
        elif(int(values['order']) == 128):
            farend = _VARS['FarEndBUF'][ _VARS['shift128'] :_VARS['shiftEND']]
            _VARS['preFAR_PLT'] = farend[127::]
        elif(int(values['order']) == 100):
            farend = _VARS['FarEndBUF'][ _VARS['shift100']:_VARS['shiftEND']]
            _VARS['preFAR_PLT'] = farend[99::]

        if  _VARS['frameCNT']>12 and _VARS['frameCNT']<170:
            _VARS['near_CHECK'] = np.concatenate(( _VARS['near_CHECK'] , _VARS['NearEndData'] ) ) # for debug
            _VARS['far_CHECK'] = np.concatenate(( _VARS['far_CHECK'] , _VARS['preFAR_PLT'] ) ) # for debug
            _VARS['err_CHECK'] = np.concatenate(( _VARS['err_CHECK'] , _VARS['errOut'] ) ) # for debug
        
        # Acoustic echo cancellation by LMS adaptive filter 
        #err = lms_Geigel(farend/32768, _VARS['NearEndData']/32768, int(values['order']), float(values['mu']), 0.5 )
        err = nlms_env(farend/32768, _VARS['NearEndData']/32768, int(values['order']), float(values['mu']) ,1.125, 1 )
        _VARS['errOut'] =np.int16(err*32767)  
   
        if values['outChoice'] == 'near_end':
            data=_VARS['NearEndData']
        if values['outChoice'] == 'err_out':
            data=_VARS['errOut']
        data = np.chararray.tobytes(data.astype(np.int16))

        # ----------update buffer----------   #new way
        _VARS['FarEndBUF'] = np.concatenate(( _VARS['FarEndBUF'] [CHUNK:] , _VARS['FarEndData'] ))
    except:
        data = np.zeros(CHUNK).astype(np.int16)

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
    _VARS['shift128'] = 2660 
    _VARS['shift100'] = 2688  
    _VARS['shift160'] = 2628
    _VARS['shiftEND'] = 3811

    # ---------Envelope Initialization/Reset---------
    _VARS['env_d']=0.001
    _VARS['env_x']=0.001
    _VARS['env_e']=0.001
    _VARS['env_y']=0.001
    
    FARENDfile = values['farendFile']+'.wav'  # prepare for playing far end wav file
    _VARS['wf_far'] = wave.open(FARENDfile, 'rb')
    fs = _VARS['wf_far'].getframerate()
    print('fs = '+ str(fs) + ' (Hz)')
    SR, _VARS['offline_far'] = wavfile.read( FARENDfile )
    _VARS['offline_CNT'] = int( len(_VARS['offline_far'])/CHUNK )

    # ---------Noise Gate Initialization/Reset-------
    _VARS['GATE_state'] = 0
    _VARS['prev_GATE_state'] = 0
    _VARS['state0_CNT_LIM'] = int(fs/1.6)
    _VARS['state0_CNT'] = _VARS['state0_CNT_LIM']+1
    _VARS['state1_CNT_LIM'] = int(fs/16)
    _VARS['state1_CNT'] = _VARS['state1_CNT_LIM']+1
    #-------------------------------------------
        
    _VARS['recordStream'] = rec_pAud.open(
                format=pyaudio.paInt16,  # prepare for record near end in real time
                channels=1,
                rate=fs,
                input=True,
                input_device_index =int(values['inID']),
                frames_per_buffer=CHUNK,
                stream_callback=recordCallback)
    
    
    _VARS['playStream'] = farpAud.open(
                format=farpAud.get_format_from_width(_VARS['wf_far'].getsampwidth()),# prepare for far end playing
                channels=1,  # far-end output
                rate=fs,  
                output=True,
                output_device_index =int(values['farOutID']),
                stream_callback=playFarend_Callback)

    _VARS['errOutStream'] = errpAud.open(
                format=pyaudio.paInt16,# prepare for err out playing
                channels=1,  # result output
                rate=fs,  
                output=True,
                output_device_index =int(values['outID2']),
                stream_callback=play_Err_NearEnd_Callback)
    
    _VARS['recordStream'].start_stream()
    _VARS['playStream'].start_stream()
    _VARS['errOutStream'].start_stream()


# MAIN LOOP
while True:
    event, values = _VARS['window'].read(timeout=TIMEOUT)
    if event == sg.WIN_CLOSED or event == 'Exit':
        stop()
        rec_pAud.terminate()
        farpAud.terminate()
        errpAud.terminate()
        break
    if event == 'Start':
        record_and_play()
        plot_flag = 0
    if event == 'Stop':
        stop()
        plot_flag = 1

    #elif _VARS['NearEndData'].size != 0:
    elif _VARS['FarEndData'].size >1020 and plot_flag  ==0:
        updatePlot(near_buff_outside[:CHUNK],_VARS['preFAR_PLT'],_VARS['errOut'],_VARS['DTD_data'])     # for accumulation plot
        near_buff_outside= np.concatenate(( near_buff_outside [CHUNK:] , _VARS['NearEndData'] ))
        # disable @11/4
    if (_VARS['frameCNT'] > ( _VARS['offline_CNT'] + 2) ):
        _VARS['recordStream'].stop_stream()
        _VARS['recordStream'].close()
        _VARS['errOutStream'].stop_stream()
        _VARS['errOutStream'].close()
    #if max(map(abs,_VARS['h_LMS']))>4:
    #    _VARS['h_LMS'] = np.zeros( int(values['order']) )
_VARS['window'].close()


from scipy.io.wavfile import write
#nearend_out = near_end * ii16.max
#near_end_file=targetFile+'_nearend.wav'
write('far_realtimeData1112_case5.wav',8000, _VARS['far_CHECK'])
write('near_realtimeData1112_case5.wav',8000, _VARS['near_CHECK'])
#write('err_realtimeData1108_vol90.wav',8000, _VARS['err_CHECK'])
#write('farOriginal.wav',8000, _VARS['far_debug'])
#write('nearOriginal.wav',8000, _VARS['near_debug'])
#plt.plot(_VARS['far_CHECK'],'k')
#plt.plot(_VARS['near_CHECK'],'--')
#plt.plot(_VARS['err_CHECK'],'--')

# calculate dB
#temp1 = sum(map(lambda x:abs(x), _VARS['near_CHECK'][5000:50000]/32768 ))
#temp2 = sum(map(lambda x:abs(x), _VARS['err_CHECK'][5000:50000]/32768 ))
#db = 20*np.log10(temp1) - 20*np.log10(temp2)
