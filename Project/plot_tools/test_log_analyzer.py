import numpy as np
from matplotlib import pyplot as plt
import matplotlib.ticker as ticker # for minor ticks
import timeit


# Written By Frederik B B Jepsen

class cca_test_analyser():
    """
    ### Analyzes the log file from our iperftest

    The log files are made by our bpftrace files.

    Args:
        :log_file: File location for the log file.
        :handover_intervals: The estimated handover intervals.

    **Log file format as of 28-11-2026**

    ("time_(ms),bytes_acked,bytes_lost,segments_acked,segment_losts,cwnd_(MSS),RTT(us)")

    """

    def __init__(self,log_file : str,name : str,handover_intervals :list = 0,sample_interval = 1):
        """
        TODO Write description.
        """
        self.SAMPLE_INTERVAL = sample_interval # s
        self.TIMESCALE = 10**3 # ms
        self.HANDOVER_INTERVAL = self.SAMPLE_INTERVAL*self.TIMESCALE # Currently measurements in log are in ms
        self.name = name

        self.raw_data = np.loadtxt(log_file,skiprows=1,dtype=int,delimiter=",")    

        # Only take the first unique timestamp and ignore the rest of the log.
        # This will make future calculations more simple.
        mask = np.unique(self.raw_data[:,0],True,axis=0)[-1]
        self.raw_data = self.raw_data[mask]

        # Set beginning time to 0.
        self.raw_data[:,0] = self.raw_data[:,0] - (self.raw_data[0,0]+20*self.TIMESCALE)

        self.raw_data = self.raw_data[self.raw_data[:,0] >=0]

        # Ignores the last second, where a new TCP-stream is made from Iperf-server to client.
        self.raw_data = self.raw_data[self.raw_data[:,0] <= self.raw_data[-1,0] -1*self.TIMESCALE]


        # Handover needs to accept an offset of a few hundres miliseconds, because the odds of having a log excactly evert 15th seconds is low.
        if type(handover_intervals) != int:
            #self.handover_intervals = handover_intervals

            # Only save important things (Ignore, as code can not handle this)
            #handover_intervals = handover_intervals[handover_intervals < self.raw_data[:,0].max()]

            # start at the first 
            handover_intervals = np.array([i for i in range(int(handover_intervals[0]),np.max(self.raw_data[:,0]),self.HANDOVER_INTERVAL)])


        else: # default, assume dataset stats in a handover.
            handover_intervals = np.array([i for i in range(0,np.max(self.raw_data[:,0]),self.HANDOVER_INTERVAL)])
        # Set handoverintervals to be index for the time in raw_data matrix.
        self.handover_index = np.zeros(len(handover_intervals),dtype=np.int32)

        for i in range(0,len(self.handover_index)):

            self.handover_index[i] = np.where(self.raw_data[:,0] >= handover_intervals[i])[0][0]

        self.time_stamps = self._calc_timestamps()
        self.Mbit_rates = self.calc_goodput()
        self.packet_loss = self.calc_packet_loss()
        self.cwnd_means = self.calc_mean_cwnd()


    def _calc_timestamps(self):
        """
        To calculate the timestamps of every interval we take the average of
        """

        """
        t1 = timeit.default_timer()
        time_stamps = np.zeros(len(self.handover_index)-1)
        for i in range(0,len(self.handover_index)-1):
            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]

            #res = np.median(self.raw_data[interval_start:interval_stop+1,0])

            res = (self.raw_data[interval_start,0]+self.raw_data[interval_stop,0])/2

            time_stamps[i] = res
        t2 = timeit.default_timer() 
        total_time_loop = t2-t1 # 0.03671926600009101
        """

        # This does the same as the  loop, just around 63 times faster.
        #t1 = timeit.default_timer() 

        time_stamps = np.zeros(len(self.handover_index)-1)


        time_stamps = (self.raw_data[[self.handover_index[1:]],0]+self.raw_data[[self.handover_index[0:-1]],0])/2

        #t2 = timeit.default_timer()
        #total_time_np = t2-t1 # 0.0005775810000159254

        pass


        return time_stamps


    def calc_goodput(self,bitrate_scale = 10**6):
        """

        Calculates the goodput in b/s
        The total average gives a result similar to Iperf3's Bitrate at the end of its test.

        Args:
            over_inter: "TODO implement" The size of the interval to get average goodput in b/s, if zero it will use the handover interval.
            NOTE too small interval will give misleading results. 
            bitrate = The timescale of the time default 10**6 (Mb/s)
        
        """
        TIMESTAMP = 0
        BYTES_ACKED = 1

        byte_rates = np.zeros(len(self.handover_index)-1)

        for i in range(0,len(self.handover_index)-1):

            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]

            # Calculation time (Bytes/s)
            res = (self.raw_data[interval_stop,BYTES_ACKED]-self.raw_data[interval_start,BYTES_ACKED])/((self.raw_data[interval_stop,TIMESTAMP]-self.raw_data[interval_start,TIMESTAMP])*(1/self.TIMESCALE)) # B/s

            byte_rates[i] = res

        # Mb/s)
        Mbit_rates = (byte_rates*8)/bitrate_scale

        return Mbit_rates


    def calc_packet_loss(self):
        """
        Calculates the Packet loss over the "handover intervals".
        
        """
        TIMESTAMP = 0
        SEGMENTS_ACKED = 3
        SEGMENTS_LOST = 4

        packet_loss = np.zeros(len(self.handover_index)-1)

        for i in range(0,len(self.handover_index)-1):

            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]

            segments_lost = (self.raw_data[interval_stop,SEGMENTS_LOST]-self.raw_data[interval_start,SEGMENTS_LOST])
            segments_acked = (self.raw_data[interval_stop,SEGMENTS_ACKED]+self.raw_data[interval_start,SEGMENTS_ACKED])
            # Calculation time
            res = segments_lost/(segments_lost+segments_acked)

            packet_loss[i] = res
        return packet_loss


    def calc_mean_cwnd(self):
        CWND = 5
        
        cwnd_means = np.zeros(len(self.handover_index)-1)
        for i in range(0,len(self.handover_index)-1):
    
            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]

            cwnd_mean = np.mean(self.raw_data[interval_start:interval_stop+1,CWND])
            res = cwnd_mean
            cwnd_means[i] = res
        return cwnd_means


