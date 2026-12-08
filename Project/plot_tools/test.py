import numpy as np
from numba import njit

#@njit()
def test():
    loss_events = np.array([3, 13, 15, 20])
    handovers = np.array([14.5, 59])
    offset = 1

    handover_indices = np.searchsorted(handovers+offset, loss_events)
    time_diff = np.zeros(len(loss_events)) # Change the name later 

    time_diff_idx = 0
    for i in range(len(loss_events)):
        current_loss_event = loss_events[i]
        current_handover = handovers[handover_indices[i]]

        if ((current_handover-offset) < current_loss_event) and (current_loss_event < (current_handover+offset)):
            time_diff[time_diff_idx] = current_loss_event-current_handover
            time_diff_idx +=1

    print(time_diff[:time_diff_idx])


test()