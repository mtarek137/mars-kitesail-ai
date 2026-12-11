# Data notes: real flight logs

## File inspected

`log_2023-05-12_14-22-44.csv`

- 77,685 rows, 48 columns
- 10 Hz: `time` steps 0.1 s
- `time` is a unix timestamp in seconds (starts at 1683894164.258, i.e. 2023-05-12 14:22:44 UTC)
- One flight session, 8 pumping cycles

## Columns

| column | unit | what it is |
|---|---|---|
| time | s (unix) | timestamp of the sample |
| date | - | calendar date as text |
| time_of_day | - | clock time as text |
| kite_0_vx, kite_0_vy, kite_0_vz | m/s | kite velocity, sensor 0 |
| kite_0_latitude, kite_0_longitude | deg | kite GPS position, sensor 0 |
| kite_0_altitude | m | kite altitude, sensor 0 |
| kite_0_roll, kite_0_pitch, kite_0_yaw | deg | kite attitude, sensor 0 |
| kite_1_vx, kite_1_vy, kite_1_vz | m/s | kite velocity, sensor 1 |
| kite_1_latitude, kite_1_longitude | deg | kite GPS position, sensor 1 |
| kite_1_altitude | m | kite altitude, sensor 1 |
| kite_1_roll, kite_1_pitch, kite_1_yaw | deg | kite attitude, sensor 1 |
| ground_upwind_direction | deg | wind direction the wind comes from (0-360) |
| ground_wind_velocity | m/s | wind speed at ground |
| ground_tether_reelout_speed | m/s | tether reel-out speed, negative = reel-in |
| ground_tether_length | m | tether length |
| ground_tether_force | N | tether force |
| kite_pos_east | m | kite position east of the ground station |
| kite_pos_north | m | kite position north of the ground station |
| kite_height | m | kite height above ground |
| kite_elevation | rad | elevation angle of the tether (NOT degrees) |
| kite_azimuth | rad | azimuth angle of the tether (NOT degrees) |
| kite_distance | m | distance from ground station to kite |
| kite_heading | rad | kite heading (NOT degrees) |
| kite_course | rad | kite course over ground (NOT degrees) |
| kite_actual_steering | - | steering actually applied, scale unclear from the data |
| kite_actual_depower | - | depower actually applied, percentage-like scale |
| kite_set_steering | - | steering command, percentage-like scale |
| kite_set_depower | - | depower command, percentage-like scale |
| ground_mech_energy | J | mechanical energy at the winch |
| ground_mech_power | W | mechanical power at the winch |
| airspeed_temperature | degC | air temperature at the airspeed sensor |
| airspeed_angle_of_attack | deg | angle of attack from the airspeed sensor |
| airspeed_sideslip_angle | deg | sideslip angle from the airspeed sensor |
| airspeed_apparent_windspeed | m/s | apparent wind speed at the kite |
| kite_turn_rate | rad/s | turn rate of the kite |
| flight_phase | text | phase label (empty in this file) |
| flight_phase_index | - | 1 to 4, phase of the pumping cycle |
| cycle | - | pumping cycle number, 0 to 8 |

## Things to know before you load it

1. **Missing values are not empty.** Bad samples are written as `3.4028235e+38` (the float32 maximum), not as a blank. Replace anything above about 1e30 with NaN, or your plots and statistics will be nonsense. In this file `kite_0_latitude` and `kite_0_longitude` are full of them.
2. **Two angle conventions in the same file.** `roll`, `pitch`, `yaw` and `upwind_direction` are degrees. `elevation`, `azimuth`, `heading`, `course` and `turn_rate` are radians. Convert before comparing anything.
3. **Some columns are sparse.** `kite_set_steering` and `kite_set_depower` only appear in about 10,800 of 77,685 rows, and `flight_phase_index` in about 7,800. A command is only logged when one is sent, so forward-fill or mask, never assume zero.
4. **Two sensors, one kite.** `kite_0_*` and `kite_1_*` are two sources of the same kite state. Sensor 0 carries the bad GPS values in this file, sensor 1 looks clean. Check per file which one to trust.
5. **`time` is absolute, not relative.** Subtract the first value to get `time_s` starting at 0, which is what schema v1 expects.

## Mapping to schema v1

| schema v1 column | source in this file |
|---|---|
| time_s | `time` minus its first value |
| kite_x_m / kite_y_m | `kite_pos_east` / `kite_pos_north` |
| kite_z_m | `kite_height` |
| vx_mps / vy_mps / vz_mps | `kite_1_vx` / `kite_1_vy` / `kite_1_vz` |
| roll_deg / pitch_deg / yaw_deg | `kite_1_roll` / `kite_1_pitch` / `kite_1_yaw` (already degrees) |
| tether_force_N | `ground_tether_force` |
| tether_length_m | `ground_tether_length` |
| reel_speed_mps | `ground_tether_reelout_speed` |
| wind_speed_mps | `ground_wind_velocity` |
| wind_dir_deg | `ground_upwind_direction` |
| apparent_wind_speed_mps | `airspeed_apparent_windspeed` |
| apparent_wind_dir_deg | not in this file, needs deriving |
| power_W | `ground_mech_power` |
| phase | `flight_phase_index` mapped to reel_out / transition / reel_in |
| cmd_* | `kite_set_steering`, `kite_set_depower` (steering and depower only, no reel/tension/elevation commands) |

Gap to close: schema v1 has four command columns (reel speed, tension, elevation, figure-eight size). This log only has steering and depower commands. Either the prototype does not command the other two, or they are set before the flight and not logged. Decide this with GNC and write it down.
