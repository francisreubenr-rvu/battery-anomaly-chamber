// Report body. Markup: **bold**, *italic*, [@key] citation, @fig:id / @tab:id / @eq:id cross-reference,
// _{sub} ^{sup}, [INSERT ...] placeholder (highlighted). No em or en dashes anywhere.
const S = require("./figs/sim_results.json");
const dc = S.discharge;
const PR = require("../paper/results.json");
const f2 = (v) => (v === null ? "n/s" : String(v));
const B = [];
const ch = (n, title) => B.push({ t: "chapter", n, title });
const h1 = (text) => B.push({ t: "h1", text });
const h2 = (text) => B.push({ t: "h2", text });
const h3 = (text) => B.push({ t: "h3", text });
const p = (text) => B.push({ t: "p", text });
const ul = (...items) => B.push({ t: "bullets", items });
const ol = (inst, ...items) => B.push({ t: "bullets", numbered: true, inst, items });
const fig = (id, file, caption, width) => B.push({ t: "fig", id, file, caption, width });
const tab = (id, caption, header, rows, widths, o = {}) => B.push({ t: "table", id, caption, header, rows, widths, ...o });
const eq = (id, text) => B.push({ t: "eq", id, text });

// =====================================================================================
ch(1, "Introduction");
h1("1.1 Background");
p("Rechargeable lithium-ion cells sit inside almost everything we carry, from phones and laptops to e-bikes and electric scooters. Their capacity, internal resistance, ageing rate and safety all depend strongly on temperature [@ma]. A cell that gives its full rated capacity on a lab bench at 25 °C behaves differently on a dashboard in a parked car in May, or in an unheated room on a winter morning. Post-mortem studies show that ageing follows two different mechanisms on either side of room temperature: lithium plating dominates in the cold and solid electrolyte interphase growth dominates in the heat [@waldmann]. At the far end, a cell that is pushed past its thermal limits can enter thermal runaway, a self-heating chain of decomposition reactions [@feng,lenz].");
p("Because of this, battery makers and test labs do not characterise a cell at one temperature. They place it inside an environmental chamber and connect it to a separate charge and discharge cycler through a cable port. The chamber sets the climate and the cycler measures what the cell does. Both instruments are accurate, but they are expensive, large and normally found only in industry or well funded research groups. Standards such as UN 38.3 for transport, IEC 62133-2 for portable cell safety and IEC 60068-2-78 for damp heat testing describe the conditions these chambers create [@un383,iec62133,iec60068].");
h1("1.2 Motivation");
p("In India this matters more. Many of our cities see air temperatures above 40 °C for weeks before the monsoon, while humid coastal cities hold high relative humidity for most of the year. Two-wheeler packs and phone batteries live through these conditions every day. Yet the low-cost battery testers that students and small workshops build, usually with an ESP32 or Arduino, run at whatever the room temperature happens to be. Their readings of capacity and internal resistance are therefore mixed up with the weather on the day of the test.");
p("Our earlier IoT prototype in this course, a battery leak and anomaly sentinel, used an MQ-135 gas sensor, an FSR-402 force sensor and a DS18B20 probe to watch a small pack for venting, swelling and heating. It could observe a cell, but it could not control the conditions the cell was in. Feedback on that prototype pointed us towards an active, closed-loop instrument. This project is the result: the same sensors now sit inside a small chamber that we can heat, cool and humidify on command.");
h1("1.3 Problem context");
p("Put simply, a student lab cannot answer the question \"how does this cell behave on a hot Delhi afternoon compared with a mild Bengaluru morning\" without either guessing or borrowing equipment worth several lakh rupees. A benchtop environmental chamber of 50 to 100 L is listed at about Rs 1.5 to 3 lakh by one Indian supplier, and that is before buying a separate battery cycler. We want a box that costs a few hundred rupees in new parts, reuses hardware we already own, can be set from a phone, records everything, and stops itself safely if anything goes wrong.");
h2("1.3.1 Why temperature and humidity matter");
ul("**Capacity and power:** at low temperature ion transport slows and internal resistance rises, so the usable capacity and the power a cell can deliver both fall [@ma,xu].",
  "**Ageing:** sustained heat speeds up side reactions, while charging in the cold can plate lithium metal on the anode [@waldmann,bu410].",
  "**Safety:** above roughly 70 °C the first exothermic reactions inside a lithium-ion cell begin, and the chain can end in venting and fire [@feng,lenz].",
  "**Humidity:** moisture does not usually enter a sealed 18650 can, but it affects terminals, holders, protection circuits and condensation on cold surfaces, which is why damp heat tests forbid condensation on the specimen [@iec60068].");
h1("1.4 Scope");
p("This report covers the V1 prototype built in the first week of November 2026 and the full system planned for the December 2026 semester examination. Charging, abuse tests, sub-zero tests and any claim of compliance with battery standards are out of scope. Figures that need hardware data are kept as reserved frames until the V1 bench tests are done, and every model result is labelled \"Simulation\".");
// =====================================================================================
ch(2, "Objectives");
h1("2.1 Primary objective");
p("Build a low-cost, Wi-Fi connected battery test chamber that holds a single cylindrical cell at a chosen temperature and humidity, measures the cell while it is stressed, and shuts down safely on its own, so that temperature-aware battery tests become possible in a student laboratory.");
h1("2.2 Specific objectives");
ol(1, "Design and assemble an insulated chamber of about 3 to 6 litres with a PWM-controlled resistive heater, an ice-store cooling path and passive humidity control, using mostly parts already owned by the team.",
  "Control chamber air temperature with a PID loop on the ESP32 and compare it with simple on/off control.",
  "Measure cell terminal voltage, discharge current, surface temperature, swelling force and gas response, and estimate internal resistance from the voltage step at load switch-on.",
  "Stream all data over MQTT to a dashboard that shows live charts, accepts a setpoint from a phone and raises alerts.",
  "Replay a real day of weather from a chosen Indian city, time-compressed, inside the chamber.",
  "Run a temperature-dependent first-order Thevenin model of the cell alongside the hardware and flag drift between predicted and measured voltage.",
  "Enforce layered safety: software limits, a latched trip state and an independent bimetal thermostat in the heater supply.");
