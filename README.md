# AI-Based Personalized Career Content Generator (M1-P1)

Creates a student's career profile from skills, academic interests and goals:
professional summary, skill-gap report, course/learning path, interview questions with sample answers.

## Run
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # optional: without it the app runs in template mode
streamlit run app.py
pytest -q                           # tests
python evaluate.py [--llm]          # consistency pass rate over sample profiles
```
Set `CAREER_MODEL` to change the model (default `claude-sonnet-5-5`).

## Architecture
```
resume/text -> resume_parser -> skills.extract_skills (regex + alias + fuzzy NLP)
            -> skills.analyze (weighted score, prioritised gaps)   <- single source of truth
            -> llm.generate_all (one JSON call)  | offline.generate (templates)
            -> validator.validate -> auto-repair once -> Streamlit UI -> Markdown/JSON export
```

## How consistency is guaranteed
1. Gaps and priorities are computed deterministically in Python, not by the LLM.
2. That analysis is passed to every generation call as ground truth.
3. All sections come from one call; per-section regeneration receives the other sections as context.
4. `validator.py` checks: gap report and learning path cover exactly the computed gaps; priorities match;
   learning path is ordered High to Low; summary never mentions skills the student lacks;
   interview prep targets a gap. Failures trigger one repair call, then surface as a UI warning.

## Report ideas
- Evaluation: run `evaluate.py` (template vs LLM) and report the consistency pass rate.
- Limitations: static taxonomy (extend `data/skills.json` or swap in O*NET data); course titles are
  LLM-suggested, so verify links before relying on them.
- Extensions: embedding-based skill matching, job-description input, LinkedIn summary variant.
