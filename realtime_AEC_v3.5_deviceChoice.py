import PySimpleGUI as sg
import pyaudio  #record /play stream
import numpy as np
import wave  # read far end wav file
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# VARS CONSTS:
_VARS = {'window': False,
            'recordStream': False,        # near end recording
            'playStream': False,  # far end playing
            'errOutStream': False,  # far end playing
            'NearEndData': np.array([]), #near end (plot)  # from recording
            'NearEndData_acc': np.array([]), #near end (plot)   for subplot(212)
            'FarEndData_acc': np.array([]), #far end (plot)   for subplot(211)
            'FarEndData': np.array([]), #far end (plot)       # from wav file
            'preFAR_PLT': np.array([]),
            'FarEndPrev1': np.array([]),  # for far end offset
            'FarEndPrev2': np.array([]),  # for far end offset
            'FarEndPrev3': np.array([]),  # for far end offset
            'FarEndPrev4': np.array([]),  # for far end offset
            'FarEndPrev5': np.array([]),  # for far end offset
            #'farend_all': np.array([]), # for debug
            'nearend_all': np.array([]),  # for debug
            'errOut': np.array([]),  #AEC output (plot)
            'errOut_acc': np.array([]),  #AEC output (plot) for subplot(212)
            'pltCNT': False,  #count for subplot(212)
            'wf_far': False,   #far end wav file object
            'fig_agg': False,
            'pltFig': False,
            'ax': False,
            'ax2': False,
            'xData': False,
            'xData_acc': False,  #for subplot(212)
            'Line_far': False,
            'Line_near': False,
            'Line_near2': False,
            'Line_err': False,
            'pltRANGE': False,
            'h_LMS': False,
            'AEC_ONoff': False,
            'env_d': False,
            'env_x': False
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
            sg.Text('AEC ON:1 OFF:0',size=(13, 1), font=AppFont),
            sg.Combo(['1','0'], default_value='1',size=(8, 1), font=AppFont, key='ON_OFF'),
            sg.Text('Choose wav files',size=(15, 1), font=AppFont),
            sg.Combo(['pno','sp02_p','sp01_16k','AECtest_sine2','sineWav360Hz','sineWav400Hz',
                      'flower_16k_cut_mono','dream_16k_cut_mono','TakeOn_Me_16k',
                      'underPrressure_16k'], default_value='pno',size=(16, 1), font=AppFont, key='farendFile') ],
            [sg.Text('adaptive filter order',size=(18, 1), font=AppFont),
            sg.Combo(['100','128','160'], default_value='128',size=(15, 1), font=AppFont, key='order') ,
            sg.Text('step size',size=(14, 1), font=AppFont),
            sg.Combo(['0.002','0.004','0.006','0.008'], default_value='0.004',size=(15, 1), font=AppFont, key='mu') ],
            [sg.Text('farend play Device',size=(15, 1), font=AppFont),
            sg.Combo(['3','4','5','6','7','8','9','10'], default_value='5',size=(4, 1), font=AppFont, key='farOutID') ,
            sg.Text('output Device 2',size=(12, 1), font=AppFont),
            sg.Combo(['3','4','5','6','7','8','9','10'], default_value='6',size=(4, 1), font=AppFont, key='outID2'),
            sg.Text('Mic.',size=(7, 1), font=AppFont),
            sg.Combo(['2','3','4','5','6','7','8','9','10'], default_value='3',size=(4, 1), font=AppFont, key='inID')]

            ]

_VARS['window'] = sg.Window('System Elite AEC real time DEMO',
            layout, finalize=True,
            location=(400, 120), icon='SE.ico' )

# \\  -------- PYPLOT -------- //  # for matplotlib
def draw_figure(canvas, figure):
    figure_canvas_agg = FigureCanvasTkAgg(figure, canvas)
    figure_canvas_agg.draw()
    figure_canvas_agg.get_tk_widget().pack(side='top', fill='both', expand=1)  
    return figure_canvas_agg

