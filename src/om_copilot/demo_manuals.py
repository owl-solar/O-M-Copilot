"""Two INVENTED inverter manuals for the demo, written as PDFs by plain code.

Nordvolt and Helix do not exist, and nothing here is copied from a real manual. Do not use the text for real
equipment. The two files follow two table layouts design-ingest can read: a ruled fault table (code, name,
measures) and one section per alarm with tables (with a severity). The PDFs are generated at run time, so no
binary file is committed and no PDF library is needed.
"""
from __future__ import annotations

import textwrap
from pathlib import Path

PAGE_W, PAGE_H = 595, 842
NOTICE = "Invented manual for a software demo. The product does not exist."

NORDVOLT_FILE = "Nordvolt NV-125 User Manual (fictional).pdf"
HELIX_FILE = "Helix HC-2500 Alarm Reference (fictional).pdf"
MODELS = {NORDVOLT_FILE: ("nordvolt nv-125", "NV-125", 125), HELIX_FILE: ("helix hc-2500", "HC-2500", 2500)}


class _Page:
    """Drawing operations of one page; y is measured from the top."""

    def __init__(self) -> None:
        self.ops: list[str] = []

    def text(self, x: float, y: float, value: str, size: float = 9, bold: bool = False) -> None:
        safe = value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        self.ops.append(f"BT /F{2 if bold else 1} {size} Tf {x} {PAGE_H - y} Td ({safe}) Tj ET")

    def lines(self, x: float, y: float, value: str, width: int, step: float = 12, **kw) -> float:
        """Wrapped text from ``y`` down; returns the y below it."""
        for line in textwrap.wrap(value, width):
            self.text(x, y, line, **kw)
            y += step
        return y

    def line(self, x0: float, y0: float, x1: float, y1: float) -> None:
        self.ops.append(f"0.5 w {x0} {PAGE_H - y0} m {x1} {PAGE_H - y1} l S")


def _write_pdf(path: Path, pages: list[_Page]) -> None:
    """A minimal PDF 1.4 with the two built-in Helvetica fonts."""
    font = "<< /Type /Font /Subtype /Type1 /BaseFont /{} /Encoding /WinAnsiEncoding >>"
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "", font.format("Helvetica"), font.format("Helvetica-Bold")]
    kids = []
    for page in pages:
        stream = "\n".join(page.ops).encode("cp1252")
        number = len(objects) + 1
        kids.append(f"{number} 0 R")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                       f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {number + 1} 0 R >>")
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream.decode('cp1252')}\nendstream")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n".encode("cp1252")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii")
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode("ascii")
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    path.write_bytes(bytes(out))


def _new_page(pages: list[_Page], head: str | None = None) -> _Page:
    page = _Page()
    if head:  # the alarm reference needs the alarm's name in the running head; text pages stay bare
        page.text(50, 30, head, size=8)
    pages.append(page)
    return page


def _cover(pages: list[_Page], title: str) -> None:
    page = _new_page(pages)
    page.text(50, 200, title, size=18, bold=True)
    page.lines(50, 240, NOTICE + " Do not use this text for real equipment.", 90)


def _text_page(pages: list[_Page], title: str, paragraphs: list[str]) -> None:
    page = _new_page(pages)
    page.text(50, 70, title, size=13, bold=True)
    y = 100.0
    for paragraph in paragraphs:
        y = page.lines(50, y, paragraph, 95) + 10


# ---------------------------------------------------------------- Nordvolt NV-125 (string inverter)
_NORDVOLT_TEXT = [
    ("Safety before any work", [
        ("DANGER: Lethal voltage stays inside the inverter after shutdown. Switch off the AC breaker and both DC "
        "switches, then wait at least 10 minutes before you open the wiring area. Confirm with a meter that no "
        "voltage is present."),
    ]),
    ("Safety on the DC side", [
        ("WARNING: PV strings are live whenever the modules receive light. Never pull a DC connector under load. "
        "Use a clamp meter to confirm that the string current is below 0.5 A before you disconnect."),
    ]),
    ("Disconnecting the inverter for maintenance", [
        ("1. Send the stop command from the display. 2. Open the external AC breaker and lock it. 3. Turn both DC "
        "switches to OFF. 4. Wait 10 minutes for the capacitors to discharge. 5. Check with a meter that there is "
        "no voltage at the AC terminals."),
    ]),
    ("Regular maintenance", [
        ("Every six months: clean the air inlet and outlet, check the fans for noise and check the cable glands. "
        "Every year: check the torque of the AC and DC terminals and inspect the grounding connection."),
    ]),
]

