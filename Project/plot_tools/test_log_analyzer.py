import numpy as np
from matplotlib import pyplot as plt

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

    def __init__(self,log_file : str,name : str,handover_intervals :list = 0):
        """
        TODO Write description.
        """

        self.SAMPLE_INTERVAL = 1 # s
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

            # Only save important things
            handover_intervals = handover_intervals[handover_intervals < self.raw_data[:,0].max()]

        else: # default, assume dataset stats in a handover.
            handover_intervals = np.array([i for i in range(0,np.max(self.raw_data[:,0]),self.HANDOVER_INTERVAL)])


        # Set handoverintervals to be index for the time in raw_data matrix.


        self.handover_index = np.zeros(len(handover_intervals),dtype=np.int32)

        for i in range(0,len(self.handover_index)):

            self.handover_index[i] = np.where(self.raw_data[:,0] >= handover_intervals[i])[0][0]

        pass
        # Set time to start at zero

        pass

        self.time_stamps = self._calc_timestamps()


    def _calc_timestamps(self):
        """
        To calculate the timestamps of every interval we take the average of
        """

        time_stamps = np.zeros(len(self.handover_index)-1)

        for i in range(0,len(self.handover_index)-1):
            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]

            res = np.median(self.raw_data[interval_start:interval_stop+1,0])

            time_stamps[i] = res

        return time_stamps


    def calc_goodput(self,over_interval: int = 0,OUTPUT_TIMESCALE = 10**6):
        """

        Calculates the goodput in b/s
        The total average gives a result similar to Iperf3's Bitrate at the end of its test.

        Args:
            over_inter: "TODO implement" The size of the interval to get average goodput in b/s, if zero it will use the handover interval.
            NOTE too small interval will give misleading results. 
            output_timescale = The timescale of the time default 10**6 (Mb/s)
        
        """

        # TODO Also add a timestamp for the effected sample (take the middle point)

        TIMESTAMP = 0
        BYTES_ACKED = 1

        byte_rates = np.zeros(len(self.handover_index)-1)

        #last_timestamp = np.where(self.raw_data[:,TIMESTAMP] >= self.handover_intervals[0])[0][0]

        for i in range(0,len(self.handover_index)-1):

            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]

            # Calculation time
            res = (self.raw_data[interval_stop,BYTES_ACKED]-self.raw_data[interval_start,BYTES_ACKED])/((self.raw_data[interval_stop,TIMESTAMP]-self.raw_data[interval_start,TIMESTAMP])*(1/self.TIMESCALE)) # B/s



            byte_rates[i] = res




        Mbit_rates = (byte_rates*8)/OUTPUT_TIMESCALE

        self.Mbit_rates = Mbit_rates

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

        self.packet_loss = packet_loss

        return packet_loss


    def calc_mean_cwnd(self):
        TIMESTAMP = 0
        CWND = 5
        
        
        cwnd_means = np.zeros(len(self.handover_index)-1)
            
        for i in range(0,len(self.handover_index)-1):
    
            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]
            
            cwnd_mean = np.mean(self.raw_data[interval_start:interval_stop+1,CWND])

            # Calculation time
            res = cwnd_mean

            cwnd_means[i] = res

        self.cwnd_means = cwnd_means

        return cwnd_means


def plot_ecdf_Goodput(data : list):
    """
    Make A boxplot with custom percentiles, ()
    """

    # TODO Make this more manual, so it is clear where we surpas 1% lowest.

    #x_ticks = [0.00,0.01,0.1,0,2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]

    fig, ax = plt.subplots()

    for x in data:
        ax.ecdf(x.Mbit_rates,label= x.name+f" ({x.SAMPLE_INTERVAL}s samples)",orientation="horizontal")
    ax.set_title("Goodput intervals")
    ax.set_xlabel("Cummulative amount (%)")
    ax.set_ylabel("Bytes Acked over time (Mbit/s)")
    ax.set_xticks(np.linspace(0,1,11),labels=np.linspace(0,100,11,dtype=int))
    ax.grid()
    fig.legend()
    
    plt.show()

    pass

def plot_min_goodput_interval(data,samples = 15):
    pass

    fig,ax = plt.subplots(2)


    for x in data:

        min_goodput = np.zeros(len(x.Mbit_rates)//samples)
        min_goodput_timestamp = np.zeros(len(x.Mbit_rates)//samples)

        for i in range(0,x.Mbit_rates.shape[0]//samples):

            t = np.where(np.min(x.Mbit_rates[i*samples:(i+1)*samples]) == x.Mbit_rates[i*samples:(i+1)*samples])[0]


            min_goodput[i] = x.Mbit_rates[i*samples+t]
            min_goodput_timestamp[i] = x.time_stamps[i*samples+t]

        pass

        ax[0].plot(min_goodput_timestamp/1000,min_goodput,label=x.name)

        # For the whole array
        ax[1].plot(x.time_stamps/1000,x.Mbit_rates,label=x.name)
    ax[0].grid()
    ax[1].grid()

    ax[0].set_title(f"Minimum bandwith in {samples}s intervals")
    ax[1].set_title(f"Bandwith over time.")


    ax[0].set_xlabel("Time (seconds)")
    ax[1].set_xlabel("Time (seconds)")

    ax[0].set_ylabel("Bandwitdh (Mb/s)")
    ax[1].set_ylabel("Bandwitdh (Mb/s)")

    fig.legend()

    plt.show()



def plot_retrainsmissions(data):
    pass

    fig,ax = plt.subplots()

    for x in data:
        pass
        ax.plot(x.time_stamps/1000,x.packet_loss,label=x.name)

    plt.show()


if __name__ == "__main__":

    # TODO Implements args for file location.
    np.set_printoptions(suppress=True) 
    print("HEELO")

    handovers = np.load("Handover_times.npy")

    cubic_test = cca_test_analyser("test_logs/cubic.csv","Standard Cubic")

    cubic_test.calc_goodput(0)
    cubic_test.calc_packet_loss()
    cubic_test.calc_mean_cwnd()

    """
    bbr_test = cca_test_analyser("test_logs/bbr.csv","Std BBRv1")
    bbr_test.calc_goodput(0)
    bbr_test.calc_packet_loss()
    bbr_test.calc_mean_cwnd()
    """

    cubic_interval = cca_test_analyser("test_logs/cubic_interval.csv", "Cubic_Interval")
    cubic_interval.calc_goodput(0)
    cubic_interval.calc_packet_loss()
    cubic_interval.calc_mean_cwnd()

    plot_retrainsmissions([cubic_test,cubic_interval])

    plot_min_goodput_interval([cubic_test,cubic_interval])    

    plot_ecdf_Goodput([cubic_test,cubic_interval])
