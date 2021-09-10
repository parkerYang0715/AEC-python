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
            'NearEndData': np.array([]), #near end (plot)  # from recording
            'FarEndData': np.array([]), #far end (plot)       # from wav file
            #'FarEndBuffer': np.array([]),
            'FarEndPrev1': np.array([]),  # for far end offset
            'FarEndPrev2': np.array([]),  # for far end offset
            'FarEndPrev3': np.array([]),  # for far end offset
            'FarEndPrev4': np.array([]),  # for far end offset
            'FarEndPrev5': np.array([]),  # for far end offset
            'farend_all': np.array([]), # for debug
            'nearend_all': np.array([]),  # for debug
            'errOut': np.array([]),  #AEC output (plot)
            'wf_far': False,   #far end wav file object
            'fig_agg': False,
            'pltFig': False,
            'ax': False,
            'ax2': False,
            'xData': False,
            'Line_far': False,
            'Line_near': False,
            'Line_near2': False,
            'Line_err': False,
            'h_LMS': False,
            'AEC_ONoff': False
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
            sg.Combo(['pno','sp02','sp01_speech_16k','AECtest_sine','sineWav360Hz','flower_16k_cut_mono'], default_value='pno',size=(16, 1), font=AppFont, key='farendFile') ],
            [sg.Text('adaptive filter order',size=(18, 1), font=AppFont),
            sg.Combo(['80','100','128','160','240'], default_value='128',size=(16, 1), font=AppFont, key='order') ],
            [sg.Text('step size',size=(18, 1), font=AppFont),
            sg.Combo(['0.002','0.003','0.004','0.005','0.006'], default_value='0.004',size=(16, 1), font=AppFont, key='mu') ]
            ]

_VARS['window'] = sg.Window('System Elite AEC real time DEMO',
            layout, finalize=True,
            location=(400, 120) )

# \\  -------- PYPLOT -------- //  # for matplotlib
def draw_figure(canvas, figure):
    figure_canvas_agg = FigureCanvasTkAgg(figure, canvas)
    figure_canvas_agg.draw()
    figure_canvas_agg.get_tk_widget().pack(side='top', fill='both', expand=1)  # to do to set canvas wider! (not solved yet)
    return figure_canvas_agg

def drawPlot():
    _VARS['pltFig'] = plt.figure( figsize=(11, 6) )
    
    _VARS['ax'] = _VARS['pltFig'].add_subplot(211)
    _VARS['Line_far'], = _VARS['ax'].plot(_VARS['xData'], _VARS['FarEndData'], 'k', label = 'far_end')  
    _VARS['Line_near'], = _VARS['ax'].plot(_VARS['xData'],_VARS['NearEndData'], 'r--', label = 'near_end')
    plt.xlim(-2,SIZE_X+2)
    plt.ylim(-SIZE_Y, SIZE_Y)
    plt.yticks(np.arange(-32768, 32769, 16384))
    _VARS['ax'] .legend(loc='upper left')
    
    _VARS['ax2'] = _VARS['pltFig'].add_subplot(212)
    _VARS['Line_near2'], = _VARS['ax2'].plot(_VARS['xData'], _VARS['NearEndData'], 'r--', label = 'near_end')
    _VARS['Line_err'], = _VARS['ax2'].plot(_VARS['xData'], _VARS['errOut'], 'g-.', label = 'err')
    plt.xlim(-2,SIZE_X+2)
    plt.ylim(-SIZE_Y, SIZE_Y)
    plt.yticks(np.arange(-32768, 32769, 16384))
    _VARS['ax2'] .legend(loc='upper left')

    plt.tight_layout()
    _VARS['fig_agg'] = draw_figure( _VARS['window']['figCanvas'].TKCanvas, _VARS['pltFig'])

def updatePlot(nearend, farend,err):

    _VARS['Line_far'].set_ydata(farend)     
    _VARS['Line_near'].set_ydata(nearend)
    _VARS['Line_near2'].set_ydata(nearend)
    _VARS['Line_err'].set_ydata(err) 
    
    _VARS['pltFig'].canvas.draw()
    _VARS['pltFig'].canvas.flush_events()
    
    
# \\  -------- PYPLOT -------- //

