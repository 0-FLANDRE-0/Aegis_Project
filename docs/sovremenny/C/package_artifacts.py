#!/usr/bin/env python3
"""Build deterministic split delivery archives for SOV_C."""
from __future__ import annotations

import hashlib
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PRODUCT = ROOT / "Aegis_SIM_v48_WIP_SOV_C.html"
HTML_ZIP = ROOT / "Aegis_SIM_v48_WIP_SOV_C_HTML.zip"
REPORT_ZIP = ROOT / "Aegis_SIM_v48_WIP_SOV_C_REPORT.zip"
PACKAGE_SUMS = ROOT / "PACKAGE_CHECKSUMS_v48_WIP_SOV_C.txt"
CHECKSUMS = HERE / "CHECKSUMS.sha256"
MANIFEST = HERE / "PACKAGE_MANIFEST.md"
FIXED_TIME = (2020, 1, 1, 0, 0, 0)
EXPECTED_PRODUCT = (
    22_258_087,
    "46790e9d4677eb8980f1a86ff7525d0807ff072a1ab2537ac710395c3789bd33",
)


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def arcname(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def allowed(path: Path) -> bool:
    return (
        "__pycache__" not in path.parts
        and path.suffix.lower() not in {".pyc", ".pyo", ".html", ".htm"}
        and path.name
        not in {".DS_Store", "CHECKSUMS.sha256", "PACKAGE_MANIFEST.md", "REMOTE_RECEIPT.json"}
        and not path.name.endswith("~")
    )


def write_zip(target: Path, members: list[Path]) -> None:
    with zipfile.ZipFile(
        target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for path in sorted(members, key=arcname):
            info = zipfile.ZipInfo(arcname(path), FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(
                info,
                path.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )


def main() -> None:
    actual = (PRODUCT.stat().st_size, digest(PRODUCT))
    if actual != EXPECTED_PRODUCT:
        raise AssertionError({"expected": EXPECTED_PRODUCT, "actual": actual})

    fixed = [
        ROOT / "README.md",
        ROOT / "AEGIS_CURRENT_PRODUCT.json",
        ROOT / "AEGIS_PLAN_STATUS_v48_WIP_SOV_C.md",
        ROOT / ".github/workflows/aegis-current-candidate.yml",
        ROOT / "docs/electronic/emitter/A/validate_current_product.py",
        ROOT / "docs/archive/STATUS.md",
        ROOT / "docs/archive/BACKLOG.md",
        ROOT / "docs/archive/DECISIONS.md",
        ROOT / "docs/archive/ROADMAP.md",
    ]
    stage = [path for path in HERE.rglob("*") if path.is_file() and allowed(path)]
    payload = sorted({*fixed, *stage}, key=arcname)
    if any(not allowed(path) for path in payload):
        raise AssertionError("report payload contains executable HTML or temporary data")

    rows = [(PRODUCT, PRODUCT.stat().st_size, digest(PRODUCT))]
    rows.extend((path, path.stat().st_size, digest(path)) for path in payload)
    CHECKSUMS.write_text(
        "".join(f"{sha}  {arcname(path)}\n" for path, _size, sha in rows),
        encoding="utf-8",
    )
    lines = [
        "# SOV_C package manifest",
        "",
        "The archives use sorted paths, a fixed ZIP timestamp and deflate level 9.",
        "The HTML archive contains one executable HTML. The report archive contains no HTML.",
        "",
        "## HTML payload",
        "",
        "| Path | Bytes | SHA-256 |",
        "|---|---:|---|",
        f"| `{PRODUCT.name}` | {PRODUCT.stat().st_size} | `{digest(PRODUCT)}` |",
        "",
        "## Report payload",
        "",
        "| Path | Bytes | SHA-256 |",
        "|---|---:|---|",
    ]
    for path, size, sha in rows[1:]:
        lines.append(f"| `{arcname(path)}` | {size} | `{sha}` |")
    lines.append(
        f"| `{arcname(CHECKSUMS)}` | {CHECKSUMS.stat().st_size} | `{digest(CHECKSUMS)}` |"
    )
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")

    write_zip(HTML_ZIP, [PRODUCT])
    write_zip(REPORT_ZIP, [*payload, CHECKSUMS, MANIFEST])
    with zipfile.ZipFile(HTML_ZIP) as archive:
        if archive.namelist() != [PRODUCT.name] or archive.testzip() is not None:
            raise AssertionError("HTML archive contract failed")
    with zipfile.ZipFile(REPORT_ZIP) as archive:
        if archive.testzip() is not None or any(
            name.lower().endswith((".html", ".htm")) for name in archive.namelist()
        ):
            raise AssertionError("report archive contract failed")
    PACKAGE_SUMS.write_text(
        "".join(
            f"{digest(path)}  {path.name}\n"
            for path in [PRODUCT, HTML_ZIP, REPORT_ZIP]
        ),
        encoding="utf-8",
    )
    print(f"html_zip={HTML_ZIP.stat().st_size} {digest(HTML_ZIP)}")
    print(f"report_zip={REPORT_ZIP.stat().st_size} {digest(REPORT_ZIP)}")
    print(f"report_members={len(payload) + 2}")


if __name__ == "__main__":
    main()
