"""Validate the Phase 0 environment, archived NASA data, and diagnostic plots."""

from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
FIGURES = ROOT / "results" / "figures"
PROFILE_NAMES = ("atmospheric_profile_1.txt", "atmospheric_profile_2.txt", "standard_atmo.txt")
SOURCE_NAMES = ("README", "lm1021_dpp.plt", *PROFILE_NAMES)
PLOT_ROLLS = (-30, 0, 30)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_environment():
    require(sys.version_info[:2] == (3, 11), f"Expected Python 3.11, found {sys.version.split()[0]}")
    print(f"  Python {sys.version.split()[0]} from {sys.prefix}")


def check_imports():
    versions = []
    for name in ("numpy", "scipy", "matplotlib"):
        module = import_module(name)
        versions.append(f"{name} {module.__version__}")
    print("  " + ", ".join(versions))


def check_directories():
    paths = ("data", "data/raw", "docs", "results", "results/figures", "results/tables",
             "src", "studies")
    missing = [path for path in paths if not (ROOT / path).is_dir()]
    require(not missing, f"Missing directories: {', '.join(missing)}")


def check_sources():
    missing = [name for name in SOURCE_NAMES if not (RAW / name).is_file()]
    require(not missing, f"Missing in data/raw: {', '.join(missing)}")


def check_integrity():
    manifest = json.loads((ROOT / "data" / "sources.json").read_text(encoding="utf-8"))
    require(set(manifest["files"]) == set(SOURCE_NAMES), "Manifest file list differs from required sources")
    for name, expected in manifest["files"].items():
        contents = (RAW / name).read_bytes()
        digest = sha256(contents).hexdigest()
        require(len(contents) == expected["bytes"] and digest == expected["sha256"],
                f"{name}: found {len(contents)} bytes and SHA-256 {digest}; "
                f"expected {expected['bytes']} bytes and {expected['sha256']}")
    print(f"  {len(SOURCE_NAMES)} sizes and SHA-256 digests match the archive manifest")


def check_rolls(signatures, waveforms):
    expected = set(range(-90, 91, 10))
    require(set(signatures) == expected,
            f"Missing rolls {sorted(expected - signatures.keys())}; "
            f"unexpected rolls {sorted(signatures.keys() - expected)}")
    for angle in PLOT_ROLLS:
        waveforms.select_signature(signatures, angle)
    print("  19 rolls, -90 to +90 degrees by 10; -30, 0 and +30 available")


def check_finite(signatures, profiles):
    import numpy as np

    for angle, values in signatures.items():
        require(np.isfinite(values).all(), f"Roll {angle:+g}: nonfinite X or dp/p")
    for name, profile in profiles.items():
        for heading, table in profile["tables"].items():
            require(np.isfinite(table["values"]).all(), f"{name}, {heading}: nonfinite value")


def check_grid(signatures):
    import numpy as np

    smallest = float("inf")
    largest = 0
    nonuniform = []
    for angle, values in signatures.items():
        x = values[:, 0]
        spacing = np.diff(x)
        require(spacing.size > 0, f"Roll {angle:+g}: fewer than two samples")
        require(np.unique(x).size == x.size, f"Roll {angle:+g}: duplicate X coordinates")
        require((spacing > 0).all(), f"Roll {angle:+g}: X is not strictly increasing")
        smallest = min(smallest, spacing.min())
        largest = max(largest, spacing.max())
        if not np.allclose(spacing, spacing[0]):
            nonuniform.append(angle)
    print(f"  X increases without duplicates. Spacing across zones: {smallest:.8g} to {largest:.8g} m")
    if nonuniform:
        print(f"  WARNING: {len(nonuniform)} zones have nonuniform spacing; original X retained")


def report_pressure(signatures):
    print("  Roll (deg)  Samples          X range (m)              dp/p range")
    for angle, values in sorted(signatures.items()):
        x, pressure = values.T
        require(pressure.min() < 0 < pressure.max(), f"Roll {angle:+g}: expected both pressure signs")
        print(f"  {angle:+10g}  {len(x):7d}  {x.min():12.7f} to {x.max():12.7f}"
              f"  {pressure.min():+.6f} to {pressure.max():+.6f}")
    print(f"  Total: {sum(map(len, signatures.values()))} two-column samples")


def load_profiles(waveforms):
    profiles = {name: waveforms.load_atmosphere(RAW / name) for name in PROFILE_NAMES}
    for name, profile in profiles.items():
        expected = "NO WINDS" if name == "standard_atmo.txt" else "Toward East and North"
        require(profile["wind"] == expected, f"{name}: unexpected atmospheric file layout")
    return profiles


