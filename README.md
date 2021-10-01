# Real-time DEMO
new version: realtime_AEC_v3.2.py  (2021/09/23)  add DTD based on signal envelope     
realtime_AEC_v3_plotAccumulation.py   (2021/09/17)      
![plot](AEC_DEMO_Python_realtime.jpg)   
![plot](AEC_DEMO_REALTIME_GUI_v1.jpg)    
NOTE1:   
if you want to change status smoothly (from AEC ON to OFF or OFF to ON), add the ON_OFF variable (1 or 0) in the adaptive update equation.     
if( far_end_abs_max > thresh*abs(d[n]) ):   
  _VARS['h_LMS'] = _VARS['h_LMS'] + _VARS['AEC_ONoff'] * 2 * mu *e_n * x_n    

NOTE2:    
The frame length = 1024    
Buffersize = order -1   eg. order = 128  buffer size = 127    
BUT!!  the OFFSET ~= 4005   (according to experiment)
So the far_end input array = f[-4005-127:-4005+1024]   =>     4005+127-1024*4=36  =>  1024-36 = 988,    127-36 = 91
&nbsp;&nbsp;farend = np.concatenate((_VARS['FarEndPrev5'][ 988 : : ], _VARS['FarEndPrev4'] ))       
&nbsp;&nbsp;farend = np.concatenate( (farend,_VARS['FarEndPrev3'][:91:]) )

Similarly,
&nbsp;&nbsp;  elif(int(values['order']) == 100):    
&nbsp;&nbsp;&nbsp;&nbsp;  farend = np.concatenate((_VARS['FarEndPrev5'][ 1016 : : ], _VARS['FarEndPrev4'] ))     
&nbsp;&nbsp;&nbsp;&nbsp;  farend = np.concatenate( (farend,_VARS['FarEndPrev3'][:91:]) )    
&nbsp;&nbsp;  elif(int(values['order']) == 80):   
&nbsp;&nbsp;&nbsp;&nbsp;  farend = np.concatenate((_VARS['FarEndPrev4'][ 12 : : ], _VARS['FarEndPrev3'][:91:] ))    

NOTE3: Pyaudio stream setting  ( https://people.csail.mit.edu/hubert/pyaudio/docs/#pyaudio.Stream.__init__ )      
Parameters:	  
PA_manager – A reference to the managing PyAudio instance   
rate – Sampling rate  
channels – Number of channels   
format – Sampling size and format. See PortAudio Sample Format.   
input – Specifies whether this is an input stream. Defaults to False.  
output – Specifies whether this is an output stream. Defaults to False.   
input_device_index – Index of Input Device to use. Unspecified (or None) uses default device. Ignored if input is False.  
output_device_index – Index of Output Device to use. Unspecified (or None) uses the default device. Ignored if output is False.    
frames_per_buffer – Specifies the number of frames per buffer.   
eg.   
_VARS['recordStream'] = pAud.open(    
                format=pyaudio.paInt16,  # prepare for record near end in real time    
                channels=1,   rate=fs,   input=True,     
                frames_per_buffer=CHUNK, stream_callback=recordCallback)    
    
_VARS['playStream'] = farpAud.open(
                format=farpAud.get_format_from_width(_VARS['wf_far'].getsampwidth()),# prepare for far end playing    
                channels=2,#_VARS['wf_far'].getnchannels(),    
                # because I want to write AEC err output on CH2    
                rate=fs,  #_VARS['wf_far'].getframerate(),   
                output=True,   stream_callback=playFarend_Callback)    


# Offline DEMO: 
use MultiThread_manual_offset.py (AEC offline DEMO controlled by GUI with manual offset)     2021 / Sep / 03     

LMS filter ref:   
https://github.com/ewan-xu/pyaec/blob/main/adaptive_filter/lms.py     

Other adaptive filter:    
https://github.com/ewan-xu/pyaec    
https://blog.csdn.net/myangel13141/article/details/108203186     

voice recorder ref:       
https://www.geeksforgeeks.org/create-a-voice-recorder-using-python/   

# Device setting in pyAudio  
pAud = pyaudio.PyAudio()  #for near end playing     
pAud.get_default_output_device_info()    
info = pAud.get_host_api_info_by_index(0)    
numdevices = info.get('deviceCount')    
for i in range (0,numdevices):    
&nbsp;&nbsp;  if pAud.get_device_info_by_host_api_device_index(0,i).get('maxInputChannels')>0:    
&nbsp;&nbsp;&nbsp;&nbsp;  print("Input Device id ", i, " - ", pAud.get_device_info_by_host_api_device_index(0,i).get('name'))   
&nbsp;&nbsp;  if pAud.get_device_info_by_host_api_device_index(0,i).get('maxOutputChannels')>0:    
&nbsp;&nbsp;&nbsp;&nbsp;  print("Output Device id ", i, " - ", pAud.get_device_info_by_host_api_device_index(0,i).get('name'))    

output:   
Input Device id  0  -  Microsoft Sound Mapper - Input    
Input Device id  1  -  麥克風 (2- Fantech Leviosa)    
Input Device id  2  -  Microphone Array (Intel® 智慧型音效技    
Output Device id  3  -  Microsoft Sound Mapper - Output   
Output Device id  4  -  喇叭 (EDIFIER R19U)    
Output Device id  5  -  Realtek HD Audio 2nd output (Re    
Output Device id  6  -  喇叭 (Realtek(R) Audio)   
Output Device id  7  -  喇叭 (2- Fantech Leviosa)   

# User should install these three packages in terminal before start
pip3 install sounddevice
pip3 install wavio
pip3 install scipy
pip install matplotlib

if you want to install package offline
download package from these two websites: 
https://www.lfd.uci.edu/~gohlke/pythonlibs/#simpleaudio    
https://pypi.org/project/simpleaudio/#files     
Then install packages at your target PC with following instructions


# Install package for pyCharm (offline)
open CMD     
cd USER\PycharmProjects\XXXXXproject\venv\Scripts      
activate   ## type activate at CMD     
Then you can pip install XXXXX.whl as following

# If you use built-in IDLE
Then just open CMD and pip install XXXXX.whl as following

basic lib      
pip install whl.setup-0.2-py2.py3-none-any.whl      
pip install numpy-1.21.2-cp39-cp39-win_amd64.whl     
pip3 install pyparsing-2.4.7-py2.py3-none-any.whl      
pip3 install pytz-2021.1-py2.py3-none-any.whl    
pip3 install setuptools-57.4.0-py3-none-any.whl   
pip3 install six-1.16.0-py2.py3-none-any.whl    
pip3 install python_dateutil-2.8.2-py2.py3-none-any.whl   
pip3 install cycler-0.10.0-py2.py3-none-any.whl   
pip3 install scipy-1.7.1-cp39-cp39-win_amd64.whl    
pip3 install kiwisolver-1.3.1-cp39-cp39-win_amd64.whl    
pip3 install Pillow-8.3.1-cp39-cp39-win_amd64.whl    
pip3 install matplotlib-3.4.3-cp39-cp39-win_amd64.whl     

for audio play/record   package: sounddevice    
pip3 install pycparser-2.20-py2.py3-none-any.whl    
pip3 install cffi-1.14.6-cp39-cp39-win_amd64.whl   
pip3 install sounddevice-0.4.2-py3-none-win_amd64.whl    

pip3 install simpleaudio-1.0.4-cp39-cp39-win_amd64.whl    

pip3 install PySimpleGUI-4.46.0-py3-none-any.whl
