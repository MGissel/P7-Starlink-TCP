import numpy as np
import matplotlib.pyplot as plt 

def calculate_handovers(path):
    trace = np.loadtxt(path, delimiter=",", usecols=[0,2], dtype=int)
    time = np.cumsum(trace[2000:,0])/1000 #Currently in ms from us 
    bps = trace[2000:,1] #Throughput 

    max_time = time[-1] #Last time = max time 
    handovers = time[bps == 0] #Assumes that when bitrate is 0, there is a handover or congestion

    intervals = int((max_time))//15000 #Estimates number of handovers 

    handover_arr = np.zeros((2, intervals)) #2dim arr with real and estimated handovers 
    handover_arr[1] = (np.arange(intervals)*15000)+handovers[0] #Estimated handover, based on first handover and 15 seconds interval

    handover_arr[0,0] = handovers[0] #Sets 
    interval_index = 0
    for i in range(len(handovers)):

        if (handovers[i] > 14500 + handovers[i-1]): #add one second 
            handover_arr[0, int(handovers[i]//15000)]=handovers[i]

    #Places with 0 values will be filled with estimates 
    handover_arr[0, handover_arr[0] == 0] = handover_arr[1, handover_arr[0] == 0]

    #print(handover_arr[0][:100])
    #np.save("Project/plot_tools/Handover_times.npy", handover_arr[0])
    #plt.plot(time[:200*100], bps[:200*100])
    #plt.show()
    return handover_arr[0]


def handover_length(path, plot=False):
    trace = np.loadtxt(path, delimiter=",", usecols=[0,2], dtype=int)
    time = np.cumsum(trace[2000:,0])/1000 #Currently in ms from us 
    bps = trace[2000:,1] #Throughput 
    max_time = time[-1] #Last time = max time 
    handovers = time[bps == 0]
    
    intervals = int((max_time))//15000
    handover_arr = np.zeros((2, intervals), dtype=int) 
    
    handover_arr[0,0] = handovers[0]
    start_time = handovers[0]
    index = 0

    for i in range(len(handovers)):

        #Ensure it is an actual handover and not congestion 
        if (handovers[i] > 14500 + handovers[i-1]):
            index = int(handovers[i]//15000)
            handover_arr[0,index] = handovers[i]
            start_time = handovers[i]
        
        elif start_time+15000 > handovers[i]:
            handover_arr[1, index] =  (handovers[i]-start_time) + 10 #10 for Adding intial duration


    #Remove congestion
    mask = (handover_arr[1,:] < 1000) & (handover_arr[1,:] != 0)
    handover_arr = handover_arr[:,mask] 

    time_diff = np.diff(handover_arr[0])
    time_mask = time_diff < 16000
    time_diff = time_diff[time_mask]
    align = handover_arr[:,:-1][:,time_mask]

    
    test = plt.ecdf(align[1])
    values = test.get_xydata()
    graph_index = np.searchsorted(values[:,0], 50)
    print(values[graph_index,:])
    

    mean_handover = np.mean(align[1])
    mean_interval = np.mean(time_diff)
    mean_handover_percentage = np.mean((align[1]/time_diff)*100)
    print(f"mean handover duration {mean_handover}")
    print(f"mean interval duration {mean_interval}")
    print(f"mean percentage of handover time in interval {mean_handover_percentage}")
    print(np.unique(time_diff))


    if plot:
        plot_information(time, bps, mean_handover, mean_interval)

        

    #Remember that they are offset so 0s == 20s, to avoid synth 
    return align[0]
    #for i in range(len(handovers)):
       
    
def resave(path):
    trace = np.loadtxt(path, delimiter=",", dtype=int)
    shape = np.shape(trace)
    
    new_trace = np.zeros((shape[0], shape[1]+1), dtype=int)
    new_trace[:,:-1] = np.loadtxt(path, delimiter=",", dtype=int)
    
    new_trace[2000:, -1] = np.cumsum(trace[2000:,0])/1000

    np.savetxt(f"{path[:-6]}_debug.trace", new_trace, fmt="%s")

def plot_information(time, bps, mean_handover, mean_interval, slice_arr = (525*100, 571*100)):
        
    first_handover_plot = time[slice_arr[0] : slice_arr[1]][bps[slice_arr[0] : slice_arr[1]] == 0][0]
    plt.rcParams["font.family"] = "cmr10"
    plt.rcParams["axes.formatter.use_mathtext"] = True
    
    plt.figure(figsize=(6, 3))
    plt.plot(time[slice_arr[0]: slice_arr[1]]/1000, bps[slice_arr[0]: slice_arr[1]]/1000000)#, marker=".", s=10)
    xticks = ((np.arange(int(first_handover_plot), time[slice_arr[1]], 15000)//1000))
    xlabels = [f'{int(x)}s' for x in xticks]
    plt.xticks(xticks, labels=xlabels)
    #plt.xlabel('Time (s)')
    plt.ylabel('Throughput (Mbit/s)')
    plt.title(f"Handover Behavior: mean handover duration {int(mean_handover)} ms, mean interval {int(mean_interval)} ms")
    plt.tight_layout(pad=0, h_pad=0, w_pad=0)
    plt.grid()
    plt.savefig("Project/plot_tools/Handover_interval.pdf")
    plt.show()

def save_handovers(load_path, save_path):
    h = handover_length(load_path)
    h_all = calculate_handovers(load_path)

    np.save(f"{save_path}/handovers.npy", h_all)
    np.save(f"{save_path}/handovers_reduced.npy", h)


path_to_trace = "Project/TheaterQ_Traces/20260319_mixed_losssampling_eval.trace"
save_path = "Project/kernel_cca/kernel_logger"
save_handovers(path_to_trace, save_path)