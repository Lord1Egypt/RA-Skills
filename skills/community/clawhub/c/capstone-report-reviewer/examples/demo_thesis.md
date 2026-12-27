> Synthetic demo report excerpt (not real project data; shows the input format for the checker)

# Abstract

This project implements an STM32-based room environment monitor. Measured temperature range 0–80℃, temperature accuracy ±0.5℃, wireless communication range 30m, and alarm response time 2.1s. Local OLED display and serial logging are supported [1][2][3].

# Chapter 2 System Design and Specifications

## 2.1 Requirements and Specifications

| Item | Target specification | Verification method |
|------|----------------------|---------------------|
| Temperature range | 0–80℃ | Climatic chamber comparison |
| Temperature accuracy | ±0.5℃ | Reference thermometer comparison |
| Communication range | 30m | Open-corridor field test |
| Response time | 3s | Overheat trigger timing |

The overall system block diagram is shown in Figure 2-1. The sensing layer acquires temperature and humidity, and the MCU triggers the buzzer when limits are exceeded.

Figure 2-1 Overall system block diagram

# Chapter 5 Testing and Analysis

## 5.1 Functional Test Cases

Test conditions and results are listed in Table 5-1.

Table 5-1 Functional test case table

| Case | Input condition | Expected | Measured | Result |
|------|-----------------|----------|----------|--------|
| High-temp alarm | Threshold 25℃, heated to 26℃ | Buzzer within 3s | Triggered at 2.1s (response time 2.1s) | PASS |

After multi-point calibration, temperature accuracy is ±0.5℃ across temperature range 0~80℃, and open-field communication range is 30m. The test setup is shown in Figure 5-1.

Figure 5-1 Test bench photograph

# References

[1] Smith A, Lee B. "Wireless environmental monitoring with STM32," IEEE Sensors Journal, 2023, 23(5): 112-116.
[2] Brown C. "Low-power embedded sensing nodes," M.S. thesis, Univ. of Toronto, 2022.
[3] IEEE Standard for Environmental Sensor Networks, IEEE Std 2700, 2021.
