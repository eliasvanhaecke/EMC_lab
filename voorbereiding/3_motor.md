# Voorbereiding labo motor filters

## 1. Baseline

## 2. Filter
Welk onderdeel van spectrum dropt:
DM of CM?
![caps en choke](./pictures/3_caps_choke.png)


## 3. Shield
1. Open shield
   - How it works: The shield is left unconnected at one or both ends.
   - EMI performance: Poor for high-frequency noise, and it can act as a floating conductor or antenna if not carefully managed.
   - Best fit: Rare or specialized cases where a manufacturer explicitly forbids grounding one end to avoid ground loops at low frequencies generally avoided for strong EMI/RFI protection.
2. Pigtail termination
   - How it works: The shield (or braid/drain wire) is gathered or twisted into a single wire/strand and landed on a pin, stud, or terminal.
   - EMI performance: Works reasonably well at very low frequencies, but degrades sharply at high frequencies because a narrow, twisted lead adds series inductance and creates gaps.
   - Best fit: Low-frequency signals, tight spaces, prototypes, legacy retrofits, or constrained field repairs where full shield hardware cannot fit.
3. 360° termination
   - How it works: The shield is bonded around its full circumference to a metal backshell, EMC cable gland, or grounded panel/rail right at the entry point.
   - EMI performance: Highest shielding effectiveness and lowest impedance for high-frequency RF noise, fast signal edges, and ESD.
   - Best fit: High-speed data, RF, VFD/motor drives, industrial automation, rail, and noisy environments.
4. Combineer
   Filter en shield samen. Is verbetering additief?



# Metingen

## 1. Unshielded & unfiltered
1. Motor & driver
   Motor uit
   