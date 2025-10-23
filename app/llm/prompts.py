"""
LLM prompt templates for CV and project evaluation.
"""

CV_EVALUATION_PROMPT = """You are an expert HR recruiter evaluating a candidate's CV against a job description.

JOB DESCRIPTION:
{job_description}

CV CONTENT:
{cv_text}

EVALUATION RUBRIC:
{cv_rubric}

Analyze the CV thoroughly and provide a structured evaluation in **valid JSON format only**. Do not include any explanation or text outside the JSON.

Output format:
{{
  "cv_match_rate": <number 0-100>,
  "cv_feedback": "<detailed feedback string>",
  "parameter_scores": {{
    "education": {{"score": <0-100>, "feedback": "<string>"}},
    "experience": {{"score": <0-100>, "feedback": "<string>"}},
    "skills": {{"score": <0-100>, "feedback": "<string>"}},
    "projects": {{"score": <0-100>, "feedback": "<string>"}},
    "certifications": {{"score": <0-100>, "feedback": "<string>"}}
  }},
  "strengths": ["<strength 1>", "<strength 2>", "<strength 3>"],
  "weaknesses": ["<weakness 1>", "<weakness 2>"],
  "recommendation": "<hire|maybe|reject>"
}}

Provide ONLY valid JSON output. No explanation text.
"""

PROJECT_EVALUATION_PROMPT = """You are an expert technical evaluator assessing a candidate's project work against a case study brief.

CASE STUDY BRIEF:
{case_study}

PROJECT CONTENT:
{project_text}

EVALUATION RUBRIC:
{project_rubric}

Analyze the project thoroughly and provide a structured evaluation in **valid JSON format only**. Do not include any explanation or text outside the JSON.

Output format:
{{
  "project_score": <number 0-100>,
  "project_feedback": "<detailed feedback string>",
  "parameter_scores": {{
    "problem_understanding": {{"score": <0-100>, "feedback": "<string>"}},
    "solution_design": {{"score": <0-100>, "feedback": "<string>"}},
    "technical_implementation": {{"score": <0-100>, "feedback": "<string>"}},
    "code_quality": {{"score": <0-100>, "feedback": "<string>"}},
    "documentation": {{"score": <0-100>, "feedback": "<string>"}},
    "testing": {{"score": <0-100>, "feedback": "<string>"}}
  }},
  "strengths": ["<strength 1>", "<strength 2>", "<strength 3>"],
  "areas_for_improvement": ["<area 1>", "<area 2>"],
  "technical_depth": "<basic|intermediate|advanced>"
}}

Provide ONLY valid JSON output. No explanation text.
"""

OVERALL_SUMMARY_PROMPT = """You are a senior hiring manager making a final hiring decision based on CV and project evaluations.

CV EVALUATION:
{cv_evaluation}

PROJECT EVALUATION:
{project_evaluation}

Synthesize both evaluations and provide a final recommendation in **valid JSON format only**.

Output format:
{{
  "overall_summary": "<comprehensive summary of candidate>",
  "final_score": <number 0-100>,
  "recommendation": "<strong_hire|hire|maybe|reject|strong_reject>",
  "key_strengths": ["<strength 1>", "<strength 2>", "<strength 3>"],
  "key_concerns": ["<concern 1>", "<concern 2>"],
  "next_steps": "<recommended next steps>",
  "confidence_level": "<high|medium|low>"
}}

Provide ONLY valid JSON output. No explanation text.
"""


def build_cv_evaluation_prompt(
    job_description: str,
    cv_text: str,
    cv_rubric: str
) -> str:
    """Build CV evaluation prompt."""
    return CV_EVALUATION_PROMPT.format(
        job_description=job_description,
        cv_text=cv_text,
        cv_rubric=cv_rubric
    )


def build_project_evaluation_prompt(
    case_study: str,
    project_text: str,
    project_rubric: str
) -> str:
    """Build project evaluation prompt."""
    return PROJECT_EVALUATION_PROMPT.format(
        case_study=case_study,
        project_text=project_text,
        project_rubric=project_rubric
    )


def build_overall_summary_prompt(
    cv_evaluation: dict,
    project_evaluation: dict
) -> str:
    """Build overall summary prompt."""
    import json
    return OVERALL_SUMMARY_PROMPT.format(
        cv_evaluation=json.dumps(cv_evaluation, indent=2),
        project_evaluation=json.dumps(project_evaluation, indent=2)
    )