# code, name, measures
_NORDVOLT_CODES = [
    (10, "Grid Overvoltage", ["Wait for the grid to return to normal; the inverter reconnects by itself.",
                              "Measure the AC voltage at the terminals and compare it with the grid code setting.",
                              "If it happens often, ask the grid operator about the voltage at this point."]),
    (11, "Grid Undervoltage", ["Check that the AC breaker is closed.", "Measure the voltage of all three phases.",
                               "Check the AC cable and its terminals for a loose connection."]),
    (13, "Grid Frequency Out Of Range", ["Wait for the frequency to recover.",
                                         "Compare the frequency setting with the local grid code."]),
    (17, "Grid Phase Loss", ["Measure each phase at the AC terminals.", "Check fuses and the AC breaker.",
                             "Tighten loose terminals with the power off."]),
    (21, "PV Input Overvoltage", ["Disconnect the DC switch at once.",
                                  "Check the number of modules per string against the design.",
                                  "Reconnect only when the open circuit voltage is below the limit."]),
    (24, "String Reverse Polarity", ["Wait until the string current is below 0.5 A.",
                                     "Correct the polarity of the affected string."]),
    (28, "String Current Imbalance", ["Check the affected string for shading or soiling.",
                                      "Compare its open circuit voltage with the other strings.",
                                      "Inspect the string connectors and fuses."]),
    (39, "Low Insulation Resistance", ["Check the insulation resistance of each string to ground.",
                                       "Look for damaged cables and wet connectors.",
                                       "Disconnect the string with low resistance and report it."]),
    (43, "Leakage Current Too High", ["Restart the inverter when the weather is dry.",
                                      "Check the grounding of the module frames and the cable insulation."]),
    (51, "Internal Temperature High", ["Check that the air inlet and outlet are not blocked.",
                                       "Check that the fans turn.", "Make sure the inverter is not in direct sun."]),
    (52, "Fan Failure", ["Disconnect the inverter and wait 10 minutes.", "Remove dirt from the fan.",
                         "Replace the fan if it does not turn freely."]),
    (60, "Communication Lost", ["Check the RS485 or network cable to the data logger.",
                                "Check that every inverter has its own address."]),
    (70, "DC Arc Detected", ["Switch off the inverter and do not restart it yet.",
                             "Inspect all DC connectors and cables for burn marks.",
                             "Replace damaged parts before you clear the alarm."]),
    (88, "Surge Protector Fault", ["Check the status window of each surge protective device.",
                                   "Replace a device that shows red."]),
]


def _nordvolt() -> list[_Page]:
    pages: list[_Page] = []
    head = "Nordvolt NV-125 User Manual"
    _cover(pages, head)
    for title, paragraphs in _NORDVOLT_TEXT:
        _text_page(pages, title, paragraphs)

    page, y = None, 0.0
    for code, name, measures in _NORDVOLT_CODES:
        steps = [textwrap.wrap(f"{n}. {m}", 58) for n, m in enumerate(measures, 1)]
        names = textwrap.wrap(name, 24)
        height = max(sum(len(s) for s in steps), len(names)) * 12 + 10
        if page is None or y + height > 760:
            page = _new_page(pages, head)
            page.text(50, 60, "Troubleshooting: fault table", size=12, bold=True)
            for x, title in ((50, "Fault Code"), (125, "Fault Name"), (265, "Corrective Measures")):
                page.text(x, 92, title, bold=True)
            page.line(45, 100, 550, 100)
            y = 100.0
        page.text(50, y + 13, str(code))
        for k, line in enumerate(names):
            page.text(125, y + 13 + k * 12, line)
        for k, line in enumerate(line for step in steps for line in step):
            page.text(265, y + 13 + k * 12, line)
        y += height
        page.line(45, y, 550, y)
    return pages


# ---------------------------------------------------------------- Helix HC-2500 (central inverter)
_HELIX_TEXT = [
    ("Safety rules for the power cabinet", [
        ("DANGER: The cabinet is fed from two sides. Open the AC circuit breaker and the DC disconnectors, ground "
        "both sides and wait 15 minutes before you open any cover."),
    ]),
    ("Safety rules for the cooling system", [
        ("CAUTION: Heat sinks and filters can stay hot after shutdown. Wear gloves and let the unit cool down "
        "before you touch the cooling section."),
    ]),
]