# INIT
pAud = pyaudio.PyAudio()  #for near end playing
farpAud  = pyaudio.PyAudio()  #for far end playing
_VARS['NearEndData'] = np.zeros(CHUNK).astype(np.int16)  # INIT
_VARS['FarEndData'] = np.zeros(CHUNK).astype(np.int16)  # INIT
_VARS['errOut'] = np.zeros(CHUNK).astype(np.int16)  # INIT

# INIT Pyplot:
plt.style.use( 'seaborn-white')     #'dark_background' 'ggplot' , 'seaborn-darkgrid'
# 'seaborn-pastel', 'seaborn-poster', 'seaborn-talk', 'seaborn-ticks',
# 'seaborn-white', 'seaborn-whitegrid', 'seaborn', 'Solarize_Light2'
#https://matplotlib.org/stable/gallery/style_sheets/style_sheets_reference.html

_VARS['xData'] = np.linspace(0, CHUNK, num=CHUNK, dtype=int)
drawPlot()   # for matplotlib

# farend: x[-tap+1], ... , x[0]    ,   x[1] , ... ,  x[frame_count-1]
#   =>    x[0]   ,      ...,  x[tap-1],  x[tap], ..., x [frame_count+tap-2]
  
def lms(x, d, tap, mu,thresh,Loop):  #LMS adaptive filter for AEC  # to do:  need to consider previous buffer
    L = min(len(x)-tap+1,len(d))  # if len(x)=1024+127 => L=1024+127-128+1=1024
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
                _VARS['h_LMS'] = _VARS['h_LMS'] + 2*mu *e_n * x_n
            err[n] = e_n   #has been modified @ 2021/Sep/8  11:24 p.m.
    return err

# GUI functions: 
def stop():
    if _VARS['recordStream']:
        _VARS['recordStream'].stop_stream()
        _VARS['recordStream'].close()
        #_VARS['window']['-PROG-'].update(0)  #for volume bar
        _VARS['window'].FindElement('Stop').Update(disabled=True)
        _VARS['window'].FindElement('Start').Update(disabled=False)

    if _VARS['playStream']:
        _VARS['playStream'].stop_stream()
        _VARS['playStream'].close()

    #reset global var
    _VARS['h_LMS'] = np.array([])
    _VARS['NearEndData']= np.array([]) 
    _VARS['FarEndData']=np.array([]) 
    #_VARS['FarEndBuffer']= np.array([])
    _VARS['errOut']=np.array([])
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

    #farend = np.concatenate((_VARS['FarEndBuffer'] ,_VARS['FarEndData']))
    #take previous far end samples as input
    #farend = np.concatenate((_VARS['FarEndPrev5'][ CHUNK - int(values['order'])+1 : : ], _VARS['FarEndPrev4'] )) #way1
    farend = np.concatenate((_VARS['FarEndPrev5'][ 987 : : ], _VARS['FarEndPrev4'] )) #way2 1024-127+91=988
    farend = np.concatenate( (farend,_VARS['FarEndPrev3'][:90:]) )
    # Acoustic echo cancellation by LMS adaptive filter
    err = lms(farend/32767, _VARS['NearEndData']/32767, int(values['order']), 0.004,0.5,1)  
    
    _VARS['errOut'] =np.int16(err*32767)  #_VARS['NearEndData'] #  #np.zeros( int(0.5*len(data)) ).astype(np.int16)

    #----test output sin wave at ch2-----
    #t_samples = np.arange(frame_count)
    #waveform = np.sin(2 * np.pi * 512 * t_samples / 16000)
    #waveform *= 0.7
    #_VARS['errOut']= np.int16(waveform * 32767)
    #----end test output sin wave at ch2----

    # len according to far end wav file
    data = np.zeros(len(data)).astype(np.int16)
    data[::2]=_VARS['FarEndData']
    data[1::2]=_VARS['errOut']
    data = np.chararray.tobytes(data.astype(np.int16))

    # len according to err output
    #data = np.zeros(2048).astype(np.int16) #2048=2*CHUNK
    ###data[::2]=np.concatenate( (_VARS['FarEndData'], np.zeros(CHUNK-len(_VARS['FarEndData']) ).astype(np.int16)  ) ) #way1
    #data[::2]=np.pad( _VARS['FarEndData'] , (0, CHUNK-len(_VARS['FarEndData']) ) )#way2
    #data[1::2]=np.pad( _VARS['errOut'], (0, CHUNK-len( _VARS['errOut'] ) ) )  #_VARS['errOut']
    #data = np.chararray.tobytes(data.astype(np.int16))

    #_VARS['FarEndBuffer'] = _VARS['FarEndData'][ len(_VARS['FarEndData']) - int(values['order'])+1 :  : 1]
    # update buffer
    _VARS['FarEndPrev5'] =_VARS['FarEndPrev4']
    _VARS['FarEndPrev4'] =_VARS['FarEndPrev3']
    _VARS['FarEndPrev3'] =_VARS['FarEndPrev2']
    _VARS['FarEndPrev2'] =_VARS['FarEndPrev1']
    _VARS['FarEndPrev1'] =_VARS['FarEndData']  # _VARS['FarEndData'] = current far end 
    _VARS['farend_all']= np.concatenate((['farend_all'] ,_VARS['FarEndData']  ) )  # for debug
    return (data, pyaudio.paContinue)