def drawPlot():
    _VARS['pltFig'] = plt.figure( figsize=(10, 5.2))
    # real time (faster)
    _VARS['ax'] = _VARS['pltFig'].add_subplot(211)
    #_VARS['Line_far'], = _VARS['ax'].plot(_VARS['xData'], _VARS['FarEndData'], 'k', label = 'far_end')  
    #_VARS['Line_near'], = _VARS['ax'].plot(_VARS['xData'],_VARS['NearEndData'], 'r--', label = 'near_end')
    #plt.xlim(-2,SIZE_X+2)

    # real time (slower)
    _VARS['Line_far'], = _VARS['ax'].plot(_VARS['xData_acc'], _VARS['FarEndData_acc'], 'k', label = 'far_end')  
    _VARS['Line_near'], = _VARS['ax'].plot(_VARS['xData_acc'], _VARS['NearEndData_acc'], 'r--', label = 'near_end')
    plt.xlim(-2,_VARS['pltRANGE']*SIZE_X+2)
    
    plt.ylim(-SIZE_Y, SIZE_Y)

    
    plt.yticks(np.arange(-32768, 32769, 16384))
    _VARS['ax'].legend(loc='upper left')
    
    # real time (slower)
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
    # ------------subplot(211)----------
    #_VARS['Line_far'].set_ydata(farend)     
    #_VARS['Line_near'].set_ydata(nearend)
    # -------end subplot(211)-----------

    # ----------- subplot(212)-----------
    if(_VARS['pltCNT']>_VARS['pltRANGE']-1):
        _VARS['pltCNT']=0
        _VARS['FarEndData_acc'] = np.zeros( _VARS['pltRANGE']*CHUNK).astype(np.int16)  # reset
        _VARS['NearEndData_acc'] = np.zeros( _VARS['pltRANGE']*CHUNK).astype(np.int16)  # reset
        _VARS['errOut_acc'] = np.zeros( _VARS['pltRANGE']*CHUNK).astype(np.int16)  # reset

    _VARS['FarEndData_acc'][ _VARS['pltCNT']*CHUNK : (_VARS['pltCNT']+1)*CHUNK : ] = farend
    _VARS['NearEndData_acc'][ _VARS['pltCNT']*CHUNK : (_VARS['pltCNT']+1)*CHUNK : ] = nearend
    _VARS['errOut_acc'][ _VARS['pltCNT']*CHUNK : (_VARS['pltCNT']+1)*CHUNK : ] = err

    _VARS['Line_far'].set_ydata( _VARS['FarEndData_acc'] )    # subplot(211)
    _VARS['Line_near'].set_ydata(_VARS['NearEndData_acc'])  # subplot(211)
    _VARS['Line_near2'].set_ydata(_VARS['NearEndData_acc'])  # subplot(212)
    _VARS['Line_err'].set_ydata(_VARS['errOut_acc'])  # subplot(212)

    _VARS['pltCNT']=_VARS['pltCNT']+1
    # -------end subplot(212)-----------
    
    _VARS['pltFig'].canvas.draw()
    _VARS['pltFig'].canvas.flush_events()
    
    
# \\  -------- PYPLOT -------- //

# INIT
pAud = pyaudio.PyAudio()  #for near end playing
pAud.get_default_output_device_info()
info = pAud.get_host_api_info_by_index(0)
numdevices = info.get('deviceCount')
for i in range (0,numdevices):
    if pAud.get_device_info_by_host_api_device_index(0,i).get('maxInputChannels')>0:
        print("Input Device id ", i, " - ", pAud.get_device_info_by_host_api_device_index(0,i).get('name'))

    if pAud.get_device_info_by_host_api_device_index(0,i).get('maxOutputChannels')>0:
        print("Output Device id ", i, " - ", pAud.get_device_info_by_host_api_device_index(0,i).get('name'))

farpAud  = pyaudio.PyAudio()  #for far end playing

errpAud = pyaudio.PyAudio()  #for err output playing

_VARS['FarEndPrev1'] = np.zeros(CHUNK).astype(np.int16)  # for offset
_VARS['FarEndPrev2'] = np.zeros(CHUNK).astype(np.int16)  # for offset
_VARS['FarEndPrev3'] = np.zeros(CHUNK).astype(np.int16)  # for offset
_VARS['FarEndPrev4'] = np.zeros(CHUNK).astype(np.int16)  # for offset
_VARS['FarEndPrev5'] = np.zeros(CHUNK).astype(np.int16)  # for offset