def plot_ecdf_Goodput(data : list):
    """
    Make A boxplot with custom percentiles, ()
    """
    fig, ax = plt.subplots(2)

    for x in data:
        ax[0].ecdf(x.Mbit_rates,label= x.name+f" ({x.SAMPLE_INTERVAL}s samples)",orientation="horizontal")
        ax[1].ecdf(x.Mbit_rates,orientation="horizontal")

    ax[0].set_title("CDF of bitrates over test.")
    #ax[0].set_xlabel("Cummulative amount (%)")
    ax[0].set_ylabel("Bytes Acked over time (Mbit/s)")

    ax[1].set_xlabel("Cummulative amount (%)")
    #ax[1].set_ylabel("Bytes Acked over time (Mbit/s)")

    ax[0].xaxis.set_major_formatter(ticker.PercentFormatter(1.0,0))
    ax[1].xaxis.set_major_formatter(ticker.PercentFormatter(1.0,1))

    # Find a good ylim for the zoomed in graph
    y_max = 0
    for line in ax[1].lines:
        # line 1 = y_data
        x,y = line.get_data()[0],line.get_data()[1]
        tmp = np.max(y[x <= 0.06])
        if tmp > y_max:
            y_max = tmp


    ax[1].set_xlim(0,0.05)
    ax[1].set_ylim(0,y_max)

    ax[0].grid(which="both")
    ax[1].grid(which="both")
    fig.legend()


    plt.savefig(f"cdf-{data[0].name}-{data[1].name}.pdf")
    plt.show()

    pass

