import numpy as np

#from tkinter import *
import tkinter as tk
import tkinter.ttk as ttk
import tkinter.font as font

import sounddevice as sd # record
import simpleaudio as sa  #play music

from scipy.io import wavfile
from scipy.io.wavfile import write

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.backend_bases import key_press_handler
from matplotlib.figure import Figure


ii16 = np.iinfo(np.int16)    #32767
fs = 16000  # Sampling frequency
duration = 6  # Recording duration

window = tk.Tk()
window.title("AEC DEMO")
window.geometry('1200x800')
lbl = tk.Label(window, text="System Elite AEC", font=("Arial Bold", 20))
lbl.grid(column=0, row=0)

# AEC far end file
cbList_lbl = tk.Label(window, text="far end file", font=("Arial Bold", 14))
cbList_lbl.grid(column=0, row=1)

comboList = ttk.Combobox(window, font=("TkDefaultFont", 14) )
comboList['values']= ( "sp01_speech_16k","pno","Queen-AnotherOneBitestheDust_16k","sineWav200Hz","sineWav500Hz")
comboList['state'] = 'readonly'
comboList.current(3) #set the selected item
comboList.grid(column=0, row=2)

# AEC order
cbList_lbl_order = tk.Label(window, text="AEC order", font=("Arial Bold", 14))
cbList_lbl_order.grid(column=1, row=1)

combo_order = ttk.Combobox(window, font=("TkDefaultFont", 14), width=12  )
combo_order['values']= ( "80","100","128","160")
combo_order['state'] = 'readonly'
combo_order.current(2) #set the selected item
combo_order.grid(column=1, row=2)

# AEC loop
cbList_lbl_loop = tk.Label(window, text="AEC loop", font=("Arial Bold", 14))
cbList_lbl_loop.grid(column=2, row=1)

combo_loop = ttk.Combobox(window, font=("TkDefaultFont", 14), width=12  )
combo_loop['values']= ( "1","2","4","8")
combo_loop['state'] = 'readonly'
combo_loop.current(1) #set the selected item
combo_loop.grid(column=2, row=2)
print("default val of AEC loop")
print(int( combo_loop.get() ))
# DTD threshold
cbList_lbl_DTD_TH = tk.Label(window, text="DTD threshold", font=("Arial Bold", 14))
cbList_lbl_DTD_TH.grid(column=3, row=1)

combo_DTD_TH = ttk.Combobox(window, font=("TkDefaultFont", 14), width=12 )
combo_DTD_TH['values']= ( "0.2","0.3","0.4","0.5","0.6")
combo_DTD_TH['state'] = 'readonly'
combo_DTD_TH.current(3) #set the selected item
combo_DTD_TH.grid(column=3, row=2)

# Adaptive filter step
cbList_lbl_step = tk.Label(window, text="step size", font=("Arial Bold", 14))
cbList_lbl_step.grid(column=4, row=1)

combo_step = ttk.Combobox(window, font=("TkDefaultFont", 14), width=12 )
combo_step['values']= ( "0.002","0.003","0.004","0.005","0.006")
combo_step.current(2) #set the selected item
combo_step.grid(column=4, row=2)

def AEC_loop(far_end,near_end,tap,mu,thresh,Loop):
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

#def AEC_Record():
#    lbl.configure(text="recording signal !!!")
#    near_end = sd.rec(int(duration * fs), samplerate = fs, channels=1)
#    sd.wait()
#    nearend_room = near_end * ii16.max
#    sigLen = len(near_end)
#    t = np.zeros(sigLen)
#    for i in range(0, sigLen):
#        t[i] = i / fs
#    plt_sig(t, nearend_room )