# code, name, severity, [(cause, suggestion)]
_HELIX_ALARMS = [
    (3001, "DC Overvoltage", "Major", [
        ("The array voltage is above the limit.", "Open the DC disconnectors and check the string design."),
        ("The voltage sensor is faulty.", "Compare the reading with a meter and replace the board if they differ."),
    ]),
    (3004, "Insulation Resistance Low", "Major", [
        ("A DC cable is damaged.", "Measure the insulation of each combiner box input and repair the cable."),
        ("Water entered a combiner box.", "Dry the box, check the seals and measure again."),
    ]),
    (3010, "Grid Side Overcurrent", "Critical", [
        ("A short circuit on the AC side.", "Keep the breaker open and test the AC cables and the transformer."),
        ("A power module is damaged.", "Call the service partner before you restart the unit."),
    ]),
    (3015, "Power Module Overtemperature", "Major", [
        ("The air filter is blocked.", "Clean or replace the air filter."),
        ("A cooling fan has stopped.", "Check the fan supply and replace the fan."),
    ]),
    (3022, "Door Interlock Open", "Minor", [
        ("A cabinet door is not closed.", "Close all doors and clear the alarm."),
        ("The door switch is faulty.", "Check the switch and its wiring."),
    ]),
    (3027, "Auxiliary Power Failure", "Major", [
        ("The auxiliary breaker has tripped.", "Check the auxiliary circuit for a fault and close the breaker."),
    ]),
    (3031, "Surge Protector Tripped", "Minor", [
        ("A surge protective device is used up.", "Replace the device that shows red."),
    ]),
    (3040, "Communication With Plant Controller Lost", "Minor", [
        ("The fibre link is broken.", "Check the fibre patch cord and the switch in the cabinet."),
    ]),
    (3052, "Smoke Detected In Cabinet", "Critical", [
        ("Overheated or burning part.", ("Do not open the doors. Follow the site fire plan and isolate the unit "
                                        "from a safe distance.")),
    ]),
]


def _grid(page: _Page, y: float, header: list[str], rows: list[list[str]], widths: list[int]) -> float:
    """A table with all borders; returns the y below it."""
    xs = [50]
    for w in widths:
        xs.append(xs[-1] + w)
    top = y
    page.line(xs[0], y, xs[-1], y)
    for n, row in enumerate([header, *rows]):
        cells = [textwrap.wrap(c, int(w / 5.2)) or [""] for c, w in zip(row, widths, strict=True)]
        for x, cell in zip(xs, cells):
            for k, line in enumerate(cell):
                page.text(x + 4, y + 13 + k * 12, line, bold=n == 0)
        y += max(len(c) for c in cells) * 12 + 8
        page.line(xs[0], y, xs[-1], y)
    for x in xs:
        page.line(x, top, x, y)
    return y


def _helix() -> list[_Page]:
    pages: list[_Page] = []
    _cover(pages, "Helix HC-2500 Alarm Reference")
    for title, paragraphs in _HELIX_TEXT:
        _text_page(pages, title, paragraphs)
    for code, name, severity, causes in _HELIX_ALARMS:
        page = _new_page(pages, f"{code} {name}")
        page.text(50, 62, f"{code} {name}", size=13, bold=True)
        y = _grid(page, 80, ["Alarm ID", "Alarm Name", "Alarm Severity"], [[str(code), name, severity]],
                  [80, 300, 120])
        ids = range(1, len(causes) + 1)
        y = _grid(page, y + 25, ["Cause ID", "Possible Cause"], [[str(i), c] for i, (c, _) in zip(ids, causes)],
                  [80, 420])
        _grid(page, y + 25, ["Cause ID", "Suggestion"], [[str(i), s] for i, (_, s) in zip(ids, causes)], [80, 420])
    return pages


def write_manuals(folder: str | Path) -> list[Path]:
    """Write both invented manuals into ``folder`` and return their paths."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, pages in ((NORDVOLT_FILE, _nordvolt()), (HELIX_FILE, _helix())):
        _write_pdf(folder / name, pages)
        paths.append(folder / name)
    return paths
