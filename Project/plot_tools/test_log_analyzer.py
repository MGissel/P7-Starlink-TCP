import numpy as np
from matplotlib import pyplot as plt

# Written By Frederik B B Jepsen

class cca_test_analyser():
    """
    ### Analyses the log file from our iperftest

    The log files are made by our bpftrace files.

    Args:
        :log_file: File location for the log file.
        :handover_intervals: The estimated handover intervals.

    **Log file format as of 28-11-2026**

    ("time_(ms),bytes_acked,bytes_lost,segments_acked,segment_losts,cwnd_(MSS),RTT(us)")

    """

    def __init__(self,log_file : str,handover_intervals :list = 0):

        self.TIMESCALE = 10**3 # ms

        self.HANDOVER_INTERVAL = 1*self.TIMESCALE # Currently measurements in log are in us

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


    def calc_goodput(self,over_interval: int = 0,OUTPUT_TIMESCALE = 10**6):
        """

        Calculates the goodput in b/s
        The total average gives a result similar to Iperf3's Bitrate at the end of its test.

        Args:
            over_inter: "TODO implement" The size of the interval to get average goodput in b/s, if zero it will use the handover interval.
            NOTE too small interval will give misleading results. 
            output_timescale = The timescale of the time default 10**6 (Mb/s)
        
        """

        # 0 = Timestamp
        # 1 = bytes_acked

        TIMESTAMP = 0
        BYTES_ACKED = 1

        #TODO remember to converts from BYTES to bits.

        pass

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
        
        last_timestamp = np.where(self.raw_data[:,TIMESTAMP] >= self.handover_index[0])[0][0]
    
        for i in range(0,len(self.handover_index)-1):
    

            interval_start = self.handover_index[i]
            interval_stop = self.handover_index[i+1]
            
            cwnd_mean = np.mean(self.raw_data[interval_start:interval_stop+1,CWND])

            # Calculation time
            res = cwnd_mean

            cwnd_means[i] = res

        self.cwnd_means = cwnd_means

        return cwnd_means


if __name__ == "__main__":

    # TODO Implements args for file location.
    np.set_printoptions(suppress=True) 
    print("HEELO")

    handovers = np.load("Handover_times.npy")

    cubic_test = cca_test_analyser("test_logs/cubic.log")

    cubic_test.calc_goodput(0)
    cubic_test.calc_packet_loss()
    cubic_test.calc_mean_cwnd()
