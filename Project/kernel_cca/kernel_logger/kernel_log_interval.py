import numpy as np 
import matplotlib.pyplot as plt
from pathlib import Path
import sys 
from numba import njit

def process_data(test_name, get_data, path_extender):
    if get_data:
        path = f"{Path.home()}{path_extender}/P7-Starlink-TCP/Project/probe_logs/{test_name}_kernel.log"

    else:
        path = f"{Path.home()}{path_extender}/P7-Starlink-TCP/Project/kernel_cca/{test_name}/test.log"
    
    data = np.loadtxt(path, delimiter=",", dtype=str, usecols=(0,2,4,6,16,18)) #for multiple (0,2,4,6,18,20)


    data[:,0] = np.strings.strip(data[:,0], "[")
    data[:,0] = np.strings.strip(data[:,0], "] ")
    return data.astype(dtype=float)


def plot_data(data_matrix, threshold, start, end, compare, relative_time = False, handovers = False, path_extender = ""):
    nrows = np.shape(data_matrix)[1]-3
    

    time = data_matrix[:, 0]
    

    if relative_time:
        time -= time[0] 
        prediction_offset = 0
    else:
        prediction_offset = time[0]
        start += time[0]
        

    end = time[-1]-end


    time_mask = (start < time) & (time < end)
    time = time[time_mask]

    rtt = data_matrix[:,1][time_mask]
    cwnd = data_matrix[:,2][time_mask]
    z_score = data_matrix[:,3][time_mask]
    
    intitial_jiffey = (data_matrix[0,5] - (30*1000))
    predictions = (((np.unique(data_matrix[:,4][time_mask])[1:]-intitial_jiffey)/1000)+prediction_offset)
    predictions = predictions[predictions < end]
 

    #CWND reduction events 
    cwnd_reduction_times = time[:-1][np.diff(cwnd) < 0]
    cwnd_reduction_events = len(cwnd_reduction_times)
    cwnd_matrix = np.zeros((cwnd_reduction_events, 2))
    cwnd_matrix[:,0] =  np.where(np.diff(data_matrix[:,2]) < 0)[0][-cwnd_reduction_events:]
    cwnd_matrix[:,1] = time[:-1][np.diff(cwnd) < 0]
   
    print(cwnd_matrix) #Printing only relevant lines


    if handovers:
        t_handovers, h_count, t_handovers_r = trace_handovers(end-start, 20, path_extender)
        print(handover_loss_interval(t_handovers_r, 1, cwnd_reduction_times))
        
        #ax[0].vlines(t_handovers_r, 0, np.max(z_score), colors="green")
        if np.any(predictions):
            handover_difference = t_handovers[h_count-len(predictions):]-predictions
            print(np.mean(handover_difference))
            print(np.var(handover_difference))
    
    fig, ax = plt.subplots(nrows = nrows, ncols=1)
    ax[0].vlines(predictions, 0, np.max(z_score), colors="black") #Normally need to minus with offset 
    #ax[0].vlines(predictions+1, 0, np.max(z_score), colors="black")
    
    ax[0].hlines(y=threshold, xmin=time[0], xmax=time[-1], colors=["r"])
    ax[0].plot(time, z_score, label=f"z_scores_k")#, marker=".", s=1)
    
    if compare.any():
        ax[0].plot(time, compare[time_mask], label=f"Window based")#", marker=".", s=1, alpha=0.4)    

    
    
    ax[0].scatter(cwnd_reduction_times, threshold*np.ones(len(cwnd_reduction_times)), c="black", marker="x", s=3)
    ax[0].set_ylim(0, threshold*2)
    #ax[0].legend() 
    
    #RTT
    ax[1].scatter(time, rtt, label=f"rtt", marker=".", s=1)
    #ax[1].legend() 

    #CWND
    #ax[2].vlines(predictions-1, 0, np.max(cwnd), colors="black")
    #ax[2].vlines(predictions+1, 0, np.max(cwnd), colors="black")
    ax[2].scatter(time, cwnd, label=f"cwnd", marker=".", s=1)
    #ax[2].scatter(time[z_score >= threshold], cwnd[ z_score >= threshold], label=f"threshold", marker=".", s=5, c="r")
    #ax[2].vlines(time[:-1][np.diff(cwnd) < 0], 0, max(cwnd), colors="black")
    #ax[2].legend()  

    #plt.tight_layout()
    #plt.savefig(f"{Path.home()}/P7-Starlink-TCP/Project/kernel_cca/{test_name}/test.pdf")
    plt.show()