h1("2.3 Measurable targets");
p("@tab:targets turns these objectives into numbers we can test against. The temperature range is limited at the top by safety and at the bottom by how cold an ice store can make a small box at Bengaluru room temperature.");
tab("targets", "Measurable targets for the V1 prototype and the final system", ["Parameter", "V1 target", "Final target", "How we will check it"], [
  ["Air temperature range (room 25 to 28 °C)", "about 20 °C to 45 °C", "about 18 °C to 45 °C", "Step tests logged at 0.5 Hz"],
  ["Holding stability at setpoint", "within ±0.5 K", "within ±0.3 K", "RMS error over 30 min after settling"],
  ["Overshoot on a 5 K step", "below 1 K", "below 0.5 K", "Step response, @fig:simstep and @fig:phstep"],
  ["Cell surface limit", "50 °C working, 55 °C trip", "same", "Forced trip test"],
  ["Telemetry rate", "1 record every 2 s", "1 s electrical, 2 s climate", "Timestamps in the CSV log"],
  ["Dashboard latency", "below 2 s", "below 1 s", "Publish time vs display time"],
  ["Alert latency (software)", "below 5 s", "below 3 s", "Injected fault, time to MQTT alert"],
  ["Hardware cutoff", "opens at about 60 °C", "same, plus thermal fuse", "Heat gun on KSD301, no cell inside"],
  ["Ghost curve error", "below 50 mV RMS", "below 30 mV RMS", "Held-out run at a new temperature"],
  ["Cost of new parts", "Rs 350 to 650", "below Rs 1,500", "Bill of materials, @tab:hw"],
], [2.6, 1.7, 1.7, 2.6]);
// =====================================================================================
ch(3, "Literature Survey and Research Gap");
h1("3.1 Commercial practice");
p("Industrial battery characterisation pairs a temperature and humidity chamber with a separate battery cycler. Xu et al. [@xu] followed exactly this pattern when they built a temperature-dependent second-order RC model of an 18650 cell: they placed the cell in an incubator, connected it to a commercial cycler, and tested it at five temperatures between 5 °C and 45 °C. The model fitted voltage within about 30 mV, and a dual Kalman filter estimated state of charge within 0.4 %. The method is sound, but the equipment is not something a student group can buy.");
h1("3.2 Low-cost temperature chambers");
p("Sánchez et al. built OpenTCC, an open source temperature-control chamber of about 72 litres with heating pads, two Peltier modules and an Arduino [@opentcc]. It reached 20 °C to 55 °C with ±0.2 °C hysteresis control for about 400 euro, but heating from 20 °C to 55 °C took two hours and cooling back took over four, which shows how weak thermoelectric cooling is in a large volume. Garrido-López et al. went further with an ESP32 and Peltier modules driven by an H-bridge under cascade PID control, and used the chamber to replay recorded cold-chain temperature histories with a mean absolute error near 0.19 °C [@garrido]. That replay idea is the closest precedent for our climate replay, but it was applied to food logistics, not batteries. Two groups have built low-cost chambers for batteries. Youngleson and Rajakaruna describe a low-cost climate chamber for testing lithium-ion batteries under site conditions [@youngleson]. Fatmawati et al. built an Arduino-controlled chamber that held tropical conditions of 25 °C to 35 °C and 70 % to 80 % relative humidity for a month-long calendar ageing test of a LiFePO4 cell, checked against national weather service data [@fatmawati].");
h1("3.3 Low-cost battery testers");
p("Acosta-Rivera et al. used an ESP32 with current and voltage sensors, relay-switched charging and a fixed resistive load, sent data over MQTT to a database and a Node-RED dashboard, and cycled 18650-based packs 200 times [@acosta]. They estimated internal resistance from the voltage drop under load. Their tests ran at a roughly constant room temperature, and they list controlled thermal conditions as future work. Phantanaikasem et al. built an ESP32 capacity tester with online monitoring for teaching and reported a capacity error of about 1.7 % [@phan]. Neither tester controls the environment.");
h1("3.4 Cell models and thermal behaviour");
p("Equivalent circuit models describe a cell as an open-circuit voltage source with a series resistance and one or more RC pairs. Hu, Li and Peng compared twelve such models and found that simple first-order RC models are competitive for many cells [@hu]. Plett showed how such models are identified and used inside Kalman filters for battery management [@plett]. Temperature enters these models mainly through the resistances and capacity [@xu,ma]. On the safety side, Feng et al. and Lenz et al. describe the onset temperatures and interactions of the decomposition reactions that lead to thermal runaway [@feng,lenz], and Waldmann et al. show how ageing mechanisms change with temperature [@waldmann].");
h1("3.5 Weather data for replay");
p("Hourly reanalysis datasets such as ERA5 give consistent, gridded temperature and humidity for any place on Earth [@era5]. Open-Meteo exposes historical reanalysis through a free web API [@openmeteo], and NASA POWER offers a similar hourly point service [@power]. These sources make it possible to pick a city and a date and obtain 24 hourly values that a chamber can follow.");
h1("3.6 Literature survey table");
p("@tab:lit summarises the twelve papers that shaped our design, in the format required by the school.");
tab("lit", "Literature survey of related work", ["SN", "Paper title", "DOI", "Methodology / Algorithms used", "Datasets", "Evaluation Metrics", "Tools / frameworks", "Research gap", "Results / Findings", "Remarks"], [
  ["1", "Cycling-induced degradation analysis of Li-ion batteries under static and dynamic charging [@acosta]", "10.3390/wevj16080411", "Charge and discharge cycling, IR from voltage drop, SoH trend fits", "Own measurements, 200 cycles on 18650 packs", "SoH, IR, capacity fade", "ESP32, current sensor, MQTT, MySQL, Node-RED", "Tests at constant room temperature only", "Low-cost rig tracks degradation trends", "Our main baseline; we add controlled climate"],
  ["2", "SoC estimation based on temperature-dependent second-order RC model [@xu]", "10.3390/electronics8091012", "2RC Thevenin model with T-dependent parameters, HPPC, dual Kalman filter", "Own tests at 5 to 45 °C on an 18650 cell", "Voltage error, SoC error", "Incubator, commercial cycler, MATLAB", "Needs expensive chamber and cycler", "About 30 mV model error, SoC within 0.4 %", "Template for our ghost curve model"],
  ["3", "Reproducing cold-chain conditions in real time using a Peltier-based climate system [@garrido]", "10.3390/s25216689", "Cascade 2-DOF PID, anti-windup, polarity hysteresis", "Recorded cold-chain temperature histories", "MAE of tracking", "ESP32, Peltier modules, H-bridge", "Applied to food, not batteries", "MAE near 0.19 °C over long replays", "Closest precedent for climate replay"],
  ["4", "OpenTCC: open source low-cost temperature-control chamber [@opentcc]", "10.1016/j.ohx.2020.e00099", "Hysteresis on/off control of pads and Peltier modules", "Chamber step tests", "Range, stability, ramp time", "Arduino, MOSFETs, XPS foam", "No cell testing, no IoT, slow cooling", "20 to 55 °C, ±0.2 °C, about 400 euro", "Showed insulation and small volume matter"],
  ["5", "Low-cost battery capacity tester with online monitoring [@phan]", "10.1109/iEECON60677.2024.10537917", "Constant-current discharge, coulomb counting", "Own capacity tests", "Capacity error", "ESP32, cloud dashboard", "Ambient temperature not controlled", "Capacity error about 1.7 %", "Good teaching baseline"],
  ["6", "Interaction and variability of thermal decomposition reactions of a Li-ion cell [@lenz]", "10.1149/1945-7111/acd964", "Analysis of decomposition reactions and their interaction", "Cell thermal analysis data", "Reaction onset and heat release", "Thermal analysis methods", "Not a test-rig paper", "Describes the reaction chain in runaway", "Basis of our temperature limits"],
  ["7", "Temperature dependent ageing mechanisms in Li-ion batteries [@waldmann]", "10.1016/j.jpowsour.2014.03.112", "Cycling at many temperatures, post-mortem analysis", "Commercial 18650 cells", "Ageing rate, Arrhenius plot", "Cyclers, chambers, microscopy", "Lab-grade equipment", "Plating in the cold, SEI growth in the heat", "Motivates testing across temperature"],
  ["8", "Thermal runaway mechanism of Li-ion battery for EVs: a review [@feng]", "10.1016/j.ensm.2017.05.013", "Review of abuse triggers and reaction chain", "Published abuse test results", "Characteristic temperatures", "Calorimetry, abuse tests", "Review only", "Maps triggers to runaway stages", "Why we forbid abuse tests"],
  ["9", "A comparative study of equivalent circuit models for Li-ion batteries [@hu]", "10.1016/j.jpowsour.2011.10.013", "Twelve ECMs identified and compared", "Lab test profiles on two chemistries", "Voltage RMS error, complexity", "Optimisation-based fitting", "Single temperature focus", "Simple 1RC models are competitive", "Justifies 1RC in V1"],
  ["10", "Temperature effect and thermal impact in Li-ion batteries: a review [@ma]", "10.1016/j.pnsc.2018.11.002", "Review of low and high temperature effects", "Published studies", "Capacity, power, ageing, safety", "Review", "No low-cost test method", "Performance and life both depend on temperature", "Background for Chapter 1"],
  ["11", "EKF for battery management systems, Part 2: modeling and identification [@plett]", "10.1016/j.jpowsour.2004.02.032", "Cell models with hysteresis, parameter identification", "HEV LiPB cell tests", "Voltage prediction error", "System identification, EKF", "Expensive identification data", "Model-based state estimation works in practice", "Guides our parameter fitting"],
  ["12", "Low-cost environmental chamber for battery calendar aging under tropical conditions [@fatmawati]", "10.12928/telkomnika.v24i3.27666", "Arduino control with passive insulation, profile checked against weather service data", "One-month calendar ageing of a 15 Ah LFP cell", "Temperature and RH stability, capacity retention", "Arduino, temperature and humidity sensors", "Fixed tropical band, no arbitrary day replay or cell model", "Held about 29.5 °C ±0.6 °C and 70 to 80 % RH for 13 days", "Closest battery chamber; we add replay of any day, a twin and IoT control"],
], [0.4, 1.45, 1.15, 1.35, 1.05, 1.1, 1.05, 1.1, 1.2, 1.1], { size: 14, splitRows: true });
h1("3.7 Comparison of capabilities");
tab("gap", "Capability comparison of closely related work and this project", ["Work", "Controlled temperature", "Humidity", "Cell measurement", "IoT dashboard", "Cell model", "Climate replay", "Low cost"], [
  ["Xu et al. [@xu]", "Yes", "No", "Yes", "No", "Yes", "No", "No"],
  ["OpenTCC [@opentcc]", "Yes", "No", "No", "No", "No", "No", "Yes"],
  ["Garrido-López et al. [@garrido]", "Yes", "No", "No", "Yes", "No", "Yes (food)", "Yes"],
  ["Acosta-Rivera et al. [@acosta]", "No", "No", "Yes", "Yes", "No", "No", "Yes"],
  ["Phantanaikasem et al. [@phan]", "No", "No", "Yes", "Yes", "No", "No", "Yes"],
  ["Fatmawati et al. [@fatmawati]", "Yes", "Yes", "Yes", "Monitoring", "No", "Diurnal band", "Yes"],
  ["This project", "Yes", "Measured in V1, controlled later", "Yes", "Yes", "Yes", "Yes (battery)", "Yes"],
], [2.2, 1.1, 1.3, 1, 1, 0.9, 1, 0.8], { size: 18, align: "center" });
h1("3.8 Research gap");
p("Low-cost ESP32 battery testers in the literature mostly test at a constant room temperature and list thermal testing as future work [@acosta,phan]. Low-cost temperature chambers exist and can replay recorded climates [@opentcc,garrido], and a few have been built for batteries, but they hold a fixed band or a typical diurnal cycle rather than any chosen day [@youngleson,fatmawati]. Temperature-dependent cell models exist, but they were fitted with commercial incubators and cyclers [@xu]. To our knowledge no student-scale design combines a controlled climate, in-chamber cell health sensing, replay of an arbitrary recorded day and a live model comparison in one instrument. That is the gap we try to close.");
h2("3.8.1 Novelty claimed in this work");
ol(2, "**Climate replay:** real hourly temperature and humidity for a chosen city and day are fetched from a weather API and replayed, time-compressed, inside the chamber.",
  "**In-chamber sentinel:** the chamber stresses the cell and also watches it for gas, swelling and abnormal heating, which commercial chambers leave to separate instruments.",
  "**Thermal fingerprint:** the cell's surface temperature response to a small air temperature step gives a time constant and gain that act as a cheap health indicator next to internal resistance.",
  "**Ghost curve twin:** a first-order Thevenin model with temperature-dependent parameters draws its predicted voltage over the measured voltage and flags drift.",
  "**Very low cost:** most parts were already bought for our earlier prototype, and the new parts cost about Rs 350 to 650.");

