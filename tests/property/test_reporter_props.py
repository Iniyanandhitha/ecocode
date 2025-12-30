"""Property-based tests for Reporter.

Tests the following correctness property:
- Property 10: JSON Round-Trip Consistency - Serialize/deserialize preserves data

**Validates: Requirements 6.4**
"""

import uuid
from datetime import datetime
from pathlib import Path

from hypothesis import given, settings, strategies as st

from ecocode import (
    AnalysisResult,
    Issue,
    IssueCategory,
    LoopIssueType,
    MLIssueType,
    RefactorPlan,
    Reporter,
    ScoreBreakdown,
    Severity,
)


# Strategies for generating test data
severity_strategy = st.sampled_from([Severity.LOW, Severity.MEDIUM, Severity.HIGH])
category_strategy = st.sampled_from([IssueCategory.INEFFICIENT_LOOP, IssueCategory.HEAVY_ML_CALL])

loop_issue_type_strategy = st.sampled_from([
    LoopIssueType.NESTED_VECTORIZABLE,
    LoopIssueType.REDUNDANT_COMPUTATION,
    LoopIssueType.UNBATCHED_ITERATION,
])

ml_issue_type_strategy = st.sampled_from([
    MLIssueType.MODEL_LOADING_IN_LOOP,
    MLIssueType.UNBATCHED_INFERENCE,
    MLIssueType.UNUSED_MODEL_OUTPUT,
])


@st.composite
def issue_strategy(draw):
    """Generate a random Issue with valid structure."""
    category = draw(category_strategy)
    
    if category == IssueCategory.INEFFICIENT_LOOP:
        issue_type = draw(loop_issue_type_strategy)
    else:
        issue_type = draw(ml_issue_type_strategy)
    
    line_number = draw(st.integers(min_value=1, max_value=10000))
    column = draw(st.integers(min_value=0, max_value=200))
    end_line = draw(st.integers(min_value=line_number, max_value=line_number + 100))
    end_column = draw(st.integers(min_value=0, max_value=200))
    
    return Issue(
        issue_id=str(uuid.uuid4()),
        category=category,
        issue_type=issue_type,
        line_number=line_number,
        column=column,
        end_line_number=end_line,
        end_column=end_column,
        code_snippet=draw(st.text(min_size=0, max_size=200)),
        severity=draw(severity_strategy),
        description=draw(st.text(min_size=0, max_size=100)),
        metadata=draw(st.dictionaries(
            keys=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
            values=st.one_of(st.integers(), st.text(max_size=50), st.booleans()),
            max_size=3,
        )),
    )


@st.composite
def refactor_plan_strategy(draw, issue_id: str | None = None):
    """Generate a random RefactorPlan."""
    return RefactorPlan(
        issue_id=issue_id or str(uuid.uuid4()),
        original_code=draw(st.text(min_size=0, max_size=200)),
        suggested_code=draw(st.text(min_size=0, max_size=200)),
        explanation=draw(st.text(min_size=0, max_size=100)),
        estimated_time_savings=draw(st.text(min_size=0, max_size=50)),
        estimated_carbon_savings=draw(st.text(min_size=0, max_size=50)),
        priority=draw(st.integers(min_value=1, max_value=100)),
    )


@st.composite
def score_breakdown_strategy(draw, issues: list[Issue] | None = None):
    """Generate a random ScoreBreakdown."""
    if issues is None:
        num_contributions = draw(st.integers(min_value=0, max_value=10))
        issue_contributions = [
            (str(uuid.uuid4()), draw(st.integers(min_value=1, max_value=20)))
            for _ in range(num_contributions)
        ]
    else:
        issue_contributions = [
            (issue.issue_id, draw(st.integers(min_value=1, max_value=20)))
            for issue in issues
        ]
    
    total_penalty = sum(p for _, p in issue_contributions)
    total_score = max(0, 100 - total_penalty)
    
    loop_penalty = sum(
        p for issue_id, p in issue_contributions
        if any(issue_id == i.issue_id and i.category == IssueCategory.INEFFICIENT_LOOP 
               for i in (issues or []))
    ) if issues else draw(st.integers(min_value=0, max_value=total_penalty))
    
    ml_penalty = total_penalty - loop_penalty if issues else draw(st.integers(min_value=0, max_value=total_penalty - loop_penalty))
    
    return ScoreBreakdown(
        total_score=total_score,
        loop_penalty=loop_penalty,
        ml_penalty=ml_penalty,
        issue_contributions=issue_contributions,
    )