#@njit()
def handover_loss_interval(handovers, offset, loss_events):
    #Mask that shows if loss_events within handovers_interval 
    handovers += 0.15 #Taking prediction offset into the equation
    handover_indices = np.searchsorted(handovers+offset, loss_events)
    handover_slot_indices = np.searchsorted(handovers+7.5, loss_events)



    time_diff_local = np.zeros(len(loss_events))
    time_diff = np.zeros(len(loss_events))

    time_diff_local_idx = 0
    time_diff_idx = 0

    for i in range(len(loss_events)):
        current_loss_event = loss_events[i]

        #Ignore the last intervals 
        if handover_indices[i] < len(handovers):
            current_handover = handovers[handover_indices[i]]
            current_handover_slot = handovers[handover_slot_indices[i]]
            
            if ((current_handover-offset) < current_loss_event) and (current_loss_event < (current_handover+offset)):
                time_diff_local[time_diff_local_idx] = current_loss_event-current_handover
                time_diff_local_idx +=1

            #Check for the whole period ie = 2*7.5
            if ((current_handover_slot-7.5) < current_loss_event) and (current_loss_event < (current_handover_slot+7.5)):
                time_diff[time_diff_idx] = current_loss_event-current_handover_slot
                time_diff_idx += 1
    

    time_local = time_diff_local[:time_diff_local_idx]
    time = time_diff[:time_diff_idx]
    

    plt.hist(time, bins=1000, range=(-7.5, 7.5))
    plt.show()
    return np.mean(time_local), np.var(time_local), len(time_local)/len(time)




@njit(parallel=False)
def compare_z(rtt, window_size):
    window = np.zeros((window_size))
    rtt_length = len(rtt)
    z_score = np.zeros(rtt_length)


    for i in range(rtt_length):
        window[i % window_size] = rtt[i]
        sum = np.sum(window)

        z_score[i] = (10*window_size*rtt[i])//sum

    return z_score


def trace_handovers(duration, offset, path_extender):
    rows = int(duration //15)
    
    handovers = (np.load(f"{Path.home()}{path_extender}/P7-Starlink-TCP/Project/kernel_cca/kernel_logger/handovers.npy")[:rows+1]/1000)+offset
    handovers_reduced = (np.load(f"{Path.home()}{path_extender}/P7-Starlink-TCP/Project/kernel_cca/kernel_logger/handovers_reduced.npy")[:rows+1]/1000)+offset #Should not cause issues with rows, since it is smaller than h_all
    slice_idx = np.searchsorted(handovers_reduced, handovers[-1])
    
    
    return  handovers, rows+1, handovers_reduced[:slice_idx]

def main(test_name, get_data=False, plotting=True, threshold = 20, slice = (20, 0), compare = False, relative_time = False, handovers=False, path_extender=""):
    compare_arr = np.zeros(1)
    
    data_matrix = process_data(test_name, get_data, path_extender)
    if compare:
        compare_arr = compare_z(data_matrix[:,1], 400)

    
    if plotting:
        plot_data(data_matrix, threshold, slice[0], slice[1], compare_arr, relative_time, handovers, path_extender)


path_extender = "/Library/CloudStorage/OneDrive-AalborgUniversitet" #Keep blank for linux 
#test_name = sys.argv[1]
test_name = "cubic_log"
#test_name = "cubic_interval_kernel_ignore2"
main(test_name, get_data=False, compare=False, relative_time=True, handovers=True, path_extender=path_extender)

