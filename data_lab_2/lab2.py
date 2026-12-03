"""Plot Z <- S11 measurements (dB magnitude, phase, linear magnitude) of J1..J15.

Usage:
    python plot_components.py [folder_with_csv_files]

The component number (J1..J15) is taken from the file name, or else from a
parent folder name. The quantity (dB / phase / linmag) is taken from the column
header, the file's metadata lines, or else the file name.
"""
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# ---------------- EDIT THIS: which component is what ----------------
CAPACITORS = ["J1", "J2", "J3", "J4", "J5", "J6", "J7"]          # e.g. ["J1", "J2", "J3"]
INDUCTORS = ["J9", "J10", "J11", "J12", "J14", "J15"]           # e.g. ["J4", "J5"]
RESISTORS = ["J8"]           # e.g. ["J6", "J7"]
PARALLEL_CAPS = ["J13"]  # three capacitors in parallel, plotted on its own
# --------------------------------------------------------------------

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


def detect_quantity(text):
    """Return 'db', 'phase', 'linmag' or None for a piece of header text."""
    t = text.lower()
    if re.search(r"phase|phi(?![a-z])|deg|°|(?<![a-z])ang", t):
        return "phase"
    if re.search(r"lin[ _\-]?mag|ohm|ω|Ω", t):
        return "linmag"
    if re.search(r"(?<![a-z])db(?![a-z])|db[ _\-]?mag|dbmag", t):
        return "db"
    return None


def frequency_scale(text):
    """Factor to convert the frequency column to Hz."""
    t = text.lower()
    for unit, factor in (("ghz", 1e9), ("mhz", 1e6), ("khz", 1e3)):
        if unit in t:
            return factor
    return 1.0


def read_csv(path):
    """Yield (quantity, frequency_Hz, values) for every trace in a file."""
    raw = path.read_bytes()
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        content = raw.decode("latin-1")
    lines = [line for line in content.splitlines() if line.strip()]
    if not lines:
        return
    sep = detect_separator(lines)

    context, rows = [], []

    def flush():
        if len(rows) < 2:
            return
        width = min(len(r) for r in rows)
        data = np.array([r[:width] for r in rows])
        # Column header: last text line with at least as many fields as the data
        header = next((h for h in reversed(context) if len(h) >= width), None)
        x_text = header[0] if header else ""
        x_text += " " + " ".join(" ".join(h) for h in context
                                 if h and h[0].lower().startswith("x"))
        scale = frequency_scale(x_text)
        for col in range(1, width):
            quantity = detect_quantity(header[col]) if header else None
            if quantity is None and width == 2:
                # Look at metadata lines such as "y-Unit;dB", then the file name
                for h in reversed(context):
                    quantity = detect_quantity(" ".join(h))
                    if quantity:
                        break
                quantity = quantity or detect_quantity(path.stem)
            if quantity is None:
                name = header[col] if header else f"column {col + 1}"
                print(f"  WARNING: {path.name}: unknown quantity '{name}', skipped")
                continue
            yield quantity, data[:, 0] * scale, data[:, col]

    for line in lines:
        fields = split_line(line, sep)
        try:
            if len(fields) < 2:
                raise ValueError
            numbers = [to_float(f) for f in fields]
        except ValueError:
            if rows:  # a new block of metadata starts
                yield from flush()
                context, rows = [], []
            context.append(fields)
            continue
        rows.append(numbers)
    yield from flush()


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
        for quantity, freq, values in read_csv(path):
            traces = components.setdefault(name, {})
            if quantity in traces:
                print(f"  WARNING: {name} has more than one '{quantity}' trace, "
                      f"using the one from {path.name}")
            traces[quantity] = (freq, values)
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
            ax.plot(freq[positive], values[positive], label=name,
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