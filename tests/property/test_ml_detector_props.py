"""Property-based tests for ML Pattern Detectors.

Tests the following correctness property:
- Property 13: Model Loading in Loop Detection - Model loads in loops detected

**Validates: Requirements 3.1**
"""

from pathlib import Path
from hypothesis import given, settings, strategies as st

from ecocode import MLIssueType
from ecocode.analysis import PatternAnalyzer


# Strategy for generating variable names
var_name_strategy = st.sampled_from(['i', 'idx', 'item', 'path', 'file', 'x'])

# Strategy for generating iterable names
iterable_strategy = st.sampled_from(['items', 'paths', 'files', 'data', 'inputs'])

# Strategy for generating model load function patterns
model_load_strategy = st.sampled_from([
    "torch.load('model.pt')",
    "joblib.load('model.pkl')",
    "pickle.load(f)",
    "keras.models.load_model('model.h5')",
    "tf.keras.models.load_model('model')",
])


# Strategy for generating Python code with model loading inside loops
@st.composite
def model_loading_in_loop_code_strategy(draw):
    """Generate Python code containing model loading calls inside loops.
    
    This generates code patterns like:
        for item in items:
            model = torch.load('model.pt')
            result = model(item)
    """
    loop_var = draw(var_name_strategy)
    iterable = draw(iterable_strategy)
    model_load = draw(model_load_strategy)
    
    code = f"""
import torch
import joblib
import pickle
import keras
import tf

def process({iterable}):
    results = []
    for {loop_var} in {iterable}:
        model = {model_load}
        result = model({loop_var})
        results.append(result)
    return results
"""
    return code


# Feature: ecocode, Property 13: Model Loading in Loop Detection
@settings(max_examples=100)
@given(model_loading_in_loop_code_strategy())
def test_property_13_model_loading_in_loop_detection(source_code: str):
    """Property 13: Model Loading in Loop Detection.
    
    *For any* Python source code containing a model load call (torch.load,
    load_model, etc.) inside a loop, the Pattern_Analyzer SHALL detect
    at least one MODEL_LOADING_IN_LOOP issue.
    
    **Validates: Requirements 3.1**
    """
    analyzer = PatternAnalyzer()
    issues = analyzer.analyze(source_code, Path("test.py"))
    
    # Filter for model loading in loop issues
    ml_load_issues = [
        issue for issue in issues
        if issue.issue_type == MLIssueType.MODEL_LOADING_IN_LOOP
    ]
    
    # Property 13: Model loads in loops must be detected
    assert len(ml_load_issues) >= 1, (
        f"Expected at least 1 MODEL_LOADING_IN_LOOP issue, got {len(ml_load_issues)}. "
        f"Code:\n{source_code}"
    )
    
    # Verify issue structure
    for issue in ml_load_issues:
        assert issue.line_number > 0, "Issue must have valid line number"
        assert issue.description, "Issue must have description"
        assert "load" in issue.description.lower() or "model" in issue.description.lower(), \
            "Description should mention model loading"
