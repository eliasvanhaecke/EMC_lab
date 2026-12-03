"""Plot Z <- S11 measurements (dB magnitude, phase, linear magnitude) of J1..J15.

Usage:
    python plot_components.py [folder_with_csv_files]

Expects one file per trace: Jxx_dBmag.csv, Jxx_phase.csv, Jxx_linmag.csv,
each with the columns freq[Hz], re, im.
"""
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# ---------------- which component is what ----------------
CAPACITORS = ["J1", "J2", "J3", "J4", "J5", "J6", "J7"]
INDUCTORS = ["J8"]
RESISTORS = ["J9", "J10", "J11", "J12", "J14"]
PARALLEL_CAPS = ["J13"]  # three capacitors in parallel, plotted on its own
LABELS = {"J15": "J15 (empty trace loop)"}  # reference, drawn dashed
# ---------------------------------------------------------

DATA_DIR = Path(".")
OUTPUT_DIR = Path("plots")

QUANTITIES = {
    "db": "|Z| (dB)",
    "phase": "Phase (°)",
    "linmag": "|Z| (Ω)",
}


def to_float(text):
    """Convert text to float, accepting a decimal comma."""
    return float(text.strip().strip('"').replace(",", "."))


def split_line(line, sep):
    fields = [f.strip().strip('"') for f in line.split(sep)]
    while fields and fields[-1] == "":  # trailing separator
        fields.pop()
    return fields


def detect_separator(lines):
    for sep in (";", "\t"):
        if sum(sep in line for line in lines) > len(lines) / 2:
            return sep
    return ","


def detect_quantity(filename):
    """Return 'db', 'phase' or 'linmag' based on the file name, else None."""
    t = filename.lower()
    if "phase" in t:
        return "phase"
    if "linmag" in t:
        return "linmag"
    if "dbmag" in t:
        return "db"
    return None


def read_csv(path, quantity):
    """Return (frequency_Hz, values) from a 'freq, re, im' file.

    If the im column is all zero (or absent), the re column already holds the
    trace shown on the analyser. Otherwise re + j*im is the complex impedance
    and the requested quantity is calculated from it.
    """
    content = path.read_bytes().decode("latin-1")
    lines = [line for line in content.splitlines() if line.strip()]
    sep = detect_separator(lines)

    rows = []
    for line in lines:
        fields = split_line(line, sep)
        try:
            numbers = [to_float(f) for f in fields[:3]]
        except ValueError:
            continue  # header or metadata line
        if len(numbers) == 2:
            numbers.append(0.0)
        if len(numbers) == 3:
            rows.append(numbers)
    if not rows:
        return None

    freq, re_part, im_part = np.array(rows).T
    if np.allclose(im_part, 0, rtol=0, atol=1e-12):
        print(f"  {path.name}: im = 0, plotting the re column directly")
        return freq, re_part

    print(f"  {path.name}: complex data, calculating {quantity} from re + j*im")
    z = re_part + 1j * im_part
    with np.errstate(divide="ignore"):
        if quantity == "db":
            return freq, 20 * np.log10(np.abs(z))  # dB relative to 1 ohm
    if quantity == "phase":
        return freq, np.degrees(np.angle(z))
    return freq, np.abs(z)


def component_name(path, root):
    """Find J<number> in the file name, then in the folder names."""
    parts = [path.stem] + list(reversed(path.relative_to(root).parts[:-1]))
    parts.append(root.resolve().name)
    for part in parts:
        match = re.search(r"(?<![A-Za-z])J[ _\-]?0*(\d+)", part, re.IGNORECASE)
        if match:
            return f"J{int(match.group(1))}"
    return None


def load_all(root):
    """Return {component: {quantity: (freq, values)}}."""
    components = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() != ".csv":
            continue
        name = component_name(path, root)
        if name is None:
            print(f"  WARNING: no J number found for {path}, skipped")
            continue
        quantity = detect_quantity(path.stem)
        if quantity is None:
            print(f"  WARNING: {path.name}: no dBmag/phase/linmag in name, skipped")
            continue
        trace = read_csv(path, quantity)
        if trace is None:
            print(f"  WARNING: {path.name}: no data rows found, skipped")
            continue
        traces = components.setdefault(name, {})
        if quantity in traces:
            print(f"  WARNING: {name} has more than one '{quantity}' file, "
                  f"using {path.name}")
        traces[quantity] = trace
    return components


def plot_group(title, names, components, filename):
    names = [n for n in names if n in components]
    if not names:
        print(f"No data for '{title}', no figure made")
        return
    fig, axes = plt.subplots(3, 1, figsize=(10, 11), sharex=True)
    colors = plt.get_cmap("tab20").colors

    for i, name in enumerate(names):
        for ax, quantity in zip(axes, QUANTITIES):
            if quantity not in components[name]:
                continue
            freq, values = components[name][quantity]
            positive = freq > 0  # 0 Hz cannot be shown on a log axis
            ax.plot(freq[positive], values[positive], label=LABELS.get(name, name),
                    linestyle="--" if name in LABELS else "-",
                    color=colors[(2 * i) % 20 + (i // 10) % 2])

    for ax, (quantity, label) in zip(axes, QUANTITIES.items()):
        ax.set_ylabel(label)
        ax.set_xscale("log")
        ax.grid(True, which="both", alpha=0.3)
        if ax.lines:
            ax.legend(loc="best", ncol=2, fontsize=8)
            if quantity == "linmag":
                ax.set_yscale("log")

    axes[-1].set_xlabel("Frequency (Hz)")
    fig.suptitle(f"{title}: Z ← S11")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / filename, dpi=200)


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_DIR
    components = load_all(root)
    if not components:
        sys.exit(f"No usable CSV files found in {root.resolve()}")

    def number(name):
        return int(name[1:])

    print("\nFound:")
    for name in sorted(components, key=number):
        print(f"  {name}: {', '.join(sorted(components[name]))}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    groups = [
        ("Capacitors", CAPACITORS, "capacitors.png"),
        ("Inductors", INDUCTORS, "inductors.png"),
        ("Resistors", RESISTORS, "resistors.png"),
        ("J13 (three capacitors in parallel)", PARALLEL_CAPS, "J13_parallel.png"),
    ]
    assigned = set()
    for title, names, filename in groups:
        if title in ("Capacitors", "Inductors", "Resistors"):
            names = [n for n in names if n not in PARALLEL_CAPS]
        assigned.update(names)
        plot_group(title, names, components, filename)

    rest = sorted(set(components) - assigned, key=number)
    if rest:
        print(f"\nNot assigned to a group yet: {', '.join(rest)}")
        print("Fill in CAPACITORS / INDUCTORS / RESISTORS at the top of the script.")
        plot_group("Unassigned", rest, components, "unassigned.png")

    print(f"\nPlots saved in {OUTPUT_DIR.resolve()}")
    plt.show()


if __name__ == "__main__":
    main()