import numpy as np
import matplotlib.pyplot as plt 

def calculate_handovers(path):
    trace = np.loadtxt(path, delimiter=",", usecols=[0,2], dtype=int)
    time = np.cumsum(trace[2000:,0])/1000 #Currently in ms from us 
    bps = trace[2000:,1] #Throughput 

    max_time = time[-1] #Last time = max time 
    handovers = time[bps == 0] #Assumes that when bitrate is 0, there is a handover

    intervals = int((max_time))//15000 #Estimates number of handovers 

    handover_arr = np.zeros((2, intervals)) #2dim arr with real and estimated handovers 
    handover_arr[1] = (np.arange(intervals)*15000)+handovers[0] #Estimated handover, based on first handover and 15 seconds interval

    handover_arr[0,0] = handovers[0] #Sets 
    interval_index = 0
    for i in range(len(handovers)):

        if handover_arr[0,interval_index]+1 <= handovers[i] and (handovers[i] > 14500 + handovers[i-1]): #add one second 
            handover_arr[0, int(handovers[i]//15000)]=handovers[i]

    #Places with 0 values will be filled with estimates 
    handover_arr[0, handover_arr[0] == 0] = handover_arr[1, handover_arr[0] == 0]


    np.save("Handover_times.npy", handover_arr[0])
    #plt.plot(time[:320*100], bps[:320*100])
    #plt.show()


path_to_trace = "Project/TheaterQ_Traces/20260319_mixed_losssampling_eval_dl50.trace"
calculate_handovers(path_to_trace)