"""Deterministic, fictional XES traces. Ordinal is stable across arrival batches."""
from xml.etree import ElementTree as ET
from pathlib import Path

CATEGORIES = ["3-way match, invoice after GR", "3-way match, invoice before GR", "2-way match", "Consignment"]
ACTIVITIES = dict(P="Create Purchase Order Item", G="Record Goods Receipt", I="Record Invoice Receipt",
                  R="Cancel Goods Receipt", X="Cancel Invoice Receipt", C="Clear Invoice", A="Change Price")
CASES = [
    (0, "P100 G60 G40 I75 I25 C100"),
    (1, "P100 I100 C100 G100"),
    (2, "P100 I50"),
    (3, "P100 G100"),
    (0, "P100 G100 I110 X110 I100"),
    (0, "P100 G100 I125"),
    (1, "P100 I100"),
    (2, "P100 I100.02"),
    (0, "P100 G100 R40 I100"),
    (2, "P100 I100 X100"),
    (2, "P100 A120 I120"),
    (2, "P100 I-"),
    (0, "P100 I100 G100"),
    (2, "P100 I25 X50"),
    (0, "P100 G100 I100 C100"),
    (1, "P100 I100 G100 C100"),
]


def make(path, cases=CASES, start=1):
    root = ET.Element("log", xmlns="http://www.xes-standard.org/")
    for n, (category, timeline) in enumerate(cases, start):
        trace = ET.SubElement(root, "trace")
        fields = {"concept:name": f"L{n:03}", "Purchasing Document": f"PO{(n+1)//2}",
                  "Item": str(10 if n%2 else 20), "Vendor": f"V{((n-1)//2)%4}",
                  "Company": "West" if n<=8 else "East", "Item Category": CATEGORIES[category]}
        for key, value in fields.items():
            ET.SubElement(trace, "string", key=key, value=value)
        for day, token in enumerate(timeline.split(), 1):
            event = ET.SubElement(trace, "event")
            ET.SubElement(event, "string", key="concept:name", value=ACTIVITIES[token[0]])
            ET.SubElement(event, "date", key="time:timestamp", value=f"2018-02-{day:02}T08:00:00+01:00")
            if token[1:] != "-":
                ET.SubElement(event, "float", key="Cumulative net worth (EUR)", value=token[1:])
    ET.ElementTree(root).write(Path(path), encoding="utf-8", xml_declaration=True)