// =====================================================================================
ch(4, "Project Description and Design");
h1("4.1 System overview");
p("The system has four parts: the chamber with its actuators, the cell bay with its sensors, the ESP32 controller, and the IoT layer made of an MQTT broker, a Node-RED dashboard and a Python model. @fig:block shows how they connect. Power for the heater comes from a 12 V adapter through a fuse and a normally closed 60 °C bimetal thermostat, so the heater can be cut off even if the ESP32 stops responding.");
fig("block", "block_diagram.png", "System block diagram of the battery test chamber", 15.2);
h1("4.2 Architecture");
p("We use a three-layer IoT architecture. The perception layer holds the sensors and actuators. The network layer is the ESP32 Wi-Fi link and an MQTT broker running on a laptop or Raspberry Pi. The application layer holds the dashboard, the logger, the climate profile builder and the cell model. MQTT suits this split because it is light, works over unreliable Wi-Fi, supports quality of service levels and offers a last will message that tells the dashboard when the node drops off [@mqtt]. The node publishes a JSON telemetry record every 2 s on chamber/01/telemetry and listens for setpoints, commands and replay profiles on separate topics. @fig:dataflow shows the data paths.");
fig("dataflow", "iot_dataflow.png", "IoT data flow between the chamber node, broker, dashboard and model", 15.2);
h1("4.3 Enclosure and physical layout");
p("The chamber is a thermocol box with walls of about 25 to 30 mm and a lid sealed with a foam strip The design inner size is 20 × 15 × 15 cm, about 4.5 L, which leaves room for the tray, the cell holder and an air gap around the heater. A small fan blows across the cement heater so the cell is warmed by moving air and never by direct radiation, a rule commercial damp heat chambers also follow [@iec60068]. The cell sits on an aluminium tray in a standard holder, with the DS18B20 taped to its surface and the FSR-402 held under a light clamp. The ice store is a frozen water bottle in a separate small box, joined to the chamber by two short ducts; a fan in one duct acts as a valve. The discharge resistor, the electronics and the adapter stay outside so that their heat does not disturb the test. @fig:enclosure shows the layout.");
fig("enclosure", "enclosure.png", "Planned layout of the chamber, cell bay and ice store", 14.5);
h1("4.4 Hardware components");
p("@tab:hw lists every part with its role and its cost. Parts marked as owned were bought for our earlier sentinel prototype. Salvaged parts come from old equipment. Prices for new parts are the approximate local prices we found while planning and must be replaced with the actual bill amounts.");
tab("hw", "Hardware components, roles and approximate cost", ["Component", "Qty", "Role in the chamber", "Source", "Approx. cost (Rs)"], [
  ["ESP32 DevKit V1", "1", "Controller, PID, safety logic, Wi-Fi, MQTT [@esp32]", "Owned", "0 (owned)"],
  ["DS18B20 probe", "1", "Cell surface temperature, 1-Wire [@ds18b20]", "Owned", "0 (owned)"],
  ["MQ-135 gas sensor", "1", "Detects vapour from a venting cell (broad response)", "Owned", "0 (owned)"],
  ["FSR-402 force sensor", "1", "Swelling force under clamp", "Owned", "0 (owned)"],
  ["0.96 inch OLED, buzzer, RGB LED", "1 each", "Local readout, alarm, state colour", "Owned", "0 (owned)"],
  ["Resistors, breadboards, wires", "lot", "Dividers, pull-ups, gate resistors", "Owned", "0 (owned)"],
  ["DHT22 (AM2302)", "1", "Chamber air temperature and humidity [@dht22]", "New", "about 250 (DHT11 about 70)"],
  ["IRLZ44N MOSFET", "2", "Low-side switches for heater and load [@irlz44n]", "New", "about 80 (40 each)"],
  ["Cement resistor 10 ohm 10 W", "2", "Heater element and discharge load", "New", "about 40 (20 each)"],
  ["KSD301 60 °C NC thermostat", "1", "Hardware cutoff in heater supply", "New", "54"],
  ["Thermocol box", "1", "Insulated enclosure", "New", "about 50"],
  ["Fuse and holder, 2 A", "1", "Over-current protection of 12 V line", "New", "about 24"],
  ["12 V adapter", "1", "Heater and fan supply", "Salvaged, 12 V 2 A", "0"],
  ["PC fan 12 V", "1 to 2", "Air mixing and ice-store valve", "Salvaged", "0"],
  ["18650 cell", "1 to 2", "Device under test", "Samsung INR18650-25R, 2500 mAh, or salvaged", "about 585 new, 0 salvaged"],
  ["Silica gel, sponge, frozen bottle", "lot", "Passive humidity and cold store", "Salvaged", "0"],
  ["Total for new parts", "", "", "", "about 498 with DHT22, about 318 with DHT11, cell extra"],
], [2.3, 0.6, 3.0, 1.1, 1.9], { size: 19 });
p("Weather profiles come from the Open-Meteo historical API [@openmeteo] or the NASA POWER hourly service [@power], both based on global reanalysis [@era5]; the profiles in this report came from NASA POWER after the Open-Meteo daily request limit was reached. Two parts need a warning. First, a 10 ohm resistor on 12 V dissipates 14.4 W, which is above the 10 W rating of the cement resistor we planned to buy. The firmware therefore caps the heater duty cycle at 60 %, which limits the average power to about 8.6 W; a 25 W aluminium-clad resistor would remove this limit. Second, cells salvaged from dead packs are the cells most likely to be damaged. We will only use a salvaged cell if it has no dents or wrap damage, holds above 3.0 V after a week of storage and shows a plausible internal resistance; otherwise we will buy a new branded cell.");
h1("4.5 Software tools");
tab("sw", "Software tools and their purpose", ["Tool", "Purpose"], [
  ["Arduino IDE 2 or PlatformIO (ESP32 Arduino core)", "Firmware: sensor drivers, PID, state machine, MQTT client"],
  ["Libraries: OneWire, DallasTemperature, DHT, PubSubClient, ArduinoJson, Adafruit SSD1306", "Sensor access, MQTT, JSON telemetry, OLED"],
  ["Eclipse Mosquitto [@mosquitto]", "MQTT broker on a laptop or Raspberry Pi"],
  ["Node-RED with dashboard nodes [@nodered]", "Phone dashboard: gauges, charts, setpoint slider, start and stop, alarm log, Telegram alert"],
  ["Python 3 with NumPy, SciPy, Matplotlib, paho-mqtt, requests", "Climate profile builder, cell model, residual analysis, plots"],
  ["CSV files (V1), InfluxDB and Grafana (final)", "Data logging and history"],
  ["Git and GitHub (private repository)", "Version control for firmware, scripts and report"],
], [3.6, 4.6], { size: 20 });
// =====================================================================================
ch(5, "Methodology / Technical Implementation");
h1("5.1 Step-by-step build plan");
ol(3, "Bench-test every sensor on the ESP32 alone and record raw readings at room temperature.",
  "Calibrate the cell voltage channel against a multimeter at three voltages, and check the DS18B20 and DHT22 against a reference thermometer, and record the offsets in a calibration table before the first cell run.",
  "Wire the heater branch with the fuse and KSD301 in series, and test the cutoff with a heat gun and no cell inside.",
  "Assemble the enclosure, fans and ice store, then run open-loop heating and cooling steps to estimate the thermal time constant.",
  "Tune the PID loop from the step data and run closed-loop setpoint steps.",
  "Add the cell bay, run a rest period, then discharge through the 10 ohm load at about 25 °C and about 40 °C.",
  "Connect the dashboard, the logger and the Python model, then run the ghost curve and the climate replay tests.");