# INIT Pyplot:
_VARS['pltRANGE']=54
_VARS['pltCNT'] =0# _VARS['pltRANGE']-2   # range from 0~53
plt.style.use( 'seaborn-white')     #'dark_background' 'ggplot' , 'seaborn-darkgrid'
# 'seaborn-pastel', 'seaborn-poster', 'seaborn-talk', 'seaborn-ticks',
# 'seaborn-white', 'seaborn-whitegrid', 'seaborn', 'Solarize_Light2'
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
drawPlot()   
  
def lms_DTD_signalEnv(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC  # to do:  need to consider previous buffer
    L = min(len(x)-tap+1,len(d))  
    #print(L)
    #_VARS['h_LMS'] = np.zeros(tap)
    for k in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            d_n = d[n]   # n = 0 : frame_count-1
            #y_n =  np.dot( _VARS['h_LMS'], x_n.T)  #x: far_end
            y_n = _VARS['AEC_ONoff'] * np.dot( _VARS['h_LMS'], x_n.T)  #x: far_end
            e_n = d_n - y_n  #d: near_end

            _VARS['env_d'] = 0.99*_VARS['env_d'] + 0.01 * abs(d[n])
            _VARS['env_x'] = 0.99*_VARS['env_x'] + 0.01 * abs(x[n])
            
            #far_end_abs_max = max(map(abs, x_n[0:32]  ))
            #if( far_end_abs_max > thresh*abs(d[n]) ):
            if _VARS['env_d']  <= thresh * ( _VARS['env_x'] + 0.01 ):
                _VARS['h_LMS'] = _VARS['h_LMS'] + _VARS['AEC_ONoff']*2*mu *e_n * x_n
            err[n] = e_n   
    return err

def lms(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC  # to do:  need to consider previous buffer
    L = min(len(x)-tap+1,len(d))  
    #print(L)
    #_VARS['h_LMS'] = np.zeros(tap)
    for k in range(0,Loop):
        err = np.zeros(L)   # L= frame_count
        for n in range(L):  # n = 0 : L-tap-1
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n-1],x[tap+n-2],...,x[n]  ]
            d_n = d[n]   # n = 0 : frame_count-1
            #y_n =  np.dot( _VARS['h_LMS'], x_n.T)  #x: far_end
            y_n = _VARS['AEC_ONoff'] * np.dot( _VARS['h_LMS'], x_n.T)  #x: far_end
            e_n = d_n - y_n  #d: near_end
            
            far_end_abs_max = max(map(abs, x_n[0:32]  ))
            if( far_end_abs_max > thresh*abs(d[n]) ):
                _VARS['h_LMS'] = _VARS['h_LMS'] + _VARS['AEC_ONoff']*2*mu *e_n * x_n
            err[n] = e_n   
    return err


# GUI functions: 
def stop():
    if _VARS['recordStream']:
        _VARS['recordStream'].stop_stream()
        _VARS['recordStream'].close()

        _VARS['window'].FindElement('Stop').Update(disabled=True)
        _VARS['window'].FindElement('Start').Update(disabled=False)

    if _VARS['playStream']:
        _VARS['playStream'].stop_stream()
        _VARS['playStream'].close()

    if _VARS['errOutStream']:
        _VARS['errOutStream'].stop_stream()
        _VARS['errOutStream'].close()

    #reset global var
    _VARS['h_LMS'] = np.array([])
    _VARS['NearEndData']= np.array([]) 
    _VARS['FarEndData']=np.array([]) 
    _VARS['preFAR_PLT'] = np.zeros(CHUNK).astype(np.int16) 
    _VARS['errOut'] = np.zeros(CHUNK).astype(np.int16) 
    _VARS['FarEndPrev1'] = np.zeros(CHUNK).astype(np.int16)  # for offset
    _VARS['FarEndPrev2'] = np.zeros(CHUNK).astype(np.int16)  # for offset
    _VARS['FarEndPrev3'] = np.zeros(CHUNK).astype(np.int16)  # for offset
    _VARS['FarEndPrev4'] = np.zeros(CHUNK).astype(np.int16)  # for offset
    _VARS['FarEndPrev5'] = np.zeros(CHUNK).astype(np.int16)  # for offset


