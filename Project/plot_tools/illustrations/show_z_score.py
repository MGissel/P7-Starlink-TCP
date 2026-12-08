import numpy as np
import matplotlib.pyplot as plt 

def process_data():
    data = np.loadtxt(f"cubic_kernel_log_kernel.log", delimiter=",", dtype=str, usecols=(0,2,6, 4)) #for multiple (0,2,4,6,18,20)

    
    data[:,0] = np.strings.strip(data[:,0], "[")
    data[:,0] = np.strings.strip(data[:,0], "] ")
    return data.astype(dtype=float)


slice_tuple = (25, 125)
data = process_data()
threshold = 17

data[:,0] -= data[0,0] 
slice_indices = np.searchsorted(data[:,0], slice_tuple)
data = data[slice_indices[0]:slice_indices[1],:]

plt.rcParams["font.family"] = "cmr10"
plt.rcParams["axes.formatter.use_mathtext"] = True 
fig, ax = plt.subplots(nrows = 3, ncols=1,  figsize=(7.5, 5), sharex=True)
max_z = np.max(data[:,2]) 
duration = len(data[:,0])
handover_times = 0

for i in range(duration):

    #Probe for intial 5 real handovers (z_scores > 25 (high threshold))
    if handover_times == 0 and data[i,2] > threshold:
        handover_times = data[i,0] 
        handover_counter = 0
        prediction = handover_counter * 15 + handover_times

    #Predictions can begin when array filled and we have exceeded our last prediction
    if handover_times != 0 and (data[i,0]) > prediction :
        handover_counter +=1
        prediction = handover_counter * 15 + handover_times

prior_handovers = (handover_times-20)//10
prior_handovers = np.arange(prior_handovers)* (-15) + handover_times

xticks = np.arange(int(prior_handovers[0]), slice_tuple[1], 15)
xlabels = [f'{int(x)}s' for x in xticks]


#Mean to Sample ratio 
ax[0].hlines(threshold, data[0,0], data[-1,0],colors = "red")#, label=f"Threshold: {threshold}")
ax[0].plot(data[:,0], data[:,2])#, label=f"Sample to Mean")
ax[0].grid()
ax[0].set_ylabel('SM Score')
ax[0].set_title(f"Sample to Mean, Threshold: {threshold}")

#RTT 
ax[1].plot(data[:,0], data[:,1]/1000)
ax[1].grid()
ax[1].set_ylabel('RTT (ms)')


#Loss events 
loss_mask = data[:-1,3] > data[1:,3]
indices = np.where(loss_mask)[0]+1
loss_events = np.zeros(len(indices)+2, dtype=int)
loss_events[1:-1] = indices
loss_events[-1] = len(data[:,3])


for i in range(len(loss_events)-1):
    ax[2].plot(data[loss_events[i]:loss_events[i+1],0], data[loss_events[i]:loss_events[i+1],3], c="tab:blue")


ax[2].grid()
ax[2].set_ylabel('CWND')
ax[2].set_xticks(xticks, labels=xlabels)

plt.tight_layout(pad=0, h_pad=0, w_pad=0)
plt.savefig("sample_to_mean.pdf")
plt.show()