h1("5.2 Circuit description");
p("@fig:wiring shows the wiring. The heater is a 10 ohm cement resistor switched on its low side by IRLZ44N #1, driven from GPIO25 through a 100 ohm gate resistor with a 10 k pull-down so that the heater stays off while the ESP32 boots. The IRLZ44N is a logic-level MOSFET, but its on-resistance is specified at 4 V and 5 V of gate drive [@irlz44n]; at the ESP32's 3.3 V it still switches 1.2 A comfortably, and we will check its case temperature during the first long run. The fan for the ice store is switched the same way and has a flyback diode across it.");
fig("wiring", "wiring.png", "Wiring diagram of the heater, load, measurement and sensor connections", 15.2);
p("The cell is discharged through a second 10 ohm resistor switched by IRLZ44N #2. Its terminal voltage is read through a 100 k to 100 k divider into GPIO35, so a full 4.2 V cell gives 2.1 V at the pin, inside the useful range of the ESP32 ADC at 11 dB attenuation. We use only ADC1 pins because ADC2 cannot be read while Wi-Fi is active [@esp32]. The ESP32 ADC is not linear near its ends, so we apply the factory calibration curve [@adccal], add a 100 nF capacitor at the pin, and average 32 samples per reading. Discharge current is not measured directly in V1; it is computed from Ohm's law across the known load, as in @eq:current.");
eq("current", "I = V_{t} / (R_{L} + R_{ds} + R_{w})  ≈  V_{t} / 10 Ω");
p("Here V_{t} is the cell terminal voltage, R_{L} the load, R_{ds} the MOSFET on-resistance and R_{w} the wiring resistance, which we will measure once with a four-wire setup. Until then we take R_{ds} + R_{w} as 0.1 ohm, since the IRLZ44N datasheet gives 0.035 ohm at a 4 V gate and our 3.3 V drive and short leads add a little more [@irlz44n]. The MQ-135 analogue output can reach 5 V, so it passes through a 2:1 divider before GPIO34. The FSR-402 forms a divider with a 10 k resistor into GPIO33. The DS18B20 sits on GPIO4 with a 4.7 k pull-up and the DHT22 on GPIO16 with a 10 k pull-up. The OLED uses I2C on GPIO21 and GPIO22, and the buzzer and RGB LED use GPIO13 and GPIO17 to GPIO19.");
h1("5.3 Firmware structure");
p("The firmware runs a single cooperative loop with a 2 s cycle, set by the DHT22, which should not be read faster than once every two seconds [@dht22]. @fig:flowchart shows the cycle. The safety check runs before anything else in every cycle and can override every output. A hardware watchdog restarts the ESP32 if the loop stalls, and the restart lands in the BOOT state with all outputs off.");
fig("flowchart", "flowchart.png", "Firmware flowchart of one control cycle", 10.5);
h1("5.4 Control states");
p("The chamber moves between six states, shown in @fig:states: BOOT, IDLE, HEAT, COOL, SOAK and TRIP. The TRIP state is latched: once entered, it can only be left by a manual reset after the chamber has cooled, so a fault never clears itself silently.");
fig("states", "state_diagram.png", "Control state diagram of the chamber", 15.2);
h1("5.5 PID temperature control");
p("The chamber air temperature is controlled by a discrete PID loop that produces a signed output u between -100 % and +100 %. Positive values drive the heater through PWM and negative values open the ice-store fan. A small deadband around zero stops the loop from switching between heating and cooling on noise, the same problem Garrido-López et al. handled with hysteresis around polarity changes [@garrido]. ");
eq("pid", "u_{k} = K_{p} e_{k} + K_{i} Σ e_{j} Δt + K_{d} (y_{k-1} - y_{k}) / Δt");
p("In @eq:pid, e_{k} is the error between setpoint and measured air temperature, y_{k} is the measurement and Δt is 2 s. The derivative acts on the measurement rather than the error, so setpoint steps do not cause a derivative kick. The integral is frozen whenever the output is saturated and the error would push it further, which is a simple anti-windup rule. We will tune the gains from an open-loop step test, starting from the Ziegler-Nichols rules [@zn] and then trimming by hand. The starting gains used in our simulation are K_{p} = 6 %/K, K_{i} = 0.012 %/(K s) and K_{d} = 40 % s/K, and we treat them as starting values only.");
h2("5.5.1 Thermal model of the chamber");
p("To tune and test the controller before the hardware was ready, we modelled the chamber as a single lumped thermal mass, as in @eq:chamber.");
eq("chamber", "C dT/dt = P_{h} - P_{c} - (T - T_{amb}) / R_{th}");
p("C is the effective heat capacity of the air, tray, cell and inner walls, R_{th} is the thermal resistance of the box walls and leaks, P_{h} is heater power and P_{c} is the heat removed by the ice store. The parameter values in @tab:simparams are engineering estimates, not measurements. A rough check supports them: a 20 by 15 by 15 cm box has about 0.15 m² of wall, and 25 mm of thermocol with a conductivity near 0.035 W/(m K) gives a conduction loss of about 0.2 W/K, so 0.4 W/K with leaks is a reasonable guess. With these numbers the heater can lift the box about 21.6 K above the room, and the ice store can pull it down to about 19.6 °C at a 27 °C room. Both limits will be replaced by measured values once we run the first open-loop step tests.");
tab("simparams", "Assumed parameters used in the simulations", ["Parameter", "Symbol", "Value", "Basis"], [
  ["Room temperature", "T_{amb}", "27 °C", "Typical Bengaluru lab"],
  ["Effective heat capacity", "C", "400 J/K", "Estimate: air, tray, cell, inner walls"],
  ["Thermal resistance to room", "R_{th}", "2.5 K/W", "Estimate from wall area and thermocol"],
  ["Heater maximum power", "P_{h,max}", "14.4 W, capped at 60 %", "12 V across 10 ohm"],
  ["Ice-store conductance with fan on", "G_{ice}", "0.15 W/K", "Estimate"],
  ["Sensor lag and resolution", "τ_{s}", "30 s, 0.1 °C, read every 2 s", "DHT22 behaviour [@dht22]"],
  ["Cell capacity at 25 °C", "Q_{25}", "2.5 Ah", "Samsung 25R rating"],
  ["Ohmic resistance at 25 °C", "R_{0,25}", "45 mΩ", "Typical range for 18650 cells"],
  ["RC branch", "R_{1,25}, τ_{1}", "20 mΩ, 30 s", "Assumed"],
  ["Arrhenius constant", "B", "1800 K", "Assumed, to be fitted"],
  ["Capacity temperature coefficient", "α_{Q}", "0.3 % per K", "Assumed, to be fitted"],
], [2.6, 1.3, 2.2, 2.3], { size: 19 });
h1("5.6 Climate replay algorithm");
p("Climate replay turns a recorded day into a setpoint schedule. @fig:replaypipe shows the pipeline. A Python script fetches 24 hourly values of 2 m temperature and relative humidity for the chosen city and date, converts them to local time and compresses time by a factor k, so that one recorded hour becomes 60/k chamber minutes. The schedule is then made safe: temperatures are clamped to the range the chamber can reach and the cell may see, and the rate of change is limited to 0.5 K per minute. The result is sent to the ESP32 as a JSON profile, and the firmware interpolates linearly between points every 2 s.");
fig("replaypipe", "replay_pipeline.png", "Climate replay pipeline from weather data to setpoint", 15.2);
eq("replay", "T_{set}(t) = clamp( interp( t k / 3600 ; h, T_{h} ), T_{min}, T_{max} )");
p("@fig:climate shows the two profiles we prepared. On 28 May 2024, during the North Indian heatwave, the dataset gives a Delhi grid-point air temperature between " + S.delhi.tmin.toFixed(1) + " °C and " + S.delhi.tmax.toFixed(1) + " °C with relative humidity between " + S.delhi.rhmin.toFixed(0) + " % and " + S.delhi.rhmax.toFixed(0) + " %. On 29 April 2024 the Bengaluru grid point ranged from " + S.blr.tmin.toFixed(1) + " °C to " + S.blr.tmax.toFixed(1) + " °C. These are reanalysis grid values, which can differ by a few degrees from readings at a city weather station, so we treat them as realistic profiles rather than as exact local records [@power,era5]. The Delhi humidity of 6 to 14 % is far below what silica gel can reach in a box, so humidity replay in the final system will be clamped to the achievable band of roughly 35 to 85 %.");
fig("climate", "climate_profiles.png", "Hourly temperature and humidity profiles used for replay (data: NASA POWER)", 15.2);
h1("5.7 Cell measurement methods");
h2("5.7.1 Capacity by coulomb counting");
p("During a discharge the firmware integrates the computed current over time to give delivered charge, and integrates the product of voltage and current to give energy. The test stops when the terminal voltage falls to 3.0 V. The Samsung 25R is rated down to 2.5 V, so stopping at 3.0 V leaves a safe margin and keeps the cell away from deep discharge. With a 10 ohm load the current starts near 0.42 A and falls to 0.30 A at cut-off, which is roughly a C/7 rate for a 2.5 Ah cell, so a full discharge takes about seven hours. For the V1 demonstration we will compare the first 60 minutes of discharge at 25 °C and 40 °C, and run full discharges later.");
h2("5.7.2 Internal resistance from the load step");
p("When the load switch closes, the terminal voltage drops almost instantly by the voltage across the ohmic resistance R_{0}, then sags more slowly as the RC branch charges. We estimate R_{0} from the first sample after the step, as in @eq:ir, and a longer term resistance from the drop after 10 s. This is the same DC method used by Acosta-Rivera et al. [@acosta]. Because the ESP32 samples slowly, our first sample may already include some RC sag, so we expect our R_{0} to read slightly high; we will report it as \"DC resistance at about 100 ms\" rather than as true ohmic resistance. The sample delay will be logged with every pulse.");
eq("ir", "R_{0} ≈ (V_{oc} - V_{load}) / I_{load}");
h2("5.7.3 Thermal fingerprint");
p("The thermal fingerprint uses the chamber itself as the stimulus. With the cell at rest and in equilibrium, the setpoint is raised by 5 K and both the air temperature and the cell surface temperature are logged. A lumped cell follows @eq:fpmodel, where τ_{c} is its thermal time constant. Because the air does not step instantly, we estimate τ_{c} by regressing the measured slope of the cell temperature on the measured air-to-cell difference, @eq:fp, instead of fitting a single exponential to the cell alone. The time constant depends on the cell's heat capacity and on how well it exchanges heat with the moving air, and the steady gain should be close to one. A change in τ_{c} between tests of the same cell in the same holder points to a change in the cell or its mounting. We present this as an exploratory indicator, not a validated health measure.");
eq("fpmodel", "τ_{c} dT_{cell}/dt = T_{air} - T_{cell}");
eq("fp", "τ̂_{c} = Σ (T_{air} - T_{cell})² / Σ (T_{air} - T_{cell}) dT_{cell}/dt");
h1("5.8 Ghost curve: the cell model");
p("The digital twin is a first-order Thevenin model [@hu,plett] with temperature-dependent parameters, following the approach of Xu et al. [@xu]. It is written as @eq:ecm1 to @eq:ecm3, with the resistances varying with absolute temperature T in kelvin as in @eq:arr.");
eq("ecm1", "V_{t} = OCV(z, T) - V_{1} - I R_{0}(T)");
eq("ecm2", "dV_{1}/dt = - V_{1} / (R_{1} C_{1}) + I / C_{1}");
eq("ecm3", "dz/dt = - I / (3600 Q(T))");
eq("arr", "R(T) = R_{25} exp[ B ( 1/T - 1/298.15 ) ]");
p("For V1 the model uses the assumed values in @tab:simparams and an assumed open-circuit voltage curve with the general shape of a nickel-rich 18650 cell. Once real data exist, we will fit R_{0}, R_{1}, τ_{1}, B and the OCV curve from rest and pulse data at three temperatures, and validate at a fourth temperature that was not used for fitting. The model runs in Python on the laptop, takes the measured current and cell temperature from MQTT, and publishes its predicted voltage so the dashboard can draw it over the real one.");
h1("5.9 Anomaly rules");
p("The Python model and the firmware share the rules in @tab:rules. Rules marked \"firmware\" act even if the laptop is off. The residual rule uses a baseline taken from the first part of each run: we compute the mean and standard deviation of the residual between minutes 10 and 60, and raise an alert when the 30 s average of the residual leaves the band of three standard deviations.");
tab("rules", "Anomaly and safety rules", ["Rule", "Condition", "Where", "Action"], [
  ["Cell over-temperature", "T_{cell} above 50 °C (warn) or 55 °C (trip)", "Firmware", "Warn, then TRIP"],
  ["Chamber over-temperature", "T_{air} above 55 °C", "Firmware and KSD301 at 60 °C", "TRIP, hardware opens"],
  ["Unexpected self-heating", "T_{cell} - T_{air} above 3 K during a C/7 discharge", "Firmware", "Warn, stop load"],
  ["Fast heating", "dT_{cell}/dt above 1 °C per minute", "Firmware", "TRIP"],
  ["Under-voltage", "V_{t} below cut-off", "Firmware", "Stop load"],
  ["Gas", "MQ-135 reading 20 % above its burn-in baseline for 10 s (design value, tuned after burn-in)", "Firmware", "TRIP, fans to vent"],
  ["Swelling", "FSR reading 15 % above its clamped baseline (design value)", "Firmware", "TRIP"],
  ["Stale data", "No valid sensor reading for 10 s", "Firmware", "TRIP"],
  ["Model drift", "30 s mean residual outside mean ± 3 sigma", "Python twin", "Dashboard alert"],
  ["Resistance trend", "R_{0} normalised to 25 °C rises 20 % above its first value", "Python twin", "Flag cell as degraded"],
], [2.0, 3.2, 1.6, 1.6], { size: 19 });
p("Two of these sensors need honest caveats. The MQ-135 responds to a broad range of gases, needs a long warm-up and drifts with temperature and humidity, so it cannot identify electrolyte vapour; it can only report a change from its own baseline. The FSR-402 is far more useful on pouch cells than on a steel 18650 can, which barely swells before it vents. We keep both because they cost nothing extra and because the same chamber will later hold pouch cells.");
h1("5.10 Test plan");
tab("plan", "Test plan for V1 and the final system", ["ID", "Test", "Conditions", "Output", "Stage"], [
  ["T1", "Sensor calibration", "Room temperature, multimeter and reference thermometer", "Offsets and gains", "V1"],
  ["T2", "Hardware cutoff", "Heat gun on KSD301, no cell inside", "Trip temperature and time", "V1"],
  ["T3", "Open-loop steps", "Heater 60 % for 60 min, then ice fan on", "C, R_{th}, time constant", "V1"],
  ["T4", "Closed-loop steps", "27, 35, 40, 45 °C, then 30 °C", "Rise, overshoot, settling, RMS", "V1"],
  ["T5", "Discharge comparison", "10 ohm load, about 25 °C and about 40 °C", "V-Ah curves, R_{0}", "V1"],
  ["T6", "Ghost curve", "Model fed with measured I and T", "Residual, RMS error", "V1"],
  ["T7", "Climate replay", "Delhi 28 May 2024, k = 4", "Tracking error, cell response", "Final"],
  ["T8", "Thermal fingerprint", "+5 K step at rest, three repeats", "τ_{c} mean and spread", "Final"],
  ["T9", "Humidity steps", "40 % to 75 % RH at 30 °C", "Response time, dew point margin", "Final"],
  ["T10", "Anomaly injection", "Series resistor in the cell lead, fan stopped", "Alert delay, false alarms", "Final"],
], [0.6, 1.9, 2.8, 2.0, 0.8], { size: 19 });
p("Each condition will be repeated at least three times, and on at least two cells for the final system, and reported as mean and standard deviation. The V1 demonstration uses one cell, so its numbers are a first look rather than a final result.");
h1("5.11 Safety");
p("Lithium-ion cells store a lot of energy in a small can, and the reactions that drive thermal runaway start well below the temperature of a kitchen oven [@feng,lenz]. Our chamber is a heater placed next to a lithium cell, so safety was designed first and features second. @tab:safety lists the fixed limits.");
tab("safety", "Fixed safety limits", ["Item", "Limit or rule"], [
  ["Cell surface temperature", "50 °C maximum in normal tests; software trip at 55 °C"],
  ["Chamber air with a Li-ion cell inside", "Never above 55 °C; V1 setpoints clamped to 45 °C"],
  ["Hardware cutoff", "KSD301 60 °C normally closed thermostat in series with the heater, plus a 2 A fuse"],
  ["Charging", "None in V1. Later only between 15 °C and 45 °C, never below 0 °C [@bu410]"],
  ["Discharge", "Stop at the datasheet cut-off (3.0 V or higher); current at or below about C/5"],
  ["Abuse tests", "Never: no short circuit, overcharge, over-discharge, puncture, crush or heating to failure"],
  ["Supervision", "Never left unattended; at least one team member present for every run"],
  ["Location", "On a ceramic tile or metal tray, in a ventilated room, away from paper and curtains"],
  ["Emergency kit", "Sand bucket and a CO2 or ABC extinguisher within reach"],
  ["Venting", "Box is never sealed airtight; a small vent faces away from people"],
  ["Permission", "Written permission from the guide before the first run with a cell"],
  ["Damaged cells", "Any swollen, hissing, leaking or hot cell is moved with tongs to the sand bucket outdoors"],
], [2.8, 5.6], { size: 20 });
p("The safety chain has three layers. The firmware enforces the limits in every cycle and latches the TRIP state. The KSD301 opens the heater supply at about 60 °C whatever the software is doing, and the fuse protects against a short in the 12 V wiring. Finally, people and procedures: no charging, no abuse tests, no unattended runs. We mention UN 38.3, IEC 62133-2 and IEC 60068-2-78 only to place our tests in context [@un383,iec62133,iec60068]; this chamber is not built or tested to any of them and we do not claim compliance.");

