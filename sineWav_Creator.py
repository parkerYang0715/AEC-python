# create sine wave
import numpy as np
from scipy.io.wavfile import write
import matplotlib.pyplot as plt

sr = 16000
freq_hz = 360
duration_s = 14

t_samples = np.arange(sr * duration_s)
waveform = np.sin(2 * np.pi * freq_hz * t_samples / sr)
waveform *= 0.85
waveform_ints = np.int16(waveform * 32767)

freq_hz = 540
duration_s = 12
t_samples = np.arange(sr * duration_s)
waveform = np.sin(2 * np.pi * freq_hz * t_samples / sr)
waveform = np.int16(waveform * 32767)
waveform_ints = np.concatenate((waveform_ints,waveform ))

freq_hz = 540
duration_s = 12
t_samples = np.arange(sr * duration_s)
waveform = 0.6*np.sin(2 * np.pi * freq_hz * t_samples / sr)+0.3*np.sin(2 * np.pi * 720 * t_samples / sr)+0.15*np.cos(2 * np.pi * 900 * t_samples / sr)
waveform = np.int16(waveform * 32767)
waveform_ints = np.concatenate((waveform_ints,waveform ))

sigLen=len(waveform_ints )
print(sigLen)
t_samples = np.arange(sigLen)
envelope = np.sin(2 * np.pi * 10 * t_samples / sr)
out = np.multiply(envelope,waveform_ints)
out = np.int16(out )
plt.plot(waveform_ints[sigLen-3000:sigLen],'k')
plt.plot(out[sigLen-3000:sigLen],'r--')
plt.show()
write('AECtest_sine2.wav', sr, out)
