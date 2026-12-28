#!/usr/bin/env python3
"""Materialize and verify the archived, reinforced 6×4 SG13G2 candidate.

The two committed input archives are immutable. The power study is NOT the
custom GDS of the submitted macro. No external checkout or program is run by
this script. The pre-ECO route DEF is only a placement/signal connectivity
reference: the new power-only ECO did not change placements or signal nets.
"""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

TOP = "tt_um_polloxddd_omega"
POWER = Path("reports/power")
POWER_ZIP = POWER / "6x4-power.zip"
QUAL_ZIP = POWER / "6x4-qualification.zip"
ARCHIVES = {
    POWER_ZIP: "80bbb1352fef6701f59019f26dbe5005da639ec30929c264f6c1833f2d9759a0",
    QUAL_ZIP: "40bda5bcf90ba4301de889c0cc28515cc5dc8e20b5130a729188b03c1455e2b9",
}
BANK_SUMMARY_SHA = "40d1cc1383e85f6a276d0b83770123c928b83cf6e31e03560c6318b3b4df7ef7"
ROUTE = Path("checkpoints/release6x4")
BANK_SUMMARY = POWER / "bank-results.json"


def need(condition, text):
    if not condition:
        raise ValueError(text)


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def verify_archives():
    for archive, expected in ARCHIVES.items():
        need(sha(archive) == expected, f"archive mismatch: {archive}")


def verified_members(path, manifest):
    with ZipFile(path) as z:
        members = set(z.namelist())
        lines = z.read(manifest).decode().splitlines()
        data = {}
        for line in lines:
            digest, name = line.split("  ", 1)
            p = Path(name)
            need(not p.is_absolute() and ".." not in p.parts and name in members, name)
            content = z.read(name)
            need(hashlib.sha256(content).hexdigest() == digest, name)
            data[name] = content
        need(set(data) | {manifest} == members, f"unindexed archive entry: {path}")
        return data, z.read(manifest)


def stage():
    verify_archives()
    a, _ = verified_members(POWER_ZIP, "SHA256SUMS")
    b, checksums = verified_members(QUAL_ZIP, "reports/power/inputs.sha256")
    for name, data in (a | b).items():
        # Retain current documentation, not an older copy inside the archive.
        if name == "reports/power/README.md":
            continue
        out = Path(name)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    (POWER / "inputs.sha256").write_bytes(checksums)
    print("Staged hash-verified reinforced 6x4 masks and separate integration models.")


