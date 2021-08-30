import numpy as np

#from tkinter import *
import tkinter as tk
import tkinter.ttk as ttk
import tkinter.font as font

import sounddevice as sd # record
import simpleaudio as sa  #play musci

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.backend_bases import key_press_handler
from matplotlib.figure import Figure


ii16 = np.iinfo(np.int16)    #32767
fs = 16000  # Sampling frequency
duration = 5  # Recording duration

#rec_outside= sd.rec(int(duration * fs), samplerate = fs, channels=1)
#sd.wait()
#print(rec_outside[20])

window = tk.Tk()
window.title("AEC DEMO")
window.geometry('800x600')
lbl = tk.Label(window, text="System Elite AEC", font=("Arial Bold", 20))
lbl.grid(column=0, row=0)

combo = ttk.Combobox(window)
combo['values']= ( "sp01_speech_16k","pno")
combo.current(0) #set the selected item
combo.grid(column=0, row=1)

def AEC_Record():
    lbl.configure(text="recording signal !!!")
    near_end = sd.rec(int(duration * fs), samplerate = fs, channels=1)
    sd.wait()
    nearend_room = near_end * ii16.max
    sigLen = len(near_end)
    t = np.zeros(sigLen)
    for i in range(0, sigLen):
        t[i] = i / fs
    plt_sig(t, nearend_room )

def AEC_Record_play():
    lbl.configure(text="play music and record for AEC !!!")
    #target = 'sp01_speech_16k'
    target = combo.get()
    far_end_file = target+'.wav'
    wave_obj = sa.WaveObject.from_wave_file( far_end_file )
    play_obj = wave_obj.play()

    near_end = sd.rec(int(duration * fs), samplerate = fs, channels=1)
    sd.wait()
    nearend_room = near_end * ii16.max
    sigLen = len(near_end)
    t = np.zeros(sigLen)
    for i in range(0, sigLen):
        t[i] = i / fs
    plt_sig(t, nearend_room )

def plt_sig(t,sig):
    fig = Figure(figsize=(5, 4), dpi=100)
    #t = np.arange(0, 3, .01)
    fig.add_subplot(211).plot(t,sig)
    canvas = FigureCanvasTkAgg(fig, master=window)  # A tk.DrawingArea.
    canvas.draw()
    #canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)  #pack method
    canvas.get_tk_widget().grid(row=6, column=0, ipadx=50, ipady=15)  #grid method

    #grid method
    toolbarFrame = tk.Frame(master=window)
    toolbarFrame.grid(column=0,row=10)
    toolbar = NavigationToolbar2Tk(canvas, toolbarFrame)
    #def on_key_press(event):
    #    print("you pressed {}".format(event.key))
    #    key_press_handler(event, canvas, toolbar)

    #canvas.mpl_connect("key_press_event", on_key_press)

myFont = font.Font(size=20)


btn_record = tk.Button(window, text="Record for AEC", bg="black", fg="white", command=AEC_Record)
btn_record.grid(column=0, row=3)
btn_record['font'] = myFont


btn_r_p = tk.Button(window, text="Record and play music for AEC", bg="black", fg="white", command=AEC_Record_play)
btn_r_p.grid(column=0, row=4)
btn_r_p['font'] = myFont



def _quit():
    window.quit()     # stops mainloop
    window.destroy()  # this is necessary on Windows to prevent
                    # Fatal Python Error: PyEval_RestoreThread: NULL tstate


button = tk.Button(master=window, text="Quit", command=_quit)
#button.pack(side=tkinter.BOTTOM)
button.grid(column=8, row=11)

window.mainloop()
