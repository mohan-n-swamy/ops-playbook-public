import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_starter_playbook_passes_all_content_gates():
    r = subprocess.run([sys.executable, str(ROOT / "bin" / "playbook-demo.py")], cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert '"fact_gate": "PASS"' in r.stdout


def test_conflict_gate_selftest():
    r = subprocess.run([sys.executable, str(ROOT / "build" / "conflict_gate.py"), "--selftest"], cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_coverage_gate_selftest():
    r = subprocess.run([sys.executable, str(ROOT / "build" / "coverage_gate.py"), "--selftest"], cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_audit_epub_selftest():
    r = subprocess.run([sys.executable, str(ROOT / "build" / "audit_epub.py"), "--selftest"], cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_overlap_gate_selftest():
    r = subprocess.run([sys.executable, str(ROOT / "build" / "overlap_gate.py"), "--selftest"], cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_pdf_gate_selftest():
    r = subprocess.run([sys.executable, str(ROOT / "build" / "pdf_gate.py"), "--selftest"], cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
