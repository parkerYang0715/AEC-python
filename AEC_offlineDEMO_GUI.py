import numpy as np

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

from queue import Queue # Python 3.x   #import Queue  # Python 2.x
from threading import Thread

ii16 = np.iinfo(np.int16)    #32767
fs = 16000  # Sampling frequency
duration = 23  # Recording duration



window = tk.Tk()
window.title("System Elite AEC DEMO (offline)")
window.geometry('1200x800')

SElogo = tk.PhotoImage(file = "SE_LOGO.png")
window.iconphoto(False, SElogo)

lbl = tk.Label(window, text="System Elite AEC", font=("Arial Bold", 15))
lbl.grid(column=0, row=0)

# AEC far end file
cbList_lbl = tk.Label(window, text="far end wav file", font=("Arial Bold", 13))
cbList_lbl.grid(column=0, row=1)

comboList = ttk.Combobox(window, font=("TkDefaultFont", 13) )
comboList['values']= ( "sp01_speech_16k","pno","Queen-AnotherOneBitestheDust_16k","sineWav400Hz","sineWav450Hz",'COR_Cobh_R2_M_40_16k')
comboList['state'] = 'readonly'
comboList.current(3) #set the selected item
comboList.grid(column=0, row=2)

# adaptive filter order
cbList_lbl_order = tk.Label(window, text="adaptive filter order", font=("Arial Bold", 13))
cbList_lbl_order.grid(column=1, row=1)

combo_order = ttk.Combobox(window, font=("TkDefaultFont", 13), width=8 )
combo_order['values']= ( "80","100","128","160")
combo_order['state'] = 'readonly'
combo_order.current(2) #set the selected item
combo_order.grid(column=1, row=2)

# AEC loop
cbList_lbl_loop = tk.Label(window, text="AEC loop", font=("Arial Bold", 13))
cbList_lbl_loop.grid(column=2, row=1)

combo_loop = ttk.Combobox(window, font=("TkDefaultFont", 13), width=8  )
combo_loop['values']= ( "1","2","4","8")
combo_loop['state'] = 'readonly'
combo_loop.current(1) #set the selected item
combo_loop.grid(column=2, row=2)
print("default val of AEC loop: ")
print(int( combo_loop.get() ))
# DTD threshold
cbList_lbl_DTD_TH = tk.Label(window, text="DTD threshold", font=("Arial Bold", 13))
cbList_lbl_DTD_TH.grid(column=0, row=3)

combo_DTD_TH = ttk.Combobox(window, font=("TkDefaultFont", 13), width=10 )
combo_DTD_TH['values']= ( "0.2","0.3","0.4","0.5","0.6")
combo_DTD_TH['state'] = 'readonly'
combo_DTD_TH.current(3) #set the selected item
combo_DTD_TH.grid(column=0, row=4)
print("default val of DTD threshold: ")
print(float( combo_DTD_TH.get() ))
# Adaptive filter step
cbList_lbl_step = tk.Label(window, text="step size", font=("Arial Bold", 13))
cbList_lbl_step.grid(column=1, row=3)

combo_step = ttk.Combobox(window, font=("TkDefaultFont", 13), width=8 )
combo_step['values']= ( "0.002","0.003","0.004","0.005","0.006")
combo_step.current(2) #set the selected item
combo_step.grid(column=1, row=4)

# offset
lbl_offset = tk.Label(window, text="offset", font=("Arial Bold", 13))
lbl_offset.grid(column=2, row=3)

offset_inp = tk.Entry(window, font=("TkDefaultFont", 13),width=7)
offset_inp.insert(-1, '620')
offset_inp.grid(column=2, row=4)
near_end = [0,0]
far_end= [0,0]

#def LMS_loop(far_end,near_end,tap,mu,thresh,Loop):  #slower
#    h=np.zeros( tap )
#    sig_len = len(near_end)
#    for k in range(0,Loop):
#        err = np.zeros(len(near_end))
#        for i in range(tap-1,sig_len):
#            y=0
#            e=0
#            for j in range(0,tap):
#                y=y+h[j]*far_end[i-j]
#            e = near_end[i] - y
#            far_end_abs_max = max(map(abs, far_end[i-32:i]  ))
#            if( far_end_abs_max > thresh*abs(near_end[i]) ):
#                for j in range(0,tap):
#                    product = e * far_end[i-j]
#                    h[j]=h[j]+2*mu*product
#            err[i]=e
#    return err

