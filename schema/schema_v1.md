# Run data schema, v1

The contract between the GNC team, who produce the runs, and the AI team, who
learn from them. Both teams work to this file. If it changes, the version
changes and both teams hear about it before any file is sent.

## Files per run

Every run produces three files with the same base name:

- `<run>_true.csv`: true values from the simulator
- `<run>_sensor.csv`: the same flight as the sensors report it, with noise
- `<run>_meta.txt`: run settings, seed, simulator version, date, kite area, kite mass

The two CSV files have the same columns in the same order. Only the values
differ.

## Header row

23 columns, exact spelling, exact order:

    time_s,kite_x_m,kite_y_m,kite_z_m,vx_mps,vy_mps,vz_mps,roll_deg,pitch_deg,yaw_deg,tether_force_N,tether_length_m,reel_speed_mps,wind_speed_mps,wind_dir_deg,apparent_wind_speed_mps,apparent_wind_dir_deg,power_W,phase,cmd_reel_speed_mps,cmd_tension_N,cmd_elevation_deg,cmd_figure8_size_m

| # | Column | Unit | Meaning |
| --- | --- | --- | --- |
| 1 | time_s | s | Time from the start of the run |
| 2 | kite_x_m | m | Kite position, east |
| 3 | kite_y_m | m | Kite position, north |
| 4 | kite_z_m | m | Kite position, up |
| 5 | vx_mps | m/s | Kite velocity, east |
| 6 | vy_mps | m/s | Kite velocity, north |
| 7 | vz_mps | m/s | Kite velocity, up |
| 8 | roll_deg | deg | Kite roll |
| 9 | pitch_deg | deg | Kite pitch |
| 10 | yaw_deg | deg | Kite yaw, compass degrees |
| 11 | tether_force_N | N | Tension in the tether |
| 12 | tether_length_m | m | Tether paid out |
| 13 | reel_speed_mps | m/s | Reel speed, positive while paying out |
| 14 | wind_speed_mps | m/s | True wind speed at the kite |
| 15 | wind_dir_deg | deg | Compass direction the wind comes from |
| 16 | apparent_wind_speed_mps | m/s | Air speed relative to the kite |
| 17 | apparent_wind_dir_deg | deg | Compass direction the apparent wind comes from |
| 18 | power_W | W | Power at the reel, force times reel speed |
| 19 | phase | text | reel_out, transition or reel_in |
| 20 | cmd_reel_speed_mps | m/s | Commanded reel speed |
| 21 | cmd_tension_N | N | Commanded tether tension |
| 22 | cmd_elevation_deg | deg | Commanded elevation angle |
| 23 | cmd_figure8_size_m | m | Commanded figure-eight size |

## Rules

1. One row per sample, at 10 Hz. `time_s` starts at 0 and steps by 0.1 s.
2. Coordinates: x east, y north, z up, in metres, origin at the ground anchor.
3. `wind_dir_deg` is the direction the wind comes from, in compass degrees
   (0 = from north, 90 = from east). `apparent_wind_dir_deg` uses the same
   convention.
4. `phase` is exactly one of `reel_out`, `transition`, `reel_in`.
5. Every run produces two CSV files with identical columns: the true values,
   and the noisy sensor version.
6. Every run produces one metadata text file with the run settings, the seed,
   the simulator version, the date, the kite area and the kite mass.
7. Missing values stay as empty cells. Columns are never dropped or reordered
   to work around a gap.
8. Any change to the columns bumps the version to v2, and both teams are told
   before a file is sent.