def check_profiles(profiles, cruise_altitude):
    import numpy as np

    for name, profile in profiles.items():
        for heading, table in profile["tables"].items():
            columns = table["columns"]
            values = table["values"]
            altitude = values[:, 0]
            label = f"{name}, {heading}"
            require(len(altitude) >= 2 and (np.diff(altitude) > 0).all(),
                    f"{label}: altitude must be strictly increasing without duplicates")
            require(altitude[0] <= cruise_altitude <= altitude[-1],
                    f"{label}: altitude does not cover {cruise_altitude} m cruise altitude")
            print(f"  {label}: {len(altitude)} rows, {altitude[0]:g} to {altitude[-1]:g} m")
            print("    " + ", ".join(f"{column} ({unit})" for column, unit in columns))
            for (column, unit), quantity in zip(columns[1:], values.T[1:]):
                if column in ("Temperature", "Pressure"):
                    require((quantity > 0).all(), f"{label}: nonpositive {column.lower()}")
                if column == "Pressure":
                    require((np.diff(quantity) < 0).all(), f"{label}: pressure must decrease with altitude")
                if column == "RH":
                    require(((0 <= quantity) & (quantity <= 100)).all(), f"{label}: RH outside 0–100%")
                print(f"    {column}: {quantity.min():g} to {quantity.max():g} {unit}")


def make_figures(signatures, profiles):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    for filename, title, rolls in (
        ("phase0_undertrack_signature.png", "LM1021 near-field input · Under-track", (0,)),
        ("phase0_roll_signatures.png", "LM1021 near-field inputs by roll angle", PLOT_ROLLS),
    ):
        fig, axis = plt.subplots(figsize=(9, 4.5), layout="constrained")
        for angle, style in zip(rolls, ("-", "-", "--")):
            x, pressure = signatures[angle].T
            axis.plot(x, pressure, linestyle=style, label=f"{angle:+g}°" if angle else "0°")
        axis.axhline(0, color="0.5", lw=0.7)
        axis.set(title=title, xlabel="X (m)", ylabel="dp/p (dimensionless)")
        axis.grid(alpha=0.22)
        if len(rolls) > 1:
            axis.legend(title="Roll")
        save_figure(plt, fig, filename)

    fig, axes = plt.subplots(1, 5, figsize=(15, 5.5), sharey=True, layout="constrained")
    fig.suptitle("LM1021 atmospheric inputs")
    quantities = ("Temperature", "Pressure", "RH", "X-Wind", "Y-Wind")
    for profile, label, color in zip(
        profiles.values(), ("Profile 1", "Profile 2", "Standard (no wind)"), ("C0", "C1", "C2"),
    ):
        for table in profile["tables"].values():
            values = table["values"]
            for (column, unit), quantity in zip(table["columns"][1:], values.T[1:]):
                axis = axes[quantities.index(column)]
                axis.plot(quantity, values[:, 0], ".-", color=color, label=label, lw=1.2)
                axis.set_xlabel(f"{column} ({unit})")
    axes[0].set_ylabel("Altitude (m)")
    axes[0].legend(loc="upper right")
    axes[1].set_xscale("log")
    for axis in axes:
        axis.grid(alpha=0.22)
    save_figure(plt, fig, "phase0_atmospheric_profiles.png")


def save_figure(plt, fig, filename):
    path = FIGURES / filename
    try:
        fig.savefig(path, dpi=200)
        fig.savefig(path.with_suffix(".pdf"))
        pixels = plt.imread(path)
        require(pixels.size > 0 and pixels.min() < pixels.max(), f"{filename}: empty or blank image")
    finally:
        plt.close(fig)
    print(f"  {path.relative_to(ROOT).as_posix()}")


def main():
    results = {}

    def run(number, label, action, needs=()):
        blocked = [item for item in needs if not results[item]]
        try:
            require(not blocked, f"Prerequisite check(s) failed: {blocked}")
            value = action()
        except Exception as error:
            results[number] = False
            print(f"FAIL {number:02d} {label}: {type(error).__name__}: {error}")
            return None
        results[number] = True
        print(f"PASS {number:02d} {label}")
        return value

    run(1, "Conda environment and Python version", check_environment)
    run(2, "Scientific dependency imports", check_imports)
    run(3, "Repository directories", check_directories)
    run(4, "NASA source files", check_sources)
    run(5, "Raw data integrity", check_integrity, (4,))
    waveforms = run(13, "Project module import", lambda: import_module("src.waveforms"))
    pressure = run(6, "Near-field pressure parsing", lambda: waveforms.load_pressure_signatures(), (4, 13))
    signatures, metadata = pressure if pressure is not None else (None, None)
    run(7, "Roll-angle coverage", lambda: check_rolls(signatures, waveforms), (6,))
    profiles = run(11, "Atmospheric profile parsing", lambda: load_profiles(waveforms), (4, 13))
    run(8, "Finite numerical values", lambda: check_finite(signatures, profiles), (6, 11))
    run(9, "Coordinate ordering, duplicates and spacing", lambda: check_grid(signatures), (6,))
    run(10, "Pressure extrema and sample counts", lambda: report_pressure(signatures), (6,))
    run(12, "Atmospheric columns, units, coverage and consistency",
        lambda: check_profiles(profiles, metadata["cruise_altitude_m"]), (6, 8, 11))
    run(14, "Diagnostic figure generation", lambda: make_figures(signatures, profiles),
        (2, 3, 5, 7, 8, 9, 10, 12))
    print(f"Phase 0 validation: {sum(results.values())}/{len(results)} passed")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