def lms(x, d, tap, mu,thresh,Loop):  #faster
    L = min(len(x),len(d))
    h = np.zeros(tap)
    for k in range(0,Loop):
        err = np.zeros(L)
        for n in range(L-tap):  # n = 0 : L-tap
            x_n = x[n:n+tap][::-1] # x_n = [ x[tap+n],x[tap+n-1],x[tap+n-2],...,x[n]  ]
            d_n = d[n+tap] 
            y_n = np.dot(h, x_n.T)  #x: far_end
            e_n = d_n - y_n  #d: near_end
            far_end_abs_max = max(map(abs, x_n[0:32]  ))
            if( far_end_abs_max > thresh*abs(d[n]) ):
                h = h + 2*mu *e_n * x_n
            err[n+tap] = e_n
    return err

def record_fun(dur):
    #print("record samples = "+ str(dur) )
    #return sd.rec(int(duration * fs), samplerate = fs, channels=1) #record
    return sd.rec(int(dur), samplerate = fs, channels=1) #record
def AEC_Record_play():
    lbl.configure(text="play music and record for AEC !!!")
    targetFile = comboList.get()
    far_end_file = targetFile+'.wav'
    wave_obj = sa.WaveObject.from_wave_file( far_end_file )

    SR, far = wavfile.read( far_end_file )
    far_end_len = len(far)
    dur = min(duration*SR, far_end_len)
    
    #near_end = sd.rec(int(duration * fs), samplerate = fs, channels=1)
    que = Queue() 
    thr = Thread(target=lambda que, arg1: que.put( record_fun(dur) ), args=(que,'name!') )
    thr.start() #record
    play_obj = wave_obj.play()  #play 
    thr.join()
    sd.wait()
    near= que.get()
    
    #sigLen = len(near)
    #near_end_offset =near[600:sigLen] #offset

    global near_end
    near_end = near
    
    nearend_out = near_end * ii16.max

    near_end_file=targetFile+'_nearend.wav'
    write(near_end_file,fs, nearend_out.astype(np.int16))

    #sigLen = len(near_end_offset)
    #t = np.zeros(sigLen)
    #for i in range(0, sigLen):
    #    t[i] = i / fs

    global far_end
    far_end = far/ii16.max

    sigLen_far = len(far_end)
    t2 = np.zeros(sigLen_far )
    for i in range(0, sigLen_far ):
        t2[i] = i / fs
        
    plt_offset(t2,far_end ,near)
    
    #order=int( combo_order.get() )  #order = 128
    #step = float( combo_step.get() )#step = 0.004
    #threshold=float( combo_DTD_TH.get() )#threshold = 0.5
    #loop = int( combo_loop.get() )
    #err=LMS_loop(far_end,near_end_offset,order,step,threshold,1)
    #plt_result(t, near_end_offset, err, t2, far_end )

    #AEC_out=err*ii16.max
    #outputfile=targetFile+'_AEC_err_out.wav'
    #write(outputfile,fs, AEC_out.astype(np.int16))

def call_AEC(near_end,far_end):
    targetFile = comboList.get()
    order=int( combo_order.get() )  #order = 128
    step = float( combo_step.get() )#step = 0.004
    threshold=float( combo_DTD_TH.get() )#threshold = 0.5
    loop = int( combo_loop.get() )
    
    offset = int( offset_inp.get() )
    sigLen = len(near_end)
    near_end = near_end[offset:sigLen]
    
    sigLen = len(near_end)
    t = np.zeros(sigLen)
    for i in range(0, sigLen):
        t[i] = i / fs
    
    sigLen_far = len(far_end)
    t2 = np.zeros(sigLen_far )
    for i in range(0, sigLen_far ):
        t2[i] = i / fs
    
    aec_out=lms(far_end,near_end,order,step,threshold,1)
    plt_result(t, near_end, aec_out, t2, far_end )

    AEC_out=aec_out*ii16.max
    outputfile=targetFile+'_offset_'+str(offset)+'_AEC_out.wav'
    write(outputfile,fs, AEC_out.astype(np.int16))



