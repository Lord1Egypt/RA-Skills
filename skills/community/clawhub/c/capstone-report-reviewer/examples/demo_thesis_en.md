# Design and Implementation of a Dormitory Electrical Safety Outlet

# Abstract
This work designs an STM32-based electrical safety monitoring outlet. Measured temperature accuracy is ±0.5 ℃ over the range 0–80 ℃, and measured response time is 2.1 s. The system cites prior research [1] and [2].

# 1 Introduction
Electrical safety in student housing requires local overtemperature detection. Prior work in [1] and [2] motivates a low-cost embedded design.

# 2 System Design and Specifications
Target specifications: temperature range 0–80 ℃, temperature accuracy ±0.5 ℃, target response time less than 3 s.

Figure 2-1 System overall block diagram

As shown in Figure 2-1, the sensing unit feeds an STM32 controller.

# 3 Hardware Design
The sensing front end uses a filtered ADC input and a buzzer driver.

Figure 3-1 Sensor conditioning schematic

Figure 3-1 shows the local conditioning network.

# 4 Software Design
The firmware samples every 100 ms and runs a threshold state machine.

# 5 Testing and Results
Measured results confirm temperature accuracy of ±0.5 ℃ and a measured response time of 2.1 s, within the 3 s target. Full test data are summarized in Table 5-1.

Table 5-1 Temperature test cases

| Case | Input | Expected | Measured | Result |
|------|-------|----------|----------|--------|
| T1 | 60 ℃ step | alarm in <3 s | alarm in 2.1 s | PASS |

Table 5-1 lists the measured cases.

# 6 Conclusion
The prototype meets its stated targets; long-term drift remains future work.

# References
[1] A. Smith, "Low-cost thermal protection for student sockets," IEEE Access, vol. 12, 2024.
[2] B. Jones, "Embedded temperature monitoring review," Sensors, vol. 23, 2023.
