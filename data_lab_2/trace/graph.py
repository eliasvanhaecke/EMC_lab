import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def load_trace(filepath: str = "J15_dBmag.csv") -> pd.DataFrame:
    """Leest J15_dBmag.csv in en berekent |Z| en frequentie in MHz."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Bestand niet gevonden: {filepath}")

    df = pd.read_csv(filepath, comment="#").dropna(axis=1, how="all")
    freq_col, re_col, im_col = df.columns[:3]

    clean = pd.DataFrame({
        "freq_hz": pd.to_numeric(df[freq_col], errors="coerce"),
        "re_z": pd.to_numeric(df[re_col], errors="coerce"),
        "im_z": pd.to_numeric(df[im_col], errors="coerce"),
    }).dropna()

    clean["freq_mhz"] = clean["freq_hz"] / 1e6
    clean["z_mag"] = np.hypot(clean["re_z"], clean["im_z"])
    return clean


def plot_trace(
    df: pd.DataFrame,
    label: str = "J15",
    use_log_freq: bool = True,
    output_file: str = "J15_impedance_plot.png",
) -> None:
    """Plot Re(Z), Im(Z) en |Z| voor een enkele trace."""
    fig, axes = plt.subplots(3, 1, figsize=(10, 8.5), sharex=True)
    fig.suptitle(f"Impedantieprofiel voor {label} (Z uit S11)", fontsize=13, fontweight="bold")

    panels = [
        ("re_z", "Re(Z) [Ω]", "Reëel deel Re(Z)"),
        ("im_z", "Im(Z) [Ω]", "Imaginair deel Im(Z)"),
        ("z_mag", "|Z| [Ω]", "Magnitude |Z|"),
    ]

    for ax, (col, ylabel, title) in zip(axes, panels):
        ax.plot(df["freq_mhz"], df[col], label=label, linewidth=1.4, color="#1f77b4")
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left", fontsize=11)
        ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)

        if use_log_freq:
            ax.set_xscale("log")

    axes[-1].set_xlabel("Frequentie [MHz]")
    axes[0].legend(loc="upper left")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_file, dpi=300)
    print(f"Grafiek opgeslagen als: {output_file}")
    plt.show()


if __name__ == "__main__":
    j15_df = load_trace("J15_dBmag.csv")
    plot_trace(j15_df, label="J15", use_log_freq=True)