def recordCallback(in_data, frame_count, time_info, status):
    _VARS['NearEndData'] = np.frombuffer(in_data, dtype=np.int16)
    _VARS['nearend_all'] = np.concatenate((_VARS['nearend_all'] , _VARS['NearEndData'] ) )  # for debug
    return (in_data, pyaudio.paContinue)

def playFarend_Callback(in_data, frame_count, time_info, status):
    data = _VARS['wf_far'].readframes(frame_count)  #get current far end data
    _VARS['FarEndData'] = np.frombuffer(data, dtype=np.int16)  #get current far end data
    
    #take previous far end samples as input
    if(int(values['order']) == 128):
        farend = np.concatenate((_VARS['FarEndPrev5'][ 968 : : ], _VARS['FarEndPrev4'] )) 
        farend = np.concatenate( (farend,_VARS['FarEndPrev3'][:71:]) )
        _VARS['preFAR_PLT'] = farend[127::]
    elif(int(values['order']) == 100):
        farend = np.concatenate((_VARS['FarEndPrev5'][ 996 : : ], _VARS['FarEndPrev4'] )) 
        farend = np.concatenate( (farend,_VARS['FarEndPrev3'][:71:]) )
        _VARS['preFAR_PLT'] = farend[99::]
    #elif(int(values['order']) == 80):
    #    farend = np.concatenate((_VARS['FarEndPrev4'][ 12 : : ], _VARS['FarEndPrev3'][:91:] ))
    #    _VARS['preFAR_PLT'] = farend[79::]
    elif(int(values['order']) == 160):
        farend = np.concatenate((_VARS['FarEndPrev5'][ 936 : : ], _VARS['FarEndPrev4'] )) 
        farend = np.concatenate( (farend,_VARS['FarEndPrev3'][:71:]) )
        _VARS['preFAR_PLT'] = farend[159::]
    #if(int(values['order']) == 64):
    #else:
    #    farend = np.concatenate((_VARS['FarEndPrev4'][ 28 : : ], _VARS['FarEndPrev3'][:91:] ))
    #    _VARS['preFAR_PLT'] = farend[63::]

    # test print far end length
    #print('len of farend='+str(len(farend)))
    #print(str( int(values['order']) +1023   ))
    # Acoustic echo cancellation by LMS adaptive filter
    #err = lms(farend/32767, _VARS['NearEndData']/32767, int(values['order']), 0.004,0.5,1)
    err = lms_DTD_signalEnv(farend/32767, _VARS['NearEndData']/32767, int(values['order']), 0.004,0.9,1)
    #err=err*1.5 #enhance the err output (make it obvious to observe)
    _VARS['errOut'] =np.int16(err*32767)  #_VARS['NearEndData'] #  #np.zeros( int(0.5*len(data)) ).astype(np.int16)

    try:
        # len according to far end wav file
        data = np.zeros(len(data)).astype(np.int16)
        data[::2]=_VARS['FarEndData']
        #data[1::2]=_VARS['errOut']
        data = np.chararray.tobytes(data.astype(np.int16))

        # update buffer
        _VARS['FarEndPrev5'] =_VARS['FarEndPrev4']
        _VARS['FarEndPrev4'] =_VARS['FarEndPrev3']
        _VARS['FarEndPrev3'] =_VARS['FarEndPrev2']
        _VARS['FarEndPrev2'] =_VARS['FarEndPrev1']
        _VARS['FarEndPrev1'] =_VARS['FarEndData']  # _VARS['FarEndData'] = current far end 
    except:
        data = np.zeros(len(data)).astype(np.int16)
        data[::2]=_VARS['FarEndData']
        #data[1:1+len(_VARS['errOut']):2]=_VARS['errOut']
        data = np.chararray.tobytes(data.astype(np.int16))


    return (data, pyaudio.paContinue)

def play_Err_NeanEnd_Callback(in_data, frame_count, time_info, status):
    try:
        # len according to far end wav file
        data = np.zeros(2*len(_VARS['NearEndData'])).astype(np.int16)
        #data[::2]=_VARS['NearEndData']
        data[1::2]=_VARS['errOut']
        data = np.chararray.tobytes(data.astype(np.int16))
    except:
        data = np.zeros(2*len(_VARS['NearEndData'])).astype(np.int16)
        data[::2]=_VARS['NearEndData']
        #errLen = len(_VARS['errOut'])
        #data[1:2*errLen:2]=_VARS['errOut']
        data = np.chararray.tobytes(data.astype(np.int16))
    
    return (data, pyaudio.paContinue)