def plot_min_goodput_interval(data,samples = 15):
    pass

    fig,ax = plt.subplots(2)

    for x in data:
        min_goodput = np.zeros(len(x.Mbit_rates)//samples)
        mean_goodput = np.zeros(len(x.Mbit_rates)//samples)
        min_goodput_timestamp = np.zeros(len(x.Mbit_rates)//samples)

        for i in range(0,x.Mbit_rates.shape[0]//samples):

            t = np.where(np.min(x.Mbit_rates[i*samples:(i+1)*samples]) == x.Mbit_rates[i*samples:(i+1)*samples])[0]
            min_goodput[i] = x.Mbit_rates[i*samples+t]
            min_goodput_timestamp[i] = x.time_stamps[i*samples+t]

            mean_goodput[i] = np.mean(x.Mbit_rates[i*samples:(i+1)*samples])


        pass

        ax[0].plot(min_goodput_timestamp/1000,min_goodput,label=x.name)

        # For the whole array
        ax[1].plot(min_goodput_timestamp/1000,mean_goodput,label=x.name)
    ax[0].grid()
    ax[1].grid()

    ax[0].set_title(f"Minimum bandwith in {samples}s intervals")
    ax[1].set_title(f"Bandwith over time.")


    #ax[0].set_xlabel("Time (seconds)")
    ax[1].set_xlabel("Time (seconds)")

    ax[0].set_ylabel("Bandwitdh (Mb/s)")
    #ax[1].set_ylabel("Bandwitdh (Mb/s)")

    fig.legend()


    plt.show()



def plot_retrainsmissions(data):
    pass

    fig,ax = plt.subplots()

    for x in data:
        pass
        ax.plot(x.time_stamps/1000,x.packet_loss,label=x.name)

    plt.show()



class oracle_trace:


    def __init__(self,filename,name ="Oracle",handover_intervals=0,sample_interval = 1):
        self.SAMPLE_INTERVAL = sample_interval # s
        self.TIMESCALE = 10**3 # ms
        self.HANDOVER_INTERVAL = self.SAMPLE_INTERVAL*self.TIMESCALE # Currently measurements in log are in ms
        self.name = name


        self.raw_data = np.loadtxt(filename,comments="#",delimiter=",",dtype=int)

        # Set time to be ms.

        # Columns: KEEP(us), LATENCY(ns), RATE(bps), LOSS, LIMIT
        self.raw_data[:,0] = self.raw_data[:,0]//10**3

        self.raw_data[:,0] = self.raw_data[:,0].cumsum()


        self.raw_data = self.raw_data[self.raw_data[:,0] <=3600*self.TIMESCALE]

        # Set beginning time to be after the first 20 seconds (preample)
        self.raw_data[:,0] = self.raw_data[:,0] - (20*self.TIMESCALE)

        self.raw_data = self.raw_data[self.raw_data[:,0] >=0]



        # Handover needs to accept an offset of a few hundres miliseconds, because the odds of having a log excactly evert 15th seconds is low.
        if type(handover_intervals) != int:
            #self.handover_intervals = handover_intervals

            # Only save important things
            #handover_intervals = handover_intervals[handover_intervals < self.raw_data[:,0].max()]

            handover_intervals = np.array([i for i in range(int(handover_intervals[0]),np.max(self.raw_data[:,0]),self.HANDOVER_INTERVAL)])

        else: # default, assume dataset stats in a handover.
            handover_intervals = np.array([i for i in range(0,np.max(self.raw_data[:,0]),self.HANDOVER_INTERVAL)])
        # Set handoverintervals to be index for the time in raw_data matrix.
        self.handover_index = np.zeros(len(handover_intervals),dtype=np.int32)

        for i in range(0,len(self.handover_index)):

            self.handover_index[i] = np.where(self.raw_data[:,0] >= handover_intervals[i])[0][0]

        self.time_stamps = self._calc_timestamps()

        self.Mbit_rates = self.calc_thoughput()

        pass

    def _calc_timestamps(self):
        """
        To calculate the timestamps of every interval we take the average of
        """

        """
        time_stamps = np.zeros(len(self.handover_index)-1)

        for i in range(0,len(self.handover_index)-1):
            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]

            #res = np.median(self.raw_data[interval_start:interval_stop+1,0])
            res = (self.raw_data[interval_start,0]+self.raw_data[interval_stop,0])/2

            time_stamps[i] = res
        """

        time_stamps = np.zeros(len(self.handover_index)-1)


        time_stamps = (self.raw_data[[self.handover_index[1:]],0]+self.raw_data[[self.handover_index[0:-1]],0])/2


        return time_stamps


    def calc_thoughput(self,over_interval: int = 0,OUTPUT_TIMESCALE = 10**6):
        """

        Calculates the thoughbut in b/s
        Based on the bitrate on the scale

        Args:
            over_inter: "TODO implement" The size of the interval to get average goodput in b/s, if zero it will use the handover interval.
            NOTE too small interval will give misleading results. 
            output_timescale = The timescale of the time default 10**6 (Mb/s)
        
        """
        TIMESTAMP = 0
        RATE = 2

        byte_rates = np.zeros(len(self.handover_index)-1)

        for i in range(0,len(self.handover_index)-1):

            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]

            # Calculation time
            bits_p_sec = np.mean(self.raw_data[interval_start:interval_stop+1,RATE])/((self.raw_data[interval_stop+1,TIMESTAMP]-self.raw_data[interval_start,TIMESTAMP])/self.TIMESCALE)
            res = bits_p_sec

            byte_rates[i] = res

        Mbit_rates = (byte_rates)/OUTPUT_TIMESCALE

        return Mbit_rates

if __name__ == "__main__":

    # TODO Implements args for file location.
    np.set_printoptions(suppress=True) 
    print("HEELO")

 

    handovers = np.load("Handover_times.npy")

    #oracle = oracle_trace("/home/frederik/P7-Starlink-TCP/Project/TheaterQ_Traces/20260319_mixed_losssampling_eval.trace","Oracacle Rate",handovers)


    
    cubic_test = cca_test_analyser("test_logs/cubic.csv","Standard Cubic",handovers)


    """
    bbr_test = cca_test_analyser("test_logs/bbr.csv","Std BBRv1")
    """

    cubic_interval = cca_test_analyser("test_logs/cubic_interval.csv", "Cubic_Interval",handovers)

    plot_retrainsmissions([cubic_test,cubic_interval])

    plot_min_goodput_interval([cubic_test,cubic_interval],samples=15)    

    plot_ecdf_Goodput([cubic_test,cubic_interval])


 
