import numpy as np 
import matplotlib.pyplot as plt 

def cubic_function(x, scale, offset, slots = 1):
    return scale*((x-(slots*slot_duration))**3)+offset


slot_duration = 100
phase = np.arange(0, slot_duration)


y_offset = slot_duration**3 #Recenter to y axis to 0

handover_detection_1 = slot_duration+(slot_duration/5) 
handover_detection_2 = 2*slot_duration-(slot_duration/5)

timer_duration = (slot_duration/3)

phase_1 = cubic_function(phase, 1, y_offset)
phase_2 = cubic_function(phase, 0.3, phase_1[-1])

react_phase_dur = np.arange(slot_duration, handover_detection_1+1)
react_phase = cubic_function(react_phase_dur, 0.3, phase_1[-1], slots=2)

phase_3_dur = np.arange(2*slot_duration, (2*slot_duration)+(slot_duration//4))
phase_3 = cubic_function(phase_3_dur, 0.3, phase_1[-1], slots=3)
plt.figure(figsize=(6,3))
#plt.plot(phase_1_durr+100, test**3)
plt.plot(phase, phase_1, label="Normal cubic", color="tab:blue")
plt.plot(phase+slot_duration, phase_2, color="tab:blue") #Phase + slot_duration works similar to phase from 100:200


plt.hlines(phase_1[-1], handover_detection_1, 2*slot_duration, linestyles="dashed", colors="tab:orange") #Handover detected point 
plt.scatter((slot_duration, 2*slot_duration), (phase_1[-1], phase_1[-1]), c="tab:red", label="Loss Event")


plt.vlines((slot_duration, slot_duration+timer_duration), 0, phase_1[-1], colors="tab:red", linestyles="dotted", label="Loss Timer") #Loss timer interval
plt.plot(react_phase_dur, react_phase, color="tab:orange", linestyle="dashed", label="React Cubic")
plt.scatter((handover_detection_1, handover_detection_2), (react_phase[-1], phase_1[-1]), c="tab:green", label="Handover Event") #Handover on cubic 


plt.vlines((handover_detection_2, handover_detection_2+timer_duration), 0, phase_1[-1], colors="tab:green", linestyles="dotted", label="Handover Timer")


plt.plot(phase_3_dur, phase_3, color="tab:blue")  
plt.hlines(phase_1[-1],  2*slot_duration, phase_3_dur[-1], linestyles="dashed", colors="tab:orange") #Handover detected point 

plt.legend()
plt.savefig("React_Behavior.pdf")

plt.show() 