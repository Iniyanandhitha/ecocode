"""Property-based tests for RefactorPlanner.

Tests the following correctness properties:
- Property 8: RefactorPlan Completeness - All plans have required fields
- Property 9: RefactorPlan Priority Ordering - Plans sorted by priority
- Property 14: One RefactorPlan Per Issue - Plan count equals issue count

**Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5**
"""

import uuid
from hypothesis import given, settings, strategies as st

from ecocode import (
    Issue,
    IssueCategory,
    LoopIssueType,
    MLIssueType,
    RefactorPlan,
    RefactorPlanner,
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
    """Generate a random Issue with consistent category and issue_type."""
    category = draw(category_strategy)
    severity = draw(severity_strategy)
    
    if category == IssueCategory.INEFFICIENT_LOOP:
        issue_type = draw(loop_issue_type_strategy)
    else:
        issue_type = draw(ml_issue_type_strategy)
    
    line_number = draw(st.integers(min_value=1, max_value=1000))
    column = draw(st.integers(min_value=0, max_value=100))
    
    return Issue(
        issue_id=str(uuid.uuid4()),
        category=category,
        issue_type=issue_type,
        line_number=line_number,
        column=column,
        end_line_number=line_number + draw(st.integers(min_value=0, max_value=10)),
        end_column=column + draw(st.integers(min_value=1, max_value=50)),
        code_snippet=draw(st.text(min_size=1, max_size=200)),
        severity=severity,
        description=draw(st.text(min_size=1, max_size=100)),
        metadata={},
    )


issues_strategy = st.lists(issue_strategy(), min_size=0, max_size=20)


# Feature: ecocode, Property 8: RefactorPlan Completeness
@settings(max_examples=100)
@given(issue_strategy())
def test_property_8_refactor_plan_completeness(issue: Issue):
    """Property 8: RefactorPlan Completeness.
    
    *For any* generated RefactorPlan, it SHALL contain non-empty values for:
    original_code, suggested_code, explanation, estimated_time_savings,
    and estimated_carbon_savings.
    
    **Validates: Requirements 5.2, 5.3, 5.4**
    """
    planner = RefactorPlanner()
    source_code = "# Sample source code\nfor i in range(10):\n    pass"
    
    plan = planner.generate_plan(issue, source_code)
    
    # All required fields must be non-empty strings
    assert plan.issue_id, "issue_id must be non-empty"
    assert plan.original_code, "original_code must be non-empty"
    assert plan.suggested_code, "suggested_code must be non-empty"
    assert plan.explanation, "explanation must be non-empty"
    assert plan.estimated_time_savings, "estimated_time_savings must be non-empty"
    assert plan.estimated_carbon_savings, "estimated_carbon_savings must be non-empty"
    
    # Priority must be a positive integer
    assert isinstance(plan.priority, int), "priority must be an integer"
    assert plan.priority >= 1, "priority must be >= 1"


# Feature: ecocode, Property 9: RefactorPlan Priority Ordering
@settings(max_examples=100)
@given(issues_strategy)
def test_property_9_refactor_plan_priority_ordering(issues: list[Issue]):
    """Property 9: RefactorPlan Priority Ordering.
    
    *For any* list of RefactorPlans returned by prioritize_plans(),
    the plans SHALL be sorted in ascending order by priority field
    (1 = highest priority comes first).
    
    **Validates: Requirements 5.5, 6.3**
    """
    if not issues:
        return  # Skip empty lists
    
    planner = RefactorPlanner()
    source_code = "# Sample source code\nfor i in range(10):\n    pass"
    
    # Generate plans for all issues
    plans = planner.generate_plans(issues, source_code)
    
    # Prioritize the plans
    prioritized = planner.prioritize_plans(plans)
    
    # Verify plans are sorted by priority (ascending)
    for i in range(len(prioritized) - 1):
        assert prioritized[i].priority <= prioritized[i + 1].priority, \
            f"Plans not sorted: priority {prioritized[i].priority} should come before {prioritized[i + 1].priority}"


# Feature: ecocode, Property 14: One RefactorPlan Per Issue
@settings(max_examples=100)
@given(issues_strategy)
def test_property_14_one_refactor_plan_per_issue(issues: list[Issue]):
    """Property 14: One RefactorPlan Per Issue.
    
    *For any* detected Issue, the RefactorPlanner SHALL generate exactly
    one RefactorPlan. The number of plans equals the number of issues.
    
    **Validates: Requirements 5.1**
    """
    planner = RefactorPlanner()
    source_code = "# Sample source code\nfor i in range(10):\n    pass"
    
    # Generate plans for all issues
    plans = planner.generate_plans(issues, source_code)
    
    # Property 14: plan count equals issue count
    assert len(plans) == len(issues), \
        f"Expected {len(issues)} plans, got {len(plans)}"
    
    # Each plan should correspond to an issue
    issue_ids = {issue.issue_id for issue in issues}
    plan_issue_ids = {plan.issue_id for plan in plans}
    
    assert issue_ids == plan_issue_ids, \
        "Plan issue_ids must match input issue_ids"
