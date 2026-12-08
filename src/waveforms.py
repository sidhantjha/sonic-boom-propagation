"""Read the original LM1021 workshop input files without changing their grids."""

from pathlib import Path
import re

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RAW_DATA = ROOT / "data" / "raw"
REALISTIC_COLUMNS = (
    ("Altitude", "m"), ("Temperature", "K"), ("X-Wind", "m/s"),
    ("Y-Wind", "m/s"), ("RH", "%"), ("Pressure", "Pa"),
)
STANDARD_COLUMNS = {
    "TEMPERATURE and PRESSURE PROFILE": (
        ("Altitude", "m"), ("Temperature", "K"), ("Pressure", "Pa"),
    ),
    "RELATIVE HUMIDITY PROFILE": (("Altitude", "m"), ("RH", "%")),
}


def _lines(path):
    path = ROOT / path
    return [(number, line.strip()) for number, line in
            enumerate(path.read_text(encoding="ascii").splitlines(), 1) if line.strip()]


def _numeric_row(path, number, line, count):
    fields = line.split()
    if len(fields) != count:
        raise ValueError(f"{path.name}:{number}: expected {count} columns, got {len(fields)}")
    try:
        return [float(field) for field in fields]
    except ValueError as error:
        raise ValueError(f"{path.name}:{number}: invalid numeric row {line!r}") from error


def load_pressure_signatures(path=RAW_DATA / "lm1021_dpp.plt"):
    """Return a roll-to-array mapping and the documented benchmark metadata."""
    path = Path(path)
    lines = _lines(path)
    if len(lines) < 3 or [line for _, line in lines[:2]] != [
        'title="Near-field waveform Tecplot file"', 'variables="x","dp/p"'
    ]:
        raise ValueError(f"{path.name}: unexpected Tecplot header")

    signature_rows = {}
    angle = None
    for number, line in lines[2:]:
        zone = re.fullmatch(r'zone t="Azimuth=\s*([+-]?\d+(?:\.\d+)?)"', line)
        if zone:
            angle = float(zone[1])
            if angle in signature_rows:
                raise ValueError(f"{path.name}:{number}: duplicate roll angle {angle:g}")
            signature_rows[angle] = []
        elif angle is None:
            raise ValueError(f"{path.name}:{number}: expected an azimuth zone")
        else:
            signature_rows[angle].append(_numeric_row(path, number, line, 2))
    for angle, rows in signature_rows.items():
        if not rows:
            raise ValueError(f"{path.name}: empty roll zone {angle:g} degrees")

    metadata = {
        "aircraft": "Lockheed Martin LM1021",
        "mach": 1.6,
        "cruise_altitude_m": 16764,
        "starting_distance_m": 222.59,
        "r_over_l": 3.1299,
        "ground_reflection_factor": 1.9,
        "undertrack_roll_deg": 0,
        "columns": (("X", "m"), ("dp/p", "dimensionless")),
    }
    return {angle: np.array(rows) for angle, rows in signature_rows.items()}, metadata


def select_signature(signatures, roll_deg):
    """Return the original two-column array for an exact roll angle in degrees."""
    if roll_deg not in signatures:
        raise ValueError(f"No signature at roll {roll_deg:g} degrees")
    return signatures[roll_deg]


def _atmosphere_table(path, lines, columns):
    expected_header = " ".join(f"{name} ({unit})" for name, unit in columns)
    if not lines or " ".join(lines[0][1].split()) != expected_header:
        raise ValueError(f"{path.name}: expected header {expected_header!r}")
    if len(lines) < 2:
        raise ValueError(f"{path.name}: empty table for {expected_header}")
    rows = [_numeric_row(path, number, line, len(columns)) for number, line in lines[1:]]
    return {"columns": columns, "values": np.array(rows)}


def load_atmosphere(path):
    """Return named tables and the source's wind convention."""
    path = Path(path)
    lines = _lines(path)
    if lines and lines[0][1] == "NO WINDS":
        sections = [[]]
        for number, line in lines[1:]:
            if re.fullmatch(r"-{4,}", line):
                sections.append([])
            else:
                sections[-1].append((number, line))
        headings = [section[0][1] if section else "" for section in sections[1:]]
        if sections[0] or headings != list(STANDARD_COLUMNS):
            raise ValueError(f"{path.name}: unexpected standard atmosphere sections {headings}")
        tables = {
            heading: _atmosphere_table(path, section[1:], STANDARD_COLUMNS[heading])
            for heading, section in zip(headings, sections[1:])
        }
        return {"tables": tables, "wind": "NO WINDS"}

    table = _atmosphere_table(path, lines, REALISTIC_COLUMNS)
    return {"tables": {"Atmospheric profile": table}, "wind": "Toward East and North"}