def record_and_play():
    _VARS['window'].FindElement('Stop').Update(disabled=False)
    _VARS['window'].FindElement('Start').Update(disabled=True)

    # -----------INIT AEC-----------
    _VARS['h_LMS'] = np.zeros( int(values['order']) )
    #_VARS['FarEndBuffer'] = np.zeros( int(values['order'])-1 ).astype(np.int16)

    _VARS['nearend_all'] = np.zeros( 1 ).astype(np.int16)  # for debug
    #_VARS['farend_all'] = np.zeros( 1 ).astype(np.int16)    # for debug
    
    _VARS['env_d']=0.00001
    _VARS['env_x']=0.00001
    FARENDfile = values['farendFile']+'.wav'  # prepare for playing far end wav file
    _VARS['wf_far'] = wave.open(FARENDfile, 'rb')
    fs = _VARS['wf_far'].getframerate()
    #_VARS['errOut'] = np.zeros(CHUNK)
    _VARS['recordStream'] = pAud.open(
                format=pyaudio.paInt16,  # prepare for record near end in real time
                channels=1,
                rate=fs,
                input=True,
                input_device_index =int(values['inID']),
                frames_per_buffer=CHUNK,
                stream_callback=recordCallback)
    
    
    _VARS['playStream'] = farpAud.open(
                format=farpAud.get_format_from_width(_VARS['wf_far'].getsampwidth()),# prepare for far end playing
                channels=2,
                rate=fs,  
                output=True,
                output_device_index =int(values['farOutID']),
                stream_callback=playFarend_Callback)
    
    _VARS['errOutStream'] = errpAud.open(
                format=pyaudio.paInt16,# prepare for err out playing
                channels=2,
                rate=fs,  
                output=True,
                output_device_index =int(values['outID2']),
                stream_callback=play_Err_NeanEnd_Callback)
    _VARS['recordStream'].start_stream()
    _VARS['playStream'].start_stream()
    _VARS['errOutStream'].start_stream()


# MAIN LOOP
while True:
    event, values = _VARS['window'].read(timeout=TIMEOUT)
    if event == sg.WIN_CLOSED or event == 'Exit':
        stop()
        pAud.terminate()
        farpAud.terminate()
        break
    if event == 'Start':
        record_and_play()
    if event == 'Stop':
        stop()


    #elif _VARS['NearEndData'].size != 0:
    elif _VARS['FarEndData'].size >1020:
        _VARS['AEC_ONoff'] = int(values['ON_OFF'])  # 1: ON ,   0: OFF
        # Update volumne meter
        #_VARS['window']['-PROG-'].update(np.amax(_VARS['NearEndData']))  # show near end volumne
        #updatePlot(_VARS['NearEndData'],_VARS['FarEndData'],_VARS['errOut'])     # for fast plot
        updatePlot(_VARS['NearEndData'],_VARS['preFAR_PLT'],_VARS['errOut'])     # for accumulation plot
    elif _VARS['FarEndData'].size <1000:
        _VARS['playStream'].stop_stream()
        _VARS['playStream'].close()
        _VARS['errOutStream'].stop_stream()
        _VARS['errOutStream'].close()

_VARS['window'].close()


# NOTE: if you want to store the stream data (either play or record)
# create a global var:  eg. _VARS['nearend_all'] = []
# while stream:
#       _VARS['NearEndData'] = np.frombuffer(in_data, dtype=np.int16)
#       _VARS['nearend_all'].append(_VARS['NearEndData'])
# Then we get all near-end data during the stream
#find offset in shell

#from scipy.io import wavfile
#SR, far = wavfile.read( 'sp01_16k.wav' )

#plt.plot(far[2700:9600], color='black', linewidth = 0.7,label = "far_end")
#plt.plot(_VARS['nearend_all'][2700+4065:9600+4065], color='red', linestyle='dashed',  linewidth = 0.7,label = "near_end")
#plt.legend(loc='upper left')
#plt.show()

###plt.plot(_VARS['farend_all'], color='black', linewidth = 0.7,label = "far_end")  ---has some problem--

# offset ~ 4000
# current near end
# [0:1000]
#previous far end
# [-4000,-3000]
