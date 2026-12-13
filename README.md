# Gravity Battery Simulation

EEE 3003 – Electromechanical Energy Conversion  
Muğla Sıtkı Koçman University – Department of Electrical and Electronics Engineering  
Prepared by İrem Tezcan and Yaren Gök, December 2026.

## Project description

This project is a Python simulation of a gravity-based energy storage system using a separately excited DC machine. During charging, the machine operates as a motor to lift a mass. During discharging, the descending mass drives the machine as a generator to recover electrical energy.

The graphical interface shows the mass position, state of charge, electrical measurements, power and voltage graphs, energy balance and machine rating checks. The model assumes constant speed, linear magnetization and fixed transmission and conversion efficiencies. It is an educational simulation, not a physical prototype or hardware controller.

## How to run

Python 3 with Tkinter is required. On a standard Windows Python installation, no additional Python packages are needed.

1. Download `gravity_battery.py`.
2. Open a terminal in the folder containing the file.
3. Run:

```bash
python gravity_battery.py
```

Set the mass, shaft height, vertical speed and field current. Apply the inputs, select Charge (motor), then Discharge (generator). Reset the system before starting another case.

## Simulation results

All complete-cycle cases use a 30 m shaft.

| Case | Mass (kg) | Speed (m/s) | Field current (A) | Transformer | Round-trip efficiency |
| --- | ---: | ---: | ---: | --- | ---: |
| Reference | 3000 | 0.50 | 1.67 | On | 74.54% |
| Increased load | 5000 | 0.48 | 1.67 | On | 72.46% |
| Reduced excitation | 3000 | 0.50 | 1.00 | On | 69.20% |
| Without transformer | 3000 | 0.50 | 1.67 | Off | 77.65% |

The overload test with a 10000 kg mass, 0.50 m/s and 1.67 A was blocked by the model's machine rating checks. The increased-load case also uses a different speed, so it is not an isolated mass comparison.

![Simulation results](gravity_battery_final_results.png)

## Demonstration Video

The simulation video demonstrates five different operating conditions:

- Reference charging and discharging cycle (3000 kg)
- Increased mechanical load (5000 kg)
- Reduced excitation current (1.00 A)
- Operation without the transformer
- Overload protection (10000 kg)

The video also includes a comparison of round-trip efficiency results.

**Video duration:** 3 minutes 56 seconds

[Watch the simulation video on YouTube](https://youtu.be/MjrTeScwWjg)


## Screenshots

![Reference cycle](screenshots/figure_05.webp)

See the `screenshots` folder for the other operating cases.

## Reference

S. D. Umans, *Fitzgerald & Kingsley’s Electric Machinery*, 7th ed., Chapter 7, Problems 7.5–7.8. The simulation uses the reference machine ratings and a linear magnetization approximation, not the nonlinear saturation model.
