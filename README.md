# Tremor filtering on a surgical-inspired robot arm (simulation)

A small software-only study: a robot arm with a two-jaw gripper, and filters that reduce hand tremor, tested on simulated signals and real essential tremor recordings.

## What is here
| File | Purpose |
|---|---|
| `surgical_arm.urdf` | ROS 2 robot description (simplified shapes, written from the SolidWorks dimensions) |
| `filter.sh` | Two arms side by side: unfiltered (red trail) and notch filtered (green trail) |
| `real_tremor.py` | Filters on real tremor recordings (download `acc_signal_database.mat` from Zenodo into the same folder) |
| `compare_adaptive.py` | Fixed notch vs frequency-tracking notch when tremor frequency changes |

## Results 
**RViz demo**, tremor around 8.5 Hz, arm tip RMS error: 7.5 mm unfiltered, 2.0 mm with a fixed notch.

**Frequency sweep 6 to 12 Hz**, one joint, RMS error:

| Method | Error (deg) |
|---|---|
| No filter | 1.63 |
| Fixed notch (8.5 Hz) | 0.81 |
| Adaptive notch | 0.21 |

![comparison](adaptive_comparison.png)

**Real essential tremor**, 58 posture recordings ([Zenodo 19130599](https://zenodo.org/records/19130599), CC BY 4.0), median reduction of 3 to 15 Hz tremor RMS:

| Method | Median reduction | Middle half |
|---|---|---|
| Fixed notch 8.5 Hz | 16.9% | 14.3 to 20.9% |
| Fixed notch 6 Hz | 40.7% | 34.8 to 46.4% |
| Adaptive notch | 32.4% | 22.2 to 46.4% |

![real tremor](real_tremor.png)

The adaptive notch won on the clean simulated sweep but did not beat a well-placed fixed notch on real tremor (lower median). Possible reasons, not yet tested: several frequency components in real tremor, and noisy zero-crossing frequency estimates.

These are patients with essential tremor, not surgeons, and the recordings are acceleration only, so effects on intended motion are not measured here.

## Demo
Unfiltered (red trail) and notch filtered (green trail):

![demo](demo.gif)

## Run
ROS 2 Jazzy on Ubuntu 24.04:

    sudo apt install ros-jazzy-urdf-tutorial
    cp surgical_arm.urdf ~/
    bash filter.sh

Experiment (Python with numpy and matplotlib):

    python compare_adaptive.py
    python real_tremor.py    # also needs scipy and the .mat file

## Limitations
- The RViz demo and frequency sweep use simulated tremor (sine wave, sweep with small noise). No surgeon data.
- Tremor amplitude in the RViz demo is exaggerated so that it is visible.
- The adaptive notch uses simple zero-crossing frequency estimation, not WFLC or BMFLC.
- Kinematic visualisation only; no dynamics or hardware.

## Tools
SolidWorks 2025 (part and assembly design, VBA macros), ROS 2 Jazzy, Python. Code was written with AI assistance.

## Author

**Jayasri**  
B.E. Robotics and Automation  
GitHub: [Jayasri-robotics](https://github.com/Jayasri-robotics)
