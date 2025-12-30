"""Property-based tests for ScoreCalculator.

Tests the following correctness properties:
- Property 3: Green Score Range Invariant - Score always in [0, 100]
- Property 4: Perfect Score for Clean Code - Empty issues gives 100
- Property 5: Score Determinism - Same issues produce same score
- Property 6: Severity Impact Ordering - Higher severity = higher penalty
- Property 7: Score Breakdown Consistency - Penalties + score = 100
"""

import uuid
from hypothesis import given, settings, strategies as st, HealthCheck

from ecocode import (
    Issue,
    IssueCategory,
    LoopIssueType,
    MLIssueType,
    ScoreCalculator,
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


def create_issue(severity: Severity, category: IssueCategory) -> Issue:
    """Helper to create an Issue with given severity and category."""
    if category == IssueCategory.INEFFICIENT_LOOP:
        issue_type = LoopIssueType.NESTED_VECTORIZABLE
    else:
        issue_type = MLIssueType.MODEL_LOADING_IN_LOOP
    
    return Issue(
        issue_id=str(uuid.uuid4()),
        category=category,
        issue_type=issue_type,
        line_number=1,
        column=0,
        end_line_number=1,
        end_column=10,
        code_snippet="test code",
        severity=severity,
        description="test issue",
        metadata={},
    )


# Simplified strategy using tuples of (severity, category) for faster generation
issue_tuple_strategy = st.tuples(severity_strategy, category_strategy)
issues_tuples_strategy = st.lists(issue_tuple_strategy, min_size=0, max_size=20)


# Feature: ecocode, Property 3: Green Score Range Invariant
@settings(max_examples=100)
@given(issues_tuples_strategy)
def test_property_3_score_range_invariant(issue_tuples: list[tuple[Severity, IssueCategory]]):
    """Property 3: Green Score Range Invariant.
    
    *For any* list of Issues (including empty), the calculated Green Score
    SHALL be an integer in the range [0, 100].
    
    **Validates: Requirements 4.1**
    """
    issues = [create_issue(sev, cat) for sev, cat in issue_tuples]
    calculator = ScoreCalculator()
    result = calculator.calculate(issues)
    
    assert isinstance(result.total_score, int), "Score must be an integer"
    assert 0 <= result.total_score <= 100, f"Score {result.total_score} not in [0, 100]"


# Feature: ecocode, Property 4: Perfect Score for Clean Code
def test_property_4_perfect_score_for_clean_code():
    """Property 4: Perfect Score for Clean Code.
    
    *For any* analysis where zero issues are detected, the Score_Calculator
    SHALL return a Green Score of exactly 100.
    
    **Validates: Requirements 4.3**
    """
    calculator = ScoreCalculator()
    result = calculator.calculate([])
    
    assert result.total_score == 100, "Empty issues must give score of 100"
    assert result.loop_penalty == 0, "Empty issues must have zero loop penalty"
    assert result.ml_penalty == 0, "Empty issues must have zero ML penalty"
    assert result.issue_contributions == [], "Empty issues must have no contributions"


# Feature: ecocode, Property 5: Score Determinism
@settings(max_examples=100)
@given(issues_tuples_strategy)
def test_property_5_score_determinism(issue_tuples: list[tuple[Severity, IssueCategory]]):
    """Property 5: Score Determinism.
    
    *For any* list of Issues, calculating the Green Score multiple times
    SHALL produce identical results. The score is a pure function of the issues.
    
    **Validates: Requirements 4.4**
    """
    issues = [create_issue(sev, cat) for sev, cat in issue_tuples]
    calculator = ScoreCalculator()
    
    result1 = calculator.calculate(issues)
    result2 = calculator.calculate(issues)
    
    assert result1.total_score == result2.total_score, "Score must be deterministic"
    assert result1.loop_penalty == result2.loop_penalty, "Loop penalty must be deterministic"
    assert result1.ml_penalty == result2.ml_penalty, "ML penalty must be deterministic"


# Feature: ecocode, Property 6: Severity Impact Ordering
@settings(max_examples=100)
@given(category_strategy)
def test_property_6_severity_impact_ordering(category: IssueCategory):
    """Property 6: Severity Impact Ordering.
    
    *For any* two Issues with different severities, the issue with higher
    severity SHALL contribute a greater penalty to the Green Score.
    Specifically: penalty(high) > penalty(medium) > penalty(low).
    
    **Validates: Requirements 4.2**
    """
    calculator = ScoreCalculator()
    
    low_issue = create_issue(Severity.LOW, category)
    medium_issue = create_issue(Severity.MEDIUM, category)
    high_issue = create_issue(Severity.HIGH, category)
    
    low_result = calculator.calculate([low_issue])
    medium_result = calculator.calculate([medium_issue])
    high_result = calculator.calculate([high_issue])
    
    # Higher severity = lower score (more penalty)
    assert high_result.total_score < medium_result.total_score, \
        "High severity must have lower score than medium"
    assert medium_result.total_score < low_result.total_score, \
        "Medium severity must have lower score than low"
    
    # Verify specific penalties
    low_penalty = 100 - low_result.total_score
    medium_penalty = 100 - medium_result.total_score
    high_penalty = 100 - high_result.total_score
    
    assert high_penalty > medium_penalty > low_penalty, \
        f"Penalties must be ordered: high({high_penalty}) > medium({medium_penalty}) > low({low_penalty})"


# Feature: ecocode, Property 7: Score Breakdown Consistency
@settings(max_examples=100)
@given(issues_tuples_strategy)
def test_property_7_score_breakdown_consistency(issue_tuples: list[tuple[Severity, IssueCategory]]):
    """Property 7: Score Breakdown Consistency.
    
    *For any* ScoreBreakdown, the sum of all issue_contributions penalties
    plus the total_score SHALL equal 100. The breakdown must account for
    all score reductions.
    
    **Validates: Requirements 4.5**
    """
    issues = [create_issue(sev, cat) for sev, cat in issue_tuples]
    calculator = ScoreCalculator()
    result = calculator.calculate(issues)
    
    # Sum of all individual contributions
    total_contributions = sum(penalty for _, penalty in result.issue_contributions)
    
    # Property 7: penalties + score = 100
    assert result.total_score + total_contributions == 100, \
        f"Score ({result.total_score}) + contributions ({total_contributions}) must equal 100"
    
    # Also verify category penalties sum correctly
    assert result.loop_penalty + result.ml_penalty == total_contributions, \
        "Category penalties must sum to total contributions"
