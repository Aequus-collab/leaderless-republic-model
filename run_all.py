"""Runs the whole model and compares it with the book.

Usage: python3 run_all.py [output_folder]      (default: output; the folder must not exist)
Needs Python 3.10 or later and the package xlrd (pip install -r requirements.txt).
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "output")


def step(title, script, *args):
    print(title, flush=True)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", script), *args], cwd=ROOT,
                       env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}, capture_output=True, text=True, encoding="utf-8")
    if script in ("yearly_output.py", "check_book.py"):
        print(r.stdout, end="")
    if r.returncode:
        sys.exit(f"{script} failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")


if os.path.exists(OUT):
    sys.exit(f"{OUT} already exists; delete it or name another folder")
os.makedirs(OUT)
j = lambda *p: os.path.join(OUT, *p)
step("1. Test against the past, 2015 to 2025", "m1_tur6.py", j("past_test"))
step("2. Drawing a board by lot", "t9_kisa_liste_kat.py", j("board_draw"))
step("3. The failed run, two repairs and the final run, 2026 to 2050", "yearly_output.py", j("yearly"))
step("4. Households, five income groups", "m2_hane_etkisi.py", j("yearly", "final_run"), j("households"))
step("5. How much of the turnover tax reaches prices", "m2_yansima_kaynakli.py", j("households"), j("households", "pass_through"))
step("6. Comparison with Appendix A of Volume III", "check_book.py", OUT)
print("Done:", OUT)