@st.composite
def analysis_result_strategy(draw):
    """Generate a random AnalysisResult."""
    issues = draw(st.lists(issue_strategy(), min_size=0, max_size=5))
    
    # Generate refactor plans for each issue
    refactor_plans = [
        draw(refactor_plan_strategy(issue_id=issue.issue_id))
        for issue in issues
    ]
    
    # Generate score breakdown
    green_score = draw(score_breakdown_strategy(issues=issues))
    
    # Generate a valid file path (use simple paths to avoid platform issues)
    file_name = draw(st.text(
        min_size=1, 
        max_size=20, 
        alphabet=st.characters(whitelist_categories=('L', 'N'), whitelist_characters='_')
    ))
    file_path = Path(f"{file_name}.py")
    
    # Generate timestamp (use a fixed timezone-naive datetime for simplicity)
    timestamp = datetime(
        year=draw(st.integers(min_value=2020, max_value=2030)),
        month=draw(st.integers(min_value=1, max_value=12)),
        day=draw(st.integers(min_value=1, max_value=28)),
        hour=draw(st.integers(min_value=0, max_value=23)),
        minute=draw(st.integers(min_value=0, max_value=59)),
        second=draw(st.integers(min_value=0, max_value=59)),
    )
    
    return AnalysisResult(
        file_path=file_path,
        source_hash=draw(st.text(min_size=64, max_size=64, alphabet='0123456789abcdef')),
        green_score=green_score,
        issues=issues,
        refactor_plans=refactor_plans,
        analysis_timestamp=timestamp,
        analysis_duration_ms=draw(st.integers(min_value=0, max_value=10000)),
    )


# Feature: ecocode, Property 10: JSON Round-Trip Consistency
@settings(max_examples=100)
@given(analysis_result_strategy())
def test_property_10_json_round_trip_consistency(result: AnalysisResult):
    """Property 10: JSON Round-Trip Consistency.
    
    *For any* valid AnalysisResult, serializing to JSON and deserializing back
    SHALL produce an equivalent AnalysisResult object.
    
    **Validates: Requirements 6.4**
    """
    reporter = Reporter()
    
    # Serialize to JSON
    json_str = reporter.to_json(result)
    
    # Verify it's valid JSON (would raise if invalid)
    import json
    parsed = json.loads(json_str)
    assert isinstance(parsed, dict), "JSON output must be a dictionary"
    
    # Deserialize back to AnalysisResult
    restored = reporter.from_json(json_str)
    
    # Verify equivalence
    assert str(restored.file_path) == str(result.file_path), \
        f"file_path mismatch: {restored.file_path} != {result.file_path}"
    assert restored.source_hash == result.source_hash, \
        f"source_hash mismatch: {restored.source_hash} != {result.source_hash}"
    assert restored.analysis_duration_ms == result.analysis_duration_ms, \
        f"analysis_duration_ms mismatch: {restored.analysis_duration_ms} != {result.analysis_duration_ms}"
    
    # Verify timestamp (compare as strings to avoid microsecond precision issues)
    assert restored.analysis_timestamp.isoformat() == result.analysis_timestamp.isoformat(), \
        f"analysis_timestamp mismatch: {restored.analysis_timestamp} != {result.analysis_timestamp}"
    
    # Verify green_score
    assert restored.green_score.total_score == result.green_score.total_score, \
        f"total_score mismatch: {restored.green_score.total_score} != {result.green_score.total_score}"
    assert restored.green_score.loop_penalty == result.green_score.loop_penalty, \
        f"loop_penalty mismatch: {restored.green_score.loop_penalty} != {result.green_score.loop_penalty}"
    assert restored.green_score.ml_penalty == result.green_score.ml_penalty, \
        f"ml_penalty mismatch: {restored.green_score.ml_penalty} != {result.green_score.ml_penalty}"
    assert restored.green_score.issue_contributions == result.green_score.issue_contributions, \
        f"issue_contributions mismatch"
    
    # Verify issues count and content
    assert len(restored.issues) == len(result.issues), \
        f"issues count mismatch: {len(restored.issues)} != {len(result.issues)}"
    
    for i, (restored_issue, original_issue) in enumerate(zip(restored.issues, result.issues)):
        assert restored_issue.issue_id == original_issue.issue_id, \
            f"Issue {i} issue_id mismatch"
        assert restored_issue.category == original_issue.category, \
            f"Issue {i} category mismatch"
        assert restored_issue.issue_type == original_issue.issue_type, \
            f"Issue {i} issue_type mismatch"
        assert restored_issue.line_number == original_issue.line_number, \
            f"Issue {i} line_number mismatch"
        assert restored_issue.severity == original_issue.severity, \
            f"Issue {i} severity mismatch"
        assert restored_issue.code_snippet == original_issue.code_snippet, \
            f"Issue {i} code_snippet mismatch"
        assert restored_issue.description == original_issue.description, \
            f"Issue {i} description mismatch"
    
    # Verify refactor_plans count and content
    assert len(restored.refactor_plans) == len(result.refactor_plans), \
        f"refactor_plans count mismatch: {len(restored.refactor_plans)} != {len(result.refactor_plans)}"
    
    for i, (restored_plan, original_plan) in enumerate(zip(restored.refactor_plans, result.refactor_plans)):
        assert restored_plan.issue_id == original_plan.issue_id, \
            f"Plan {i} issue_id mismatch"
        assert restored_plan.original_code == original_plan.original_code, \
            f"Plan {i} original_code mismatch"
        assert restored_plan.suggested_code == original_plan.suggested_code, \
            f"Plan {i} suggested_code mismatch"
        assert restored_plan.explanation == original_plan.explanation, \
            f"Plan {i} explanation mismatch"
        assert restored_plan.priority == original_plan.priority, \
            f"Plan {i} priority mismatch"