// =====================================================================================
ch(6, "Results and Discussion");
p("This chapter combines simulation results from the models in Chapter 5, run with the assumed parameters of @tab:simparams, with space reserved for the hardware measurements from the V1 bench tests. Every model figure is marked \"Simulation\" in its caption. We do not report any hardware number that we have not measured.");
h1("6.1 Chamber temperature control");
h2("6.1.1 Reachable range");
p("With the 60 % duty cap, the model box can rise to " + PR.envelope.max60_at27 + " °C at a 27 °C room and the ice store can pull it down only to " + PR.envelope.min_at27 + " °C. Without the cap the maximum would be " + PR.envelope.max100_at27 + " °C, above the 55 °C limit we allow with a lithium-ion cell inside, so the cap also acts as a safety limit. The usable range for Li-ion tests is therefore about 20 °C to 45 °C at Bengaluru room temperatures.");
h2("6.1.2 Step response and holding (simulation)");
p("@fig:simstep and @tab:simctrl compare PID with on/off control over steps to 35 °C, 40 °C and 45 °C. PID reached 90 % of each step in about 16 minutes, close to the open-loop time constant of 16.7 minutes, so the heater rather than the controller sets the speed. Overshoot stayed at or below 0.68 K. On/off control rose faster because it always applies full power, but it never settled inside the ±0.5 K band. Holding 40 °C for an hour, PID gave an RMS error of " + PR.hold.pid + " K against " + PR.hold.onoff + " K for on/off. The PID figure is optimistic, because the DHT22 is only accurate to about ±0.5 °C [@dht22] and the model ignores air layering inside the box.");
fig("simstep", "p_step.png", "Simulation: chamber air temperature for PID and on/off control over setpoint steps", 13.5);
tab("simctrl", "Simulated control performance (assumed parameters)", ["Step", "Controller", "Rise to 90 % (min)", "Overshoot (K)", "Settling to ±0.5 K (min)", "RMS in last 10 min (K)"],
  [["27 to 35 °C", 0], ["35 to 40 °C", 1], ["40 to 45 °C", 2]].flatMap(([lab, i]) => [
    [lab, "PID", ...PR.step.pid[i].map(f2)],
    [lab, "On/off", f2(PR.step.onoff[i][0]), f2(PR.step.onoff[i][1]), "not settled", f2(PR.step.onoff[i][3])]]),
  [1.4, 1.1, 1.4, 1.2, 1.7, 1.6], { size: 19, align: "center" });
