import os
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

TARGET_FILES = [
    "J9_dBmag.csv",
    "J10_dBmag.csv",
    "J11_dBmag.csv",
    "J12_dBmag.csv",
    "J14_dBmag.csv",
]


def j_number(filepath: str) -> int:
    match = re.search(r"J(\d+)", os.path.basename(filepath), re.IGNORECASE)
    return int(match.group(1)) if match else 0


def load_selected_files(filepaths: list[str]) -> dict[str, pd.DataFrame]:
    """Leest de opgegeven CSV-bestanden in en berekent |Z| en frequentie in MHz."""
    ordered_files = sorted(filepaths, key=j_number)
    datasets: dict[str, pd.DataFrame] = {}

    for path in ordered_files:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Bestand niet gevonden: {path}")

        df = pd.read_csv(path, comment="#").dropna(axis=1, how="all")
        freq_col, re_col, im_col = df.columns[:3]

        clean = pd.DataFrame({
            "freq_hz": pd.to_numeric(df[freq_col], errors="coerce"),
            "re_z": pd.to_numeric(df[re_col], errors="coerce"),
            "im_z": pd.to_numeric(df[im_col], errors="coerce"),
        }).dropna()

        clean["freq_mhz"] = clean["freq_hz"] / 1e6
        clean["z_mag"] = np.hypot(clean["re_z"], clean["im_z"])

        label = os.path.basename(path).split("_")[0]
        datasets[label] = clean

    return datasets


def plot_comparison(
    datasets: dict[str, pd.DataFrame],
    use_log_freq: bool = True,
    use_log_mag: bool = True,
    output_file: str = "J9_to_J14_comparison.png",
) -> None:
    """Plot Re(Z), Im(Z) en |Z| voor J9 t/m J12 en J14."""
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    fig.suptitle("Impedantieprofiel: J9 t/m J12 en J14", fontsize=14, fontweight="bold")

    panels = [
        ("re_z", "Re(Z) [Ω]", "Reëel deel Re(Z)"),
        ("im_z", "Im(Z) [Ω]", "Imaginair deel Im(Z)"),
        ("z_mag", "|Z| [Ω]", "Magnitude |Z|"),
    ]

    for ax, (col, ylabel, title) in zip(axes, panels):
        for label, df in datasets.items():
            ax.plot(df["freq_mhz"], df[col], label=label, linewidth=1.35, alpha=0.9)

        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left", fontsize=11)
        ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)

        if use_log_freq:
            ax.set_xscale("log")
        if col == "z_mag" and use_log_mag:
            ax.set_yscale("log")

    axes[-1].set_xlabel("Frequentie [MHz]")
    axes[0].legend(title="Meting", bbox_to_anchor=(1.01, 1), loc="upper left", borderaxespad=0.0)

    plt.tight_layout(rect=[0, 0, 0.9, 0.96])
    plt.savefig(output_file, dpi=300)
    print(f"Grafiek opgeslagen als: {output_file}")
    plt.show()


if __name__ == "__main__":
    data = load_selected_files(TARGET_FILES)
    plot_comparison(data, use_log_freq=True, use_log_mag=True)