def record_and_play():
    _VARS['window'].FindElement('Stop').Update(disabled=False)
    _VARS['window'].FindElement('Start').Update(disabled=True)

    # -----------INIT AEC-----------
    _VARS['h_LMS'] = np.zeros( int(values['order']) )
    #_VARS['FarEndBuffer'] = np.zeros( int(values['order'])-1 ).astype(np.int16)

    _VARS['nearend_all'] = np.zeros( 1 ).astype(np.int16)  # for debug
    _VARS['farend_all'] = np.zeros( 1 ).astype(np.int16)    # for debug
    
    
    _VARS['FarEndPrev1'] = np.zeros(CHUNK).astype(np.int16)  # for offset
    _VARS['FarEndPrev2'] = np.zeros(CHUNK).astype(np.int16)  # for offset
    _VARS['FarEndPrev3'] = np.zeros(CHUNK).astype(np.int16)  # for offset
    _VARS['FarEndPrev4'] = np.zeros(CHUNK).astype(np.int16)  # for offset
    _VARS['FarEndPrev5'] = np.zeros(CHUNK).astype(np.int16)  # for offset

    FARENDfile = values['farendFile']+'.wav'  # prepare for playing far end wav file
    _VARS['wf_far'] = wave.open(FARENDfile, 'rb')
    fs = _VARS['wf_far'].getframerate()
    #_VARS['errOut'] = np.zeros(CHUNK)
    _VARS['recordStream'] = pAud.open(
                format=pyaudio.paInt16,  # prepare for record near end in real time
                channels=1,
                rate=fs,
                input=True,
                frames_per_buffer=CHUNK,
                stream_callback=recordCallback)
    
    
    _VARS['playStream'] = farpAud.open(
                format=farpAud.get_format_from_width(_VARS['wf_far'].getsampwidth()),# prepare for far end playing
                channels=2,#_VARS['wf_far'].getnchannels(),
                # because I want to write AEC err output on CH2
                rate=fs,  #_VARS['wf_far'].getframerate(),
                output=True,
                stream_callback=playFarend_Callback)
                
    _VARS['recordStream'].start_stream()
    _VARS['playStream'].start_stream()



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
        updatePlot(_VARS['NearEndData'],_VARS['FarEndData'],_VARS['errOut'])     # for matplotlib   
       

_VARS['window'].close()


# NOTE: if you want to store the stream data (either play or record)
# create a global var:  eg. _VARS['nearend_all'] = []
# while stream:
#       _VARS['NearEndData'] = np.frombuffer(in_data, dtype=np.int16)
#       _VARS['nearend_all'].append(_VARS['NearEndData'])
# Then we get all near-end data during the stream
#find offset in shell

#from scipy.io import wavfile
#SR, far = wavfile.read( 'pno.wav' )

#plt.plot(far[2700:9600], color='black', linewidth = 0.7,label = "far_end")
#plt.plot(_VARS['nearend_all'][2700+4096:9600+4096], color='red', linestyle='dashed',  linewidth = 0.7,label = "near_end")
#plt.legend(loc='upper left')
#plt.show()

###plt.plot(_VARS['farend_all'], color='black', linewidth = 0.7,label = "far_end")  ---has some problem--

# offset ~ 4000
# current near end
# [0:1000]
#previous far end
# [-4000,-3000]