p("Because our parameters are estimates, we also ran the same gains on boxes that were faster, slower, leakier and better insulated than assumed (@fig:robust). A leakier box removed overshoot entirely. A box with both heat capacity and thermal resistance doubled overshot by " + PR.robust["800_5.0"].over + " K and took " + PR.robust["800_5.0"].settle + " minutes to settle, because the integral term built up during the long rise. So the simulation gains are only a starting point, and we will re-tune them from a measured step on the finished box.");
fig("robust", "p_robust.png", "Simulation: overshoot and settling time when the real heat capacity C and thermal resistance Rth differ from the tuned values", 12.5);
fig("phstep", "ph_step.png", "Measured air and cell temperature during setpoint steps (to be added after the V1 bench test)", 13.0);
h1("6.2 Discharge at 25 °C and 40 °C");
p("@fig:simdis shows the ghost curve, the model's prediction of a full discharge through the 10 ohm load. With the assumed parameters it delivers " + dc["25C"].mAh + " mAh at 25 °C in " + dc["25C"].hours + " hours and " + dc["40C"].mAh + " mAh at 40 °C. That difference comes straight from the assumed capacity coefficient and the lower resistance at 40 °C, so it describes the model, not the cell. The comparison that matters is the measured curve in @fig:phdis.");
fig("simdis", "sim_discharge.png", "Simulation: ghost curve discharge predictions at 25 °C and 40 °C through a 10 ohm load", 12.5);
fig("phdis", "ph_discharge.png", "Measured terminal voltage against discharged capacity at about 25 °C and about 40 °C (to be added after the V1 bench test)", 13.0);
h1("6.3 Internal resistance from the load step");
p("@fig:irbias shows how well the load-step method of @eq:ir can work with our ADC. With a 30 s RC time constant, sampling the first reading 100 ms or even 1 s after switch-on adds a bias below 1 mΩ, so timing is not the problem. Noise is. One pulse with 3 mV of voltage noise gives a spread of " + PR.ir["3mV"].sigma_mohm + " mΩ, almost the whole " + PR.ir.dR_25_40_mohm + " mΩ change the model expects between 25 °C and 40 °C. Resolving that change needs about " + PR.ir.pulses_3mV + " averaged pulses at 3 mV of noise and about " + PR.ir.pulses_8mV + " at 8 mV, so we will average repeated pulses and report the spread with every value.");
fig("irbias", "p_ir_bias.png", "Simulation: resistance estimated from the voltage step against the delay of the first sample, with ±1 sigma bands for three noise levels (true R0 = 45 mΩ)", 12.5);
tab("ir", "Internal resistance: model values and measurements", ["Chamber temperature", "Model R_{0} (mΩ)", "Measured DC resistance (mΩ)"], [
  ["25 °C", String(S.ir_model["25C"]), "Pending"], ["30 °C", String(S.ir_model["30C"]), "Pending"],
  ["35 °C", String(S.ir_model["35C"]), "Pending"], ["40 °C", String(S.ir_model["40C"]), "Pending"],
], [2.4, 2.4, 3.2], { size: 20, align: "center" });
h1("6.4 Ghost curve and anomaly detection");
p("@fig:simanom shows the residual rule on one synthetic run: the model was fed noise of 6 mV and a 60 mΩ contact fault after two hours, the kind a loose holder spring produces, and the alert fired " + S.anomaly.alert_delay_s + " s later. A Monte Carlo study of 200 runs per case gives a fuller picture. At 6 mV of noise, a 60 mΩ fault was caught within two minutes in " + Math.round(PR.anomaly.Pd[1][3] * 100) + " % of runs and a 100 mΩ fault in all of them, while a 40 mΩ fault was caught in only " + Math.round(PR.anomaly.Pd[1][2] * 100) + " %. False alarms over a fault-free hour stayed at or below 1 % of runs.");
fig("simanom", "sim_anomaly.png", "Simulation: ghost curve, synthetic measurement with an injected contact fault, and the residual alert", 13.5);
h1("6.5 Climate replay");
p("@fig:replaytrace replays the Delhi day at four times speed, so 24 hours last 6 hours in the chamber. The chamber followed the safe setpoint with an RMS error of " + PR.replay.delhi["4"][0] + " K; the afternoon above 45 °C is clipped on purpose. @fig:replayk sweeps the compression factor. The error grows almost in proportion to the compression, and at one day per hour it reaches " + PR.replay.delhi["24"][0] + " K for Delhi and " + PR.replay.blr["24"][0] + " K for Bengaluru, which means the cell would live through a different day from the one we meant to replay. Keeping the error under 1 K limits the compression to about 4 for Delhi and 3 for Bengaluru.");
fig("replaytrace", "p_replay_trace.png", "Simulation: replay of Delhi, 28 May 2024, at four-fold time compression", 12.5);
fig("replayk", "p_replay_k.png", "Simulation: RMS tracking error against time compression for both cities, with a simple first-order lag estimate", 12.5);
h1("6.6 Thermal fingerprint");
p("The obvious way to read the fingerprint, fitting one exponential to the cell temperature after the setpoint step, turned out to be wrong. The air itself takes several minutes to warm, so the cell sees a slow input, and the naive fit returned " + PR.fingerprint.naive_mean + " minutes for a true time constant of 8 minutes. Using the logged air temperature as the input, as in @eq:fp, recovered " + PR.fingerprint.aware_mean + " ± " + PR.fingerprint.aware_std + " minutes (@fig:fp). The firmware therefore logs air and cell temperature together for every fingerprint run.");
fig("fp", "p_fingerprint.png", "Simulation: air and cell response to a 5 K step (left) and the time constant estimated by a naive step fit and by the input-aware method over 150 trials (right)", 12.5);
h1("6.7 Hardware cutoff, prototype and dashboard");
p("The cutoff test is run with no cell inside: a heat gun warms the KSD301 while we log its temperature and watch the heater current. It passes if the heater opens at about 60 °C and recloses only after cooling We will repeat it three times and report the trip temperature and the time to reclose.");
fig("phcut", "ph_cutoff.png", "Heater current and thermostat temperature during the cutoff test (to be added after the V1 bench test)", 13.0);
fig("phphoto", "ph_photo.png", "The assembled V1 chamber (photograph to be added)", 13.0);
fig("phdash", "ph_dashboard.png", "Node-RED dashboard during a test run (screenshot to be added)", 13.0);
h1("6.8 Discussion and limitations");
p("Even before the hardware data come in, the simulations taught us three things. The heater sets the speed and the ceiling of the chamber, so test plans must allow long soak times. Replay works only if the compression respects the chamber's time constant. And the two cheap health indicators need care: load-step resistance needs many averaged pulses, and the thermal fingerprint must use the measured air temperature.");
ul("All results in this chapter are simulated with assumed parameters; measured values may differ substantially.",
  "The ice store cannot cool much below about 20 °C, so cold-weather tests are not possible.",
  "Current is computed from voltage and a fixed resistance, and the ESP32 ADC limits voltage resolution to a few millivolts [@adccal].",
  "The DHT22 has limited accuracy, humidity is only measured in V1, and the MQ-135 and FSR-402 can only report changes from a baseline.",
  "Weather profiles are reanalysis grid values, not city station readings, and the cell model is first order only.");

