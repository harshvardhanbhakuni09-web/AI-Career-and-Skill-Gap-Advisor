"""Measure cross-section consistency over sample profiles (use in your report).
   python evaluate.py          # template mode
   python evaluate.py --llm    # real LLM (needs ANTHROPIC_API_KEY)"""
import json
import sys
from pathlib import Path

from career_gen.pipeline import build_analysis, run

use_llm = "--llm" in sys.argv
cases = json.loads((Path(__file__).parent / "sample" / "profiles.json").read_text())
passed = 0
for c in cases:
    analysis = build_analysis(c["skills_text"], c["role"])
    profile = {k: c[k] for k in ("name", "interests", "goals")} | {"target_role": c["role"]}
    _, issues = run(profile, analysis, use_llm)
    passed += not issues
    print(f"{c['name']:<8} {c['role']:<22} score={analysis['score']:>3}%  gaps={len(analysis['missing']):>2}  {'PASS' if not issues else issues}")
print(f"\nConsistency pass rate: {passed}/{len(cases)} ({100*passed//len(cases)}%)")