def plt_offset(t,far,near):
    fig = Figure(figsize=(3, 3), dpi=100)
    subP1 = fig.add_subplot(211)
    subP1.plot(far[1100:4500], color='black', linewidth = 0.8, label = "far_end")
    subP1.plot(near[1100:4500], color='red', linestyle='dashed',  linewidth = 0.8,label = "near_end")
    subP1.legend(loc='upper left')
    offset = int( offset_inp.get() )
    subP2 = fig.add_subplot(212)
    subP2.plot(far[1100:4500], color='black', linewidth = 0.8,label = "far_end")
    subP2.plot(near[1100+offset:4500+offset], color='red', linestyle='dashed',  linewidth = 0.8,label = "near_offset")
    subP2.legend(loc='upper left')
    canvas = FigureCanvasTkAgg(fig, master=window)  
    canvas.draw()
    canvas.get_tk_widget().grid(column=0, row=7, ipadx=50, ipady=15) 

    toolbarFrame = tk.Frame(master=window)
    toolbarFrame.grid(column=0,row=8)
    toolbar = NavigationToolbar2Tk(canvas, toolbarFrame)


def plt_result(t,near,err,t2,far):
    fig = Figure(figsize=(5, 4), dpi=100)
    subP1 = fig.add_subplot(211)
    subP1.plot(t,near, color='red',  linewidth = 0.8,label = "near_end")
    subP1.plot(t,err, color='blue', linestyle='dashed', linewidth = 0.8,label = "err out")
    subP1.legend(loc='upper left')
    subP2 = fig.add_subplot(212)
    subP2.plot(t2[900:4500],far[900:4500], color='black',  linewidth = 0.8,label = "far_end")
    subP2.plot(t[900:4500],near[900:4500], color='red', linestyle='dashed', linewidth = 0.8,label = "near_end")
    subP2.legend(loc='upper left')
    canvas = FigureCanvasTkAgg(fig, master=window)  # A tk.DrawingArea.
    canvas.draw()
    #canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)  #pack method
    canvas.get_tk_widget().grid(column=1, row=7, ipadx=50, ipady=15)  #grid method

    #grid method
    toolbarFrame = tk.Frame(master=window)
    toolbarFrame.grid(column=1,row=8)
    toolbar = NavigationToolbar2Tk(canvas, toolbarFrame)

def play_recorded_nearend():
    lbl.configure(text="play recorded near end signal")
    targetFile = comboList.get()
    play_file = targetFile+'_nearend.wav'
    wave_obj = sa.WaveObject.from_wave_file( play_file )
    play_obj = wave_obj.play()  #play

def play_err():
    lbl.configure(text="play recorded near end signal")
    offset = int( offset_inp.get() )
    play_file = comboList.get()+'_offset_'+str(offset)+'_AEC_out.wav'
    wave_obj = sa.WaveObject.from_wave_file( play_file )
    play_obj = wave_obj.play()  #play

myFont = font.Font(family='Tahoma',size=15)

btn_r_p = tk.Button(window, text="Record and play music for AEC", bg="black", fg="white", command=AEC_Record_play)
btn_r_p.grid(column=0, row=5)
btn_r_p['font'] = myFont

btn_AEC = tk.Button(window, text="AEC!", bg="black", fg="white", command=lambda: call_AEC(near_end,far_end)   )
btn_AEC.grid(column=1,row=5)
btn_AEC['font'] = myFont

btn_p_near= tk.Button(window, text="play near end", bg="black", fg="white", command=play_recorded_nearend)
btn_p_near.grid(column=2, row=6)
btn_p_near['font'] = myFont

btn_p_er= tk.Button(window, text="play err out", bg="black", fg="white", command=play_err)
btn_p_er.grid(column=2, row=7)
btn_p_er['font'] = myFont


    
def _quit():
    window.quit()     # stops mainloop
    window.destroy()  # this is necessary on Windows to prevent
                    # Fatal Python Error: PyEval_RestoreThread: NULL tstate

button = tk.Button(master=window, text="Quit", command=_quit)
#button.pack(side=tkinter.BOTTOM)
button.grid(column=2, row=10)

window.mainloop()
