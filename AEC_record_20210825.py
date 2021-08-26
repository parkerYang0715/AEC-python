### ref: https://www.geeksforgeeks.org/create-a-voice-recorder-using-python/
### user should install these three packages in terminal before start
### pip3 install sounddevice  ## pip3 install wavio  ## pip3 install scipy
import numpy as np
import sounddevice as sd
from scipy.io import wavfile
from scipy.io.wavfile import write
ii16 = np.iinfo(np.int16)    #32767
fs = 16000  # Sampling frequency
duration = 10  # Recording duration

##---------play audio way 1--------
### ref: https://realpython.com/playing-and-recording-sound-python/ 
import simpleaudio as sa
filename = 'far_end.wav'
#filename = 'sp01_speech_16k.wav'
wave_obj = sa.WaveObject.from_wave_file(filename)
play_obj = wave_obj.play()

##---------play audio way 2--------
#import soundfile as sf
#filename_far = 'far_end.wav'
# Extract data and sampling rate from file
#data, fs = sf.read(filename_far , dtype='float32')  
#sd.play(data, fs)
##status = sd.wait()  # Wait until file is done playing

##---------play audio way 3--------
#from pydub import AudioSegment
#from pydub.playback import play
#sound = AudioSegment.from_wav('far_end.wav')
#play(sound)


## -------record voice----------
##Start recorder with the given values of duration and sample frequency
near_end = sd.rec(int(duration * fs), samplerate=fs, channels=1)

## Record audio for the given number of seconds
sd.wait()
nearend_room=near_end*ii16.max

## ----- convert the NumPy array to an audio (Scipy)-------------
## file with the given sampling frequency
nearEndfile="nearend_record_room_PIANO145.wav"
write(nearEndfile, fs, nearend_room.astype(np.int16))
#write("nearend_record_room_sp01_16k.wav", fs, nearend_room.astype(np.int16))
print("---output nearend_record---")
## -------------- end output of near_end -------------------

#filename2= 'nearend_record_room.wav'
#wave_obj = sa.WaveObject.from_wave_file(filename2)
#play_obj = wave_obj.play()
### Convert the NumPy array to audio file (wavio)
## wv.write("recording1.wav", recording, fs, sampwidth=1)


def AEC_loop(far_end,near_end,tap,mu,thresh,Loop):
    #Loop = int(Loop)
    h=np.zeros( tap )
    sig_len = len(near_end)
    for k in range(0,Loop):
        AEC_out = np.zeros(len(near_end))
        for i in range(tap-1,sig_len):
            y=0
            err=0
            for j in range(0,tap):
                y=y+h[j]*far_end[i-j]
            err = near_end[i] - y
            far_end_abs_max = abs(far_end[i]);
            for j in range(1,32):
                if( abs(far_end[i-j]) >  far_end_abs_max):
                    far_end_abs_max = abs(far_end[i-j])
            if( far_end_abs_max > thresh*abs(near_end[i]) ):
                for j in range(0,tap):
                    product = err * far_end[i-j]
                    h[j]=h[j]+2*mu*product

            AEC_out[i]=err

    return AEC_out

SR_near, near = wavfile.read(nearEndfile)  #PIANO
#SR_near, near = wavfile.read('nearend_record_room_sp01_16k.wav')  #speech
near = near/ii16.max
sigLen_near_end=len(near)
offset=145
near_end_offset=np.zeros(sigLen_near_end+offset)
near_end_offset[offset:sigLen_near_end+offset]= near[0:sigLen_near_end]  # move before

SR, far = wavfile.read(filename)
far_end = far/ii16.max
order = 128
step = 0.004
threshold = 0.5
aec_out=AEC_loop(far_end,near_end,order,step,threshold,3)
aec_out2=AEC_loop(far_end,near_end_offset,order,step,threshold,3)
AEC_out=aec_out*ii16.max
AEC_out2=aec_out2*ii16.max
write("aec_out_desktop_PIANO_145.wav",SR, AEC_out.astype(np.int16))
write("aec_out_desktop_PIANO_offset_145.wav",SR, AEC_out2.astype(np.int16))
#write("aec_out_desktop_sp01_16k.wav",SR, AEC_out.astype(np.int16))
#write("aec_out_desktop_sp01_16k_offset.wav",SR, AEC_out2.astype(np.int16))

#---------------- plot result---------------------
sigLen=len(aec_out)
t=np.zeros( sigLen )
for i in range(0,sigLen):
    t[i]=i/SR
import matplotlib.pyplot as plt  ## for plot (should be imported after numpy)
#plot1 = plt.figure(1)
#plt.plot(x1, y1)
#plot2 = plt.figure(2)
#plt.plot(x2, y2)
#plt.show()
plot1 = plt.figure(1)
fig,axs = plt.subplots(3)
axs[0].plot(t, far_end[0:sigLen], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
axs[0].plot(t, aec_out, color='blue', linestyle='dashed', linewidth = 1,label = "err");

axs[1].plot(t, far_end[0:sigLen], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
axs[1].plot(t, near_end, color='red', linestyle='dashed', linewidth = 1,label = "near_end");

axs[2].plot(t, near_end, color='red', linestyle='dashed', linewidth = 1,label = "near_end");
axs[2].plot(t, aec_out, color='blue', linestyle='dashed', linewidth = 1,label = "err");
#plt.show();

#---------------- plot result---offset------------------
sigLen2=len(aec_out2)
t2=np.zeros( sigLen2 )
for i in range(0,sigLen2):
    t2[i]=i/SR
#plot2 = plt.figure(2)
fig2,axs2 = plt.subplots(3)
axs2[0].plot(t2, far_end[0:sigLen2], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
axs2[0].plot(t2, aec_out2, color='blue', linestyle='dashed', linewidth = 1,label = "err");

axs2[1].plot(t2, far_end[0:sigLen2], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
axs2[1].plot(t2, near_end_offset, color='red', linestyle='dashed', linewidth = 1,label = "near_end");

axs2[2].plot(t2, near_end_offset, color='red', linestyle='dashed', linewidth = 1,label = "near_end");
axs2[2].plot(t2, aec_out2, color='blue', linestyle='dashed', linewidth = 1,label = "err");
plt.show();

#plt.plot(far_end[1700:5000], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
#plt.plot(near_end[1700:5000], color='red', linestyle='dashed', linewidth = 1,label = "near_end");
#plt.show();

#plt.plot(far_end[1700:5000], color='green', linestyle='dashed', linewidth = 1,label = "far_end");
#plt.plot(near_end_offset[1700:5000], color='red', linestyle='dashed', linewidth = 1,label = "near_end");
#plt.show();