def AEC_Record_play():
    lbl.configure(text="play music and record for AEC !!!")
    target = comboList.get()
    far_end_file = target+'.wav'
    wave_obj = sa.WaveObject.from_wave_file( far_end_file )

    near_end = sd.rec(int(duration * fs), samplerate = fs, channels=1)
    
    play_obj = wave_obj.play()

    sd.wait()
    sigLen = len(near_end)
    near_end =near_end[2300:sigLen] #offset
    nearend_room = near_end * ii16.max
    sigLen = len(near_end)
    t = np.zeros(sigLen)
    for i in range(0, sigLen):
        t[i] = i / fs

    SR, far = wavfile.read( far_end_file )
    far_end = far/ii16.max

    sigLen_far = len(far_end)
    t2 = np.zeros(sigLen_far )
    for i in range(0, sigLen_far ):
        t2[i] = i / fs

        
    #plt_sig(t, near_end, t2, far_end )
    order=int( combo_order.get() )  #order = 128
    step = float( combo_step.get() )#step = 0.004
    threshold=float( combo_DTD_TH.get() )#threshold = 0.5
    loop = int( combo_loop.get() )
    aec_out=AEC_loop(far_end,near_end,order,step,threshold,1)
    plt_sig(t, near_end, aec_out, t2, far_end )

    AEC_out=aec_out*ii16.max
    outputfile=target+'_AEC_err_out.wav'
    write(outputfile,fs, AEC_out.astype(np.int16))

def plt_sig(t,near,err,t2,far):
    fig = Figure(figsize=(5, 4), dpi=100)
    #figure1 = Figure(figsize=(4,3), dpi=100)
    subP1 = fig.add_subplot(211)
    subP1.plot(t[0:8000],near[0:8000], color='red',  linewidth = 0.8,label = "near_end")
    subP1.plot(t[0:8000],err[0:8000], color='blue', linestyle='dashed', linewidth = 0.8,label = "err out")

    subP2 = fig.add_subplot(212)
    subP2.plot(t2[0:8000],far[0:8000], color='black',  linewidth = 0.8,label = "far_end")
    subP2.plot(t[0:8000],3*near[0:8000], color='red', linestyle='dashed', linewidth = 0.8,label = "3*near_end")
    #fig.add_subplot(211).plot(t[0:3000],near[0:3000], color='red',  linewidth = 0.8,label = "near_end")
    #fig.add_subplot(211).plot(t[0:3000],err[0:3000], color='blue', linestyle='dashed', linewidth = 0.8,label = "err out")
    #fig.add_subplot(212).plot(t2[0:3000],far[0:3000], color='black',  linewidth = 0.8,label = "far_end")
    #fig.add_subplot(212).plot(t[0:3000],near[0:3000], color='red', linestyle='dashed', linewidth = 0.8,label = "near_end")
    canvas = FigureCanvasTkAgg(fig, master=window)  # A tk.DrawingArea.
    canvas.draw()
    #canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)  #pack method
    canvas.get_tk_widget().grid(column=0, row=7, ipadx=50, ipady=15)  #grid method

    #grid method
    toolbarFrame = tk.Frame(master=window)
    toolbarFrame.grid(column=0,row=10)
    toolbar = NavigationToolbar2Tk(canvas, toolbarFrame)
    #def on_key_press(event):
    #    print("you pressed {}".format(event.key))
    #    key_press_handler(event, canvas, toolbar)

    #canvas.mpl_connect("key_press_event", on_key_press)

myFont = font.Font(size=18)

#btn_record = tk.Button(window, text="Record for AEC", bg="black", fg="white", command=AEC_Record)
#btn_record.grid(column=0, row=4)
#btn_record['font'] = myFont

btn_r_p = tk.Button(window, text="Record and play music for AEC", bg="black", fg="white", command=AEC_Record_play)
btn_r_p.grid(column=0, row=5)
btn_r_p['font'] = myFont



def _quit():
    window.quit()     # stops mainloop
    window.destroy()  # this is necessary on Windows to prevent
                    # Fatal Python Error: PyEval_RestoreThread: NULL tstate


button = tk.Button(master=window, text="Quit", command=_quit)
#button.pack(side=tkinter.BOTTOM)
button.grid(column=8, row=11)

window.mainloop()
