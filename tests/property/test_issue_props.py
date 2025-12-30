"""Property-based tests for Issue structure.

Tests the following correctness property:
- Property 2: Issue Structure Completeness - All issues have required fields

**Validates: Requirements 2.4, 3.4**
"""

import uuid
from hypothesis import given, settings, strategies as st

from ecocode import (
    Issue,
    IssueCategory,
    LoopIssueType,
    MLIssueType,
    Severity,
)
from ecocode.analysis import PatternAnalyzer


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


# Strategy for generating Issue objects directly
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
        code_snippet=draw(st.text(min_size=1, max_size=500)),
        severity=draw(severity_strategy),
        description=draw(st.text(min_size=1, max_size=200)),
        metadata=draw(st.dictionaries(
            keys=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
            values=st.one_of(st.integers(), st.text(max_size=50), st.booleans()),
            max_size=5,
        )),
    )


# Feature: ecocode, Property 2: Issue Structure Completeness
@settings(max_examples=100)
@given(issue_strategy())
def test_property_2_issue_structure_completeness(issue: Issue):
    """Property 2: Issue Structure Completeness.
    
    *For any* detected Issue (whether loop or ML pattern), the issue SHALL
    contain a valid line_number (> 0), a non-empty issue_type, and a severity
    from the set {low, medium, high}.
    
    **Validates: Requirements 2.4, 3.4**
    """
    # Verify line_number > 0
    assert issue.line_number > 0, f"line_number must be > 0, got {issue.line_number}"
    
    # Verify non-empty issue_type
    assert issue.issue_type is not None, "issue_type must not be None"
    assert isinstance(issue.issue_type, (LoopIssueType, MLIssueType)), \
        f"issue_type must be LoopIssueType or MLIssueType, got {type(issue.issue_type)}"
    
    # Verify severity is from valid set
    assert issue.severity in {Severity.LOW, Severity.MEDIUM, Severity.HIGH}, \
        f"severity must be LOW, MEDIUM, or HIGH, got {issue.severity}"
    
    # Additional structural checks
    assert issue.issue_id, "issue_id must not be empty"
    assert issue.category in {IssueCategory.INEFFICIENT_LOOP, IssueCategory.HEAVY_ML_CALL}, \
        f"category must be valid, got {issue.category}"


# Strategy for generating Python code with nested loops
@st.composite
def nested_loop_code_strategy(draw):
    """Generate Python code containing nested for-loops."""
    outer_var = draw(st.sampled_from(['i', 'x', 'idx', 'row']))
    inner_var = draw(st.sampled_from(['j', 'y', 'jdx', 'col']))
    outer_iter = draw(st.sampled_from(['range(10)', 'data', 'items', 'arr']))
    inner_iter = draw(st.sampled_from(['range(10)', 'data', 'items', 'arr']))
    
    code = f"""
def process():
    for {outer_var} in {outer_iter}:
        for {inner_var} in {inner_iter}:
            result = {outer_var} + {inner_var}
"""
    return code


# Feature: ecocode, Property 2: Issue Structure Completeness (via PatternAnalyzer)
@settings(max_examples=100)
@given(nested_loop_code_strategy())
def test_property_2_analyzer_issues_have_required_fields(source_code: str):
    """Property 2: Issue Structure Completeness (via PatternAnalyzer).
    
    *For any* Issue detected by the PatternAnalyzer, it SHALL contain
    a valid line_number (> 0), a non-empty issue_type, and a severity
    from the set {low, medium, high}.
    
    **Validates: Requirements 2.4, 3.4**
    """
    from pathlib import Path
    
    analyzer = PatternAnalyzer()
    issues = analyzer.analyze(source_code, Path("test.py"))
    
    # We expect at least one issue from nested loop code
    assert len(issues) > 0, "Nested loop code should produce at least one issue"
    
    for issue in issues:
        # Verify line_number > 0
        assert issue.line_number > 0, f"line_number must be > 0, got {issue.line_number}"
        
        # Verify non-empty issue_type
        assert issue.issue_type is not None, "issue_type must not be None"
        assert isinstance(issue.issue_type, (LoopIssueType, MLIssueType)), \
            f"issue_type must be LoopIssueType or MLIssueType, got {type(issue.issue_type)}"
        
        # Verify severity is from valid set
        assert issue.severity in {Severity.LOW, Severity.MEDIUM, Severity.HIGH}, \
            f"severity must be LOW, MEDIUM, or HIGH, got {issue.severity}"
        
        # Additional structural checks
        assert issue.issue_id, "issue_id must not be empty"
        assert issue.category in {IssueCategory.INEFFICIENT_LOOP, IssueCategory.HEAVY_ML_CALL}, \
            f"category must be valid, got {issue.category}"
        assert issue.description, "description must not be empty"
