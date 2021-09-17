# create sine wave
import numpy as np
#from scipy.io.wavfile import write
from scipy.io import wavfile
SR, far = wavfile.read( 'sp02.wav' )
far_p = (far*1.45).astype(np.int16)

wavfile.write('sp02_p.wav', SR, far)