// =====================================================================================
ch(7, "Conclusion and Future Scope");
h1("7.1 Conclusion");
p("We set out to make temperature-aware battery testing affordable for a student laboratory. The design reuses the sensors of our earlier sentinel prototype inside an insulated chamber with a duty-limited heater, an ice-store cooling path, an ESP32 PID controller, an MQTT dashboard and a three-layer safety chain, for about Rs 500 of new parts. In simulation with assumed parameters, PID held 40 °C with an RMS error of " + PR.hold.pid + " K against " + PR.hold.onoff + " K for on/off control, a real Delhi heatwave day was replayed at four times speed within " + PR.replay.delhi["4"][0] + " K, and the ghost curve caught a 60 mΩ contact fault in most runs at 6 mV of noise. The same models showed where the cheap approach breaks: single load-step resistance readings are swamped by ADC noise, a slower box punishes fixed controller gains, and a naive thermal fingerprint is biased by a factor of two. These are design results, not measurements; the V1 tests in Chapter 6 will decide how much of them holds on hardware.");
p("The contribution is the combination of a controlled climate, in-chamber health sensing, replay of any recorded day and a live ghost curve, together with a clear account of the limits of each measurement. The companion technical paper presents the same work in IEEE format, and is due for submission on 6 November 2026.");
h1("7.2 Future scope");
tab("future", "Planned work from V1 to the final system", ["Area", "V1 (this week)", "Final system (December 2026)"], [
  ["Enclosure", "Thermocol box, single heater, ice store", "Thicker XPS walls, acrylic window, drip tray, cable gland"],
  ["Temperature control", "PID heating, fan-valve cooling", "Tuned PID with measured model, profile engine, full climate replay"],
  ["Humidity", "Measured only", "Sponge and fan to raise, silica and fan to lower, dew point guard"],
  ["Cell measurement", "Fixed 10 ohm load, V/R current", "INA226 current sensing, op-amp constant-current load, pulse tests"],
  ["Charging", "None", "TP4056 with temperature gating between 15 °C and 45 °C, always attended"],
  ["Model", "1RC with assumed parameters", "Fitted 1RC or 2RC, held-out validation, live residual on dashboard"],
  ["IoT", "Live charts, setpoint, one alert", "Profile upload, InfluxDB and Grafana history, Telegram alerts, SD backup"],
  ["Safety", "Software limits, KSD301, fuse", "Thermal fuse, second thermostat on the cell holder, documented trip tests"],
], [1.6, 3.0, 3.8], { size: 19 });
p("Beyond the semester we see four directions. A stacked Peltier or water-cooled stage could reach sub-zero temperatures, which needs dry air to prevent condensation. Several cell bays would allow side-by-side ageing studies. Current profiles taken from Indian two-wheeler drive cycles could be played into the load while the chamber replays the weather of the same day. Finally, a printed circuit board version could serve small EV service shops that need a quick, temperature-aware health check for used cells.");

