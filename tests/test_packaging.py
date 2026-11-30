"""Packaging regressions (AUR layout and version metadata)."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_pkgbuild_installs_dist_info() -> None:
    """AUR must ship importlib.metadata so --version reports pkgver."""
    pkgbuild = (PROJECT_ROOT / "PKGBUILD").read_text()

    assert "somafm_tui-${pkgver}.dist-info" in pkgbuild
    assert "Name: somafm-tui" in pkgbuild
    assert "Version: ${pkgver}" in pkgbuild

    project_version = re.search(
        r'^version = "([^"]+)"',
        (PROJECT_ROOT / "pyproject.toml").read_text(),
        re.MULTILINE,
    ).group(1)
    pkgver = re.search(r"^pkgver=([^\s]+)", pkgbuild, re.MULTILINE).group(1)
    assert project_version == pkgver


def test_aur_layout_reports_packaged_version(tmp_path: Path) -> None:
    """The AUR wrapper adds site dir to sys.path; metadata must be found."""
    site_dir = tmp_path / "site"
    package_dir = site_dir / "somafm_tui"
    package_dir.mkdir(parents=True)
    shutil.copy(PROJECT_ROOT / "somafm_tui" / "__init__.py", package_dir)

    dist_info = site_dir / "somafm_tui-9.9.9.dist-info"
    dist_info.mkdir()
    (dist_info / "METADATA").write_text(
        "Metadata-Version: 2.1\n"
        "Name: somafm-tui\n"
        "Version: 9.9.9\n"
    )

    env = os.environ.copy()
    env["PYTHONPATH"] = str(site_dir)
    result = subprocess.run(
        [sys.executable, "-S", "-c", "import somafm_tui; print(somafm_tui.__version__)"],
        cwd=str(tmp_path),
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )

    assert result.stdout.strip() == "9.9.9"
