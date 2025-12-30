"""Property-based tests for Loop Pattern Detectors.

Tests the following correctness properties:
- Property 11: Nested Loop Detection - Nested array loops are detected
- Property 12: Redundant Computation Detection - Loop-invariant code detected

**Validates: Requirements 2.1, 2.2**
"""

from pathlib import Path
from hypothesis import given, settings, strategies as st

from ecocode import LoopIssueType
from ecocode.analysis import PatternAnalyzer


# Strategy for generating variable names
var_name_strategy = st.sampled_from(['i', 'j', 'k', 'x', 'y', 'idx', 'item', 'row', 'col'])

# Strategy for generating iterable names
iterable_strategy = st.sampled_from(['range(10)', 'data', 'items', 'arr', 'matrix', 'values'])


# Strategy for generating Python code with nested for-loops
@st.composite
def nested_loop_code_strategy(draw):
    """Generate Python code containing nested for-loops over arrays/lists.
    
    This generates code patterns like:
        for i in arr:
            for j in arr2:
                result = i + j
    """
    outer_var = draw(st.sampled_from(['i', 'x', 'idx', 'row']))
    inner_var = draw(st.sampled_from(['j', 'y', 'jdx', 'col']))
    
    # Ensure different variable names
    if outer_var == inner_var:
        inner_var = inner_var + '2'
    
    outer_iter = draw(iterable_strategy)
    inner_iter = draw(iterable_strategy)
    
    code = f"""
def process():
    for {outer_var} in {outer_iter}:
        for {inner_var} in {inner_iter}:
            result = {outer_var} + {inner_var}
"""
    return code


# Feature: ecocode, Property 11: Nested Loop Detection
@settings(max_examples=100)
@given(nested_loop_code_strategy())
def test_property_11_nested_loop_detection(source_code: str):
    """Property 11: Nested Loop Detection.
    
    *For any* Python source code containing a nested for-loop iterating over
    NumPy arrays or lists with array operations inside, the Pattern_Analyzer
    SHALL detect at least one NESTED_VECTORIZABLE issue.
    
    **Validates: Requirements 2.1**
    """
    analyzer = PatternAnalyzer()
    issues = analyzer.analyze(source_code, Path("test.py"))
    
    # Filter for nested loop issues
    nested_issues = [
        issue for issue in issues
        if issue.issue_type == LoopIssueType.NESTED_VECTORIZABLE
    ]
    
    # Property 11: Nested array loops must be detected
    assert len(nested_issues) >= 1, (
        f"Expected at least 1 NESTED_VECTORIZABLE issue, got {len(nested_issues)}. "
        f"Code:\n{source_code}"
    )
    
    # Verify issue structure
    for issue in nested_issues:
        assert issue.line_number > 0, "Issue must have valid line number"
        assert issue.description, "Issue must have description"
        assert "nested" in issue.description.lower() or "loop" in issue.description.lower(), \
            "Description should mention nested loop"


# Strategy for generating Python code with redundant computation in loops
@st.composite
def redundant_computation_code_strategy(draw):
    """Generate Python code containing loop-invariant expressions.
    
    This generates code patterns like:
        for item in items:
            threshold = config['base'] * multiplier  # doesn't depend on item
            if item > threshold:
                results.append(item)
    """
    loop_var = draw(st.sampled_from(['item', 'x', 'val', 'elem']))
    iterable = draw(st.sampled_from(['items', 'data', 'values', 'arr']))
    
    # Generate a loop-invariant expression (doesn't use loop_var)
    invariant_var = draw(st.sampled_from(['threshold', 'limit', 'factor', 'constant']))
    
    # Use variables that are NOT the loop variable
    config_var = draw(st.sampled_from(['config', 'settings', 'params']))
    other_var = draw(st.sampled_from(['multiplier', 'base', 'scale']))
    
    # Operations that don't depend on loop variable
    operation = draw(st.sampled_from([
        f"{config_var}['value'] * {other_var}",
        f"{config_var}['base'] + {other_var}",
        f"len({config_var}) * {other_var}",
        f"sum({config_var}.values()) / {other_var}",
    ]))
    
    code = f"""
def process({iterable}, {config_var}, {other_var}):
    results = []
    for {loop_var} in {iterable}:
        {invariant_var} = {operation}
        if {loop_var} > {invariant_var}:
            results.append({loop_var})
    return results
"""
    return code


# Feature: ecocode, Property 12: Redundant Computation Detection
@settings(max_examples=100)
@given(redundant_computation_code_strategy())
def test_property_12_redundant_computation_detection(source_code: str):
    """Property 12: Redundant Computation Detection.
    
    *For any* Python source code containing a loop with an expression that
    does not depend on the loop variable, the Pattern_Analyzer SHALL detect
    at least one REDUNDANT_COMPUTATION issue.
    
    **Validates: Requirements 2.2**
    """
    analyzer = PatternAnalyzer()
    issues = analyzer.analyze(source_code, Path("test.py"))
    
    # Filter for redundant computation issues
    redundant_issues = [
        issue for issue in issues
        if issue.issue_type == LoopIssueType.REDUNDANT_COMPUTATION
    ]
    
    # Property 12: Loop-invariant code must be detected
    assert len(redundant_issues) >= 1, (
        f"Expected at least 1 REDUNDANT_COMPUTATION issue, got {len(redundant_issues)}. "
        f"Code:\n{source_code}"
    )
    
    # Verify issue structure
    for issue in redundant_issues:
        assert issue.line_number > 0, "Issue must have valid line number"
        assert issue.description, "Issue must have description"
        assert "loop" in issue.description.lower() or "invariant" in issue.description.lower(), \
            "Description should mention loop-invariant"