// =====================================================================================
B.push({ t: "unnumbered", title: "References" });
B.push({ t: "refs" });

B.push({ t: "unnumbered", title: "Appendices" });
h1("Appendix A: Work Diary");
p("The diary below lists our weekly plan and what we learned at each stage. The last column is left for the guide to initial at each weekly review.");
tab("diary", "Weekly work diary", ["Week and dates", "Planned work", "What we learned", "Guide initials"], [
  ["Week 1 (12 to 16 Oct 2026)", "Reviewed the earlier sentinel prototype and chose the chamber direction; literature search", "The sentinel could only watch a cell. A chamber lets us set the conditions the cell lives in.", ""],
  ["Week 2 (19 to 23 Oct 2026)", "Parts list, purchase of DHT22, MOSFETs, resistors, KSD301, box; sensor bench tests", "A DHT11 is cheaper, but its accuracy is too coarse for a 0.5 °C hold, so we kept the DHT22.", ""],
  ["Week 3 (26 to 30 Oct 2026)", "Heater branch and cutoff test (no cell); enclosure and fans; open-loop steps", "At full 12 V the heater would take 14.4 W, over its 10 W rating, so we capped PWM at 60 %.", ""],
  ["Week 4 (2 to 4 Nov 2026)", "PID tuning, dashboard, first discharge runs, ghost curve overlay; V1 demonstration", "One load-step pulse is too noisy at our ADC resolution; about 15 averaged pulses are needed.", ""],
  ["Week 5 (5 to 6 Nov 2026)", "Technical paper drafting and submission", "Two published battery chambers already exist, so we narrowed our novelty claim to replay, the twin and the limits study.", ""],
  ["Week 6 onwards (9 Nov to Dec 2026)", "Humidity control, INA226 and constant-current load, climate replay, fitting", "Replay faster than about 4 times real time no longer tracks the recorded day.", ""],
], [1.7, 3.0, 1.9, 1.8], { size: 19 });
h1("Appendix B: Plagiarism Report");
p("The Turnitin similarity report is attached separately with this submission, as the university requires it to be generated on the final file.");
h1("Appendix C: Review Paper Draft");
p("The IEEE format technical paper written from this project, \"A Low-Cost IoT Climate Chamber for Temperature-Aware Lithium-Ion Cell Testing with Weather Replay and a Thevenin Ghost-Curve Twin\", is submitted as a separate file (Battery_Test_Chamber_IEEE_Paper.pdf). Proof of submission will be added once it is sent.");

module.exports = B;
