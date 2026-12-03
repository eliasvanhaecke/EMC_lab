import glob
import os
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def natural_sort_key(filepath: str) -> int:
    """Sorteert bestandsnamen zoals J1_..., J2_..., J13_... op getal."""
    match = re.search(r"J(\d+)", os.path.basename(filepath), re.IGNORECASE)
    return int(match.group(1)) if match else 0


def load_impedance_files(pattern: str = "*_dBmag.csv") -> dict[str, pd.DataFrame]:
    """Leest alle overeenkomende CSV-bestanden in en berekent |Z| en fase."""
    files = sorted(glob.glob(pattern), key=natural_sort_key)
    if not files:
        raise FileNotFoundError(f"Geen bestanden gevonden met patroon: {pattern}")

    datasets: dict[str, pd.DataFrame] = {}
    for filepath in files:
        df = pd.read_csv(filepath, comment="#").dropna(axis=1, how="all")
        freq_col, re_col, im_col = df.columns[:3]

        clean_df = pd.DataFrame({
            "freq_hz": pd.to_numeric(df[freq_col], errors="coerce"),
            "re_z": pd.to_numeric(df[re_col], errors="coerce"),
            "im_z": pd.to_numeric(df[im_col], errors="coerce"),
        }).dropna()

        clean_df["z_mag"] = np.hypot(clean_df["re_z"], clean_df["im_z"])
        clean_df["freq_mhz"] = clean_df["freq_hz"] / 1e6

        label = os.path.basename(filepath).split("_")[0]
        datasets[label] = clean_df

    return datasets


def plot_all_traces(
    datasets: dict[str, pd.DataFrame],
    use_log_freq: bool = True,
    use_symlog_y: bool = True,
    output_file: str | None = "impedance_overview.png",
) -> None:
    """Maakt een overzichtsplots met Re(Z), Im(Z) en |Z| voor alle metingen."""
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    fig.suptitle("Impedantie-overzicht (Z uit S11) over frequentie", fontsize=14, fontweight="bold")

    metrics = [
        ("re_z", "Re(Z) [Ω]", "Reëel deel Re(Z)"),
        ("im_z", "Im(Z) [Ω]", "Imaginair deel Im(Z)"),
        ("z_mag", "|Z| [Ω]", "Magnitude |Z|"),
    ]

    for ax, (col, ylabel, title) in zip(axes, metrics):
        for label, df in datasets.items():
            ax.plot(df["freq_mhz"], df[col], label=label, linewidth=1.2, alpha=0.9)

        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left", fontsize=11)
        ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)

        if use_log_freq:
            ax.set_xscale("log")

        # Symlog helpt wanneer één curve (zoals J6) grote uitschieters heeft
        if use_symlog_y:
            if col == "z_mag":
                ax.set_yscale("log")
            else:
                ax.set_yscale("symlog", linthresh=10.0)

    axes[-1].set_xlabel("Frequentie [MHz]")
    axes[0].legend(title="Meting", bbox_to_anchor=(1.01, 1), loc="upper left", borderaxespad=0.0)

    plt.tight_layout(rect=[0, 0, 0.9, 0.96])

    if output_file:
        plt.savefig(output_file, dpi=300)
        print(f"Plot opgeslagen als: {output_file}")

    plt.show()


if __name__ == "__main__":
    data = load_impedance_files("*_dBmag.csv")
    plot_all_traces(
        data,
        use_log_freq=True,
        use_symlog_y=True,
        output_file="impedance_overview.png",
    )