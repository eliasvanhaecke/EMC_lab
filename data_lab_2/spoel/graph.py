import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def load_j8_data(filepath: str = "J8_dBmag.csv") -> pd.DataFrame:
    """Leest J8_dBmag.csv in en berekent de impedantiemagnitude |Z|."""
    df = pd.read_csv(filepath, comment="#").dropna(axis=1, how="all")
    freq_col, re_col, im_col = df.columns[:3]

    clean_df = pd.DataFrame({
        "freq_hz": pd.to_numeric(df[freq_col], errors="coerce"),
        "re_z": pd.to_numeric(df[re_col], errors="coerce"),
        "im_z": pd.to_numeric(df[im_col], errors="coerce"),
    }).dropna()

    clean_df["freq_mhz"] = clean_df["freq_hz"] / 1e6
    clean_df["z_mag"] = np.hypot(clean_df["re_z"], clean_df["im_z"])
    return clean_df


def plot_j8(
    df: pd.DataFrame,
    label: str = "J8",
    use_log_freq: bool = True,
    output_file: str | None = "J8_impedance_plot.png",
) -> None:
    """Plot Re(Z), Im(Z) en |Z| voor J8 over frequentie."""
    fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
    fig.suptitle(f"Impedantieprofiel voor {label} (Z uit S11)", fontsize=14, fontweight="bold")

    panels = [
        ("re_z", "Re(Z) [Ω]", "Reëel deel Re(Z)"),
        ("im_z", "Im(Z) [Ω]", "Imaginair deel Im(Z)"),
        ("z_mag", "|Z| [Ω]", "Magnitude |Z|"),
    ]

    for ax, (col, ylabel, title) in zip(axes, panels):
        ax.plot(df["freq_mhz"], df[col], label=label, linewidth=1.4)
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left", fontsize=11)
        ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)

        if use_log_freq:
            ax.set_xscale("log")

    axes[-1].set_xlabel("Frequentie [MHz]")
    axes[0].legend(loc="upper left")

    plt.tight_layout(rect=[0, 0, 1, 0.96])

    if output_file:
        plt.savefig(output_file, dpi=300)
        print(f"Plot opgeslagen als: {output_file}")

    plt.show()


if __name__ == "__main__":
    if not os.path.exists("J8_dBmag.csv"):
        raise FileNotFoundError("J8_dBmag.csv niet gevonden in de huidige map.")

    j8_df = load_j8_data("J8_dBmag.csv")
    plot_j8(j8_df, label="J8", use_log_freq=True, output_file="J8_impedance_plot.png")