def route_reference(source):
    source = Path(source)
    stitch = read(POWER / "stitch.json")
    need(sha(source / "route.def") == stitch["before_def"], "reference DEF digest")
    need(sha(source / "route.v") == stitch["netlist_sha256"], "no signal-net equivalence")
    ROUTE.mkdir(parents=True, exist_ok=True)
    for name in ("route.def", "route.v"):
        with (source / name).open("rb") as src, (ROUTE / ("pre-eco-" + name + ".gz")).open("wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as dst:
                while block := src.read(1 << 20):
                    dst.write(block)
    print("Preserved exact reference route (pre-ECO; digital signals and placement identical).")


def restore_reference(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name in ("route.def", "route.v"):
        with gzip.open(ROUTE / ("pre-eco-" + name + ".gz"), "rb") as src, (out / name).open("wb") as dest:
            while block := src.read(1 << 20):
                dest.write(block)
    with gzip.open("checkpoints/core.v.gz", "rb") as src:
        (out / "core.v").write_bytes(src.read())
    stitch = read(POWER / "stitch.json")
    need(sha(out / "route.def") == stitch["before_def"], "reference DEF changed")
    need(sha(out / "route.v") == stitch["netlist_sha256"], "reference netlist changed")


def verify():
    verify_archives()
    for line in (POWER / "streams.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        need(sha(name) == digest, name)
    for line in (POWER / "inputs.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        need(sha(name) == digest, name)
    gds = sha(f"gds/{TOP}.gds")
    oas = sha(f"oasis/{TOP}.oas")
    pairs = read("reports/geometry.json")["streams"]
    need(len(pairs) == 2, "two streams")
    for geo, digest in zip(pairs, [gds, oas], strict=True):
        need(geo["sha256"] == digest and geo["bbox_nm"] == [[0,0],[1289280,710640]], "outline")
        need(geo["rows_M4"] == geo["columns_M5"] == 1000 and geo["unique_pairs"] == 1000000, "grid")
        need(geo["missing"] == geo["duplicate"] == 0, "grid coordinates")
    need(pairs[0]["grid_hash_sorted_nm"] == pairs[1]["grid_hash_sorted_nm"], "streams")
    stream = read("reports/streams.json")
    need(stream["identical"] and stream["cells"] == 76 and stream["tolerance_nm"] == 0, "stream comparison")
    for name, digest in [("reports/connectivity.json", gds), ("reports/oasis/connectivity.json", oas)]:
        c = read(name)
        need(c["sha256"] == digest and c["distinct_PD_and_grid"] and not c["mesh_on_external_pin"], name)
        need(c["verified_distinct_sampling_flops"] == 1000 and c["bank_nets"] == 21, name)
    with Path("reports/taps.csv").open() as f:
        tap = list(csv.DictReader(f))
    need(len(tap) == len({r["ff"] for r in tap}) == 1000, "capture destinations")
    need(sha("reports/taps.csv") == sha("reports/oasis/taps.csv"), "same tap map")
    fill = read("reports/fill/layer_policy.json")
    need(fill["macro"]["sha256"] == gds and not fill["macro"]["disallowed"], "submission contains illegal layers")
    need(len(fill["study"]["disallowed"]) == 9, "study-only filler")
    need(Path("reports/fill/upper/density_status.log").read_text().strip() == "Markers: 0 {}", "upper density")
    strips = read("reports/fill/upper/strips.json")
    need(strips["positions"] == 489281, "strip sweep")
    m2 = strips["layers"]["Metal2"]["combined"]["minimum"]["density_pct"]
    need(m2 >= 25.0, "Metal2 diagnostic")
    need(sha(BANK_SUMMARY) == BANK_SUMMARY_SHA, "bank result origin")
    bank = read(BANK_SUMMARY)
    need(bank["layout_sha256"] == gds and bank["spef_sha256"] == read("reports/electrical/loads.json")["spef_sha256"], "bank evidence binding")
    need(bank["banks"] == 21 and bank["channels"] == 1000 and bank["captures"] == 2000, "bank coverage")
    need(bank["max_slew_ns"] < bank["max_transition_ns"] == 2.5074, "captured transition")
    need('tiles: "6x4"' in Path("info.yaml").read_text() and "analog_pins: 0" in Path("info.yaml").read_text(), "active TT metadata")
    summary = dict(status="engineered_candidate_only", gds_sha256=gds, oasis_sha256=oas,
                   tiles="6x4", analog_pins=0, intersections=1000000, receivers=1000,
                   bank_captures=2000, max_D_slew_ns=bank["max_slew_ns"],
                   limit_ns=bank["max_transition_ns"], upper_fixture_density_markers=0,
                   translated_strip_minimum_M2_pct=m2,
                   remaining=["compatible SG13G2 shuttle allocation", "actual die fill/DRC/LVS",
                              "full reliability/EM and package qualification", "silicon validation"])
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["stage","verify","record","preserve-route","restore-route"])
    p.add_argument("--directory", type=Path)
    args = p.parse_args()
    if args.command == "stage": stage()
    elif args.command == "preserve-route": route_reference(args.directory)
    elif args.command == "restore-route": restore_reference(args.directory)
    else:
        result = verify()
        if args.command == "record":
            (POWER / "release-summary.json").write_text(json.dumps(result,indent=2)+"\n")
