# Design Document: EcoCode

## Overview

EcoCode is an AI-powered Python code auditor that monitors files for inefficient patterns and provides actionable sustainability insights. The system uses a modular architecture with distinct components for file watching, pattern analysis, scoring, and refactoring suggestions.

The design prioritizes:
- **Extensibility**: New pattern detectors can be added without modifying core logic
- **Accuracy**: AST-based analysis ensures reliable pattern detection
- **Actionability**: Every detected issue comes with a concrete refactoring suggestion

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        EcoCode Auditor                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐    ┌──────────────────┐    ┌──────────────┐  │
│  │ File Watcher │───▶│ Pattern Analyzer │───▶│   Reporter   │  │
│  └──────────────┘    └──────────────────┘    └──────────────┘  │
│         │                    │                      │          │
│         │                    ▼                      │          │
│         │           ┌──────────────────┐            │          │
│         │           │ Score Calculator │────────────┘          │
│         │           └──────────────────┘                       │
│         │                    │                                 │
│         │                    ▼                                 │
│         │           ┌──────────────────┐                       │
│         └──────────▶│ Refactor Planner │                       │
│                     └──────────────────┘                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **File Watcher** detects Python file saves and queues them for analysis
2. **Pattern Analyzer** parses the file AST and runs pattern detectors
3. **Score Calculator** computes the Green Score from detected issues
4. **Refactor Planner** generates improvement suggestions for each issue
5. **Reporter** formats and outputs the complete analysis results

## Components and Interfaces

### FileWatcher

Monitors a directory for Python file changes using filesystem events.

```python
@dataclass
class FileEvent:
    path: Path
    event_type: str  # "saved", "created", "modified"
    timestamp: datetime

class FileWatcher(Protocol):
    def start(self, directory: Path) -> None:
        """Start watching the specified directory."""
        ...
    
    def stop(self) -> None:
        """Stop watching and clean up resources."""
        ...
    
    def on_file_saved(self, callback: Callable[[FileEvent], None]) -> None:
        """Register a callback for file save events."""
        ...
    
    def is_python_file(self, path: Path) -> bool:
        """Check if the file is a Python file (.py extension)."""
        ...
```

### PatternAnalyzer

Analyzes Python source code to detect inefficient patterns using AST traversal.

```python
@dataclass
class Issue:
    issue_id: str
    category: str  # "inefficient_loop" or "heavy_ml_call"
    issue_type: str  # specific pattern type
    line_number: int
    column: int
    code_snippet: str
    severity: str  # "low", "medium", "high"
    description: str

class PatternAnalyzer(Protocol):
    def analyze(self, source_code: str, file_path: Path) -> list[Issue]:
        """Analyze source code and return detected issues."""
        ...
    
    def register_detector(self, detector: PatternDetector) -> None:
        """Register a new pattern detector."""
        ...

class PatternDetector(Protocol):
    def detect(self, ast_tree: ast.AST, source_code: str) -> list[Issue]:
        """Detect specific patterns in the AST."""
        ...
    
    @property
    def category(self) -> str:
        """Return the category of issues this detector finds."""
        ...
```

### Pattern Detectors

#### LoopPatternDetector

Detects inefficient loop patterns:

| Pattern | Detection Method | Severity |
|---------|-----------------|----------|
| Nested loops over arrays | Detect `for` loops with NumPy array iteration that could use vectorization | High |
| Redundant computation in loop | Detect expressions in loop body that don't depend on loop variable | Medium |
| Unbatched iteration | Detect loops processing items one-by-one that could be batched | Medium |

#### MLCallDetector

Detects heavy ML model operations:

| Pattern | Detection Method | Severity |
|---------|-----------------|----------|
| Model loading in loop | Detect model load calls (torch.load, tf.keras.models.load_model, etc.) inside loops | High |
| Unbatched inference | Detect model.predict/forward calls in loops without batching | High |
| Unused model outputs | Detect model calls where return value is not used or partially used | Medium |

### ScoreCalculator

Computes the Green Score based on detected issues.

```python
@dataclass
class ScoreBreakdown:
    total_score: int  # 0-100
    loop_penalty: int
    ml_penalty: int
    issue_contributions: list[tuple[str, int]]  # (issue_id, penalty)

class ScoreCalculator(Protocol):
    def calculate(self, issues: list[Issue]) -> ScoreBreakdown:
        """Calculate Green Score from issues."""
        ...

# Scoring weights
SEVERITY_WEIGHTS = {
    "low": 5,
    "medium": 10,
    "high": 20
}
```

**Scoring Algorithm:**
1. Start with base score of 100
2. For each issue, subtract `SEVERITY_WEIGHTS[severity]`
3. Cap minimum score at 0
4. Track individual contributions for breakdown

### RefactorPlanner

Generates refactoring suggestions for detected issues.

```python
@dataclass
class RefactorPlan:
    issue_id: str
    original_code: str
    suggested_code: str
    explanation: str
    estimated_time_savings: str  # e.g., "2-5x faster"
    estimated_carbon_savings: str  # e.g., "~40% reduction"
    priority: int  # 1 = highest priority

class RefactorPlanner(Protocol):
    def generate_plan(self, issue: Issue, source_code: str) -> RefactorPlan:
        """Generate a refactoring plan for an issue."""
        ...
    
    def prioritize_plans(self, plans: list[RefactorPlan]) -> list[RefactorPlan]:
        """Sort plans by priority (highest impact first)."""
        ...
```

### Reporter

Formats and outputs analysis results.

```python
@dataclass
class AnalysisResult:
    file_path: Path
    green_score: ScoreBreakdown
    issues: list[Issue]
    refactor_plans: list[RefactorPlan]
    analysis_timestamp: datetime

class Reporter(Protocol):
    def to_json(self, result: AnalysisResult) -> str:
        """Format result as JSON."""
        ...
    
    def to_console(self, result: AnalysisResult) -> str:
        """Format result for human-readable console output."""
        ...
```

## Data Models

### Issue Categories and Types

```python
class IssueCategory(Enum):
    INEFFICIENT_LOOP = "inefficient_loop"
    HEAVY_ML_CALL = "heavy_ml_call"

class LoopIssueType(Enum):
    NESTED_VECTORIZABLE = "nested_vectorizable"
    REDUNDANT_COMPUTATION = "redundant_computation"
    UNBATCHED_ITERATION = "unbatched_iteration"

class MLIssueType(Enum):
    MODEL_LOADING_IN_LOOP = "model_loading_in_loop"
    UNBATCHED_INFERENCE = "unbatched_inference"
    UNUSED_MODEL_OUTPUT = "unused_model_output"

class Severity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
```

### Complete Issue Model

```python
@dataclass
class Issue:
    issue_id: str  # UUID
    category: IssueCategory
    issue_type: LoopIssueType | MLIssueType
    line_number: int
    column: int
    end_line_number: int
    end_column: int
    code_snippet: str
    severity: Severity
    description: str
    metadata: dict[str, Any]  # Pattern-specific data
```

### Analysis Result Model

```python
@dataclass
class AnalysisResult:
    file_path: Path
    source_hash: str  # SHA256 of analyzed source
    green_score: ScoreBreakdown
    issues: list[Issue]
    refactor_plans: list[RefactorPlan]
    analysis_timestamp: datetime
    analysis_duration_ms: int
```



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Python File Filtering

*For any* file path, the File_Watcher SHALL trigger analysis if and only if the file has a `.py` extension. Non-Python files must never trigger analysis.

**Validates: Requirements 1.1, 1.2**

### Property 2: Issue Structure Completeness

*For any* detected Issue (whether loop or ML pattern), the issue SHALL contain a valid line_number (> 0), a non-empty issue_type, and a severity from the set {low, medium, high}.

**Validates: Requirements 2.4, 3.4**

### Property 3: Green Score Range Invariant

*For any* list of Issues (including empty), the calculated Green Score SHALL be an integer in the range [0, 100].

**Validates: Requirements 4.1**

### Property 4: Perfect Score for Clean Code

*For any* analysis where zero issues are detected, the Score_Calculator SHALL return a Green Score of exactly 100.

**Validates: Requirements 4.3**

### Property 5: Score Determinism

*For any* list of Issues, calculating the Green Score multiple times SHALL produce identical results. The score is a pure function of the issues.

**Validates: Requirements 4.4**

### Property 6: Severity Impact Ordering

*For any* two Issues with different severities, the issue with higher severity SHALL contribute a greater penalty to the Green Score. Specifically: penalty(high) > penalty(medium) > penalty(low).

**Validates: Requirements 4.2**

### Property 7: Score Breakdown Consistency

*For any* ScoreBreakdown, the sum of all issue_contributions penalties plus the total_score SHALL equal 100. The breakdown must account for all score reductions.

**Validates: Requirements 4.5**

### Property 8: RefactorPlan Completeness

*For any* generated RefactorPlan, it SHALL contain non-empty values for: original_code, suggested_code, explanation, estimated_time_savings, and estimated_carbon_savings.

**Validates: Requirements 5.2, 5.3, 5.4**

### Property 9: RefactorPlan Priority Ordering

*For any* list of RefactorPlans returned by prioritize_plans(), the plans SHALL be sorted in ascending order by priority field (1 = highest priority comes first).

**Validates: Requirements 5.5, 6.3**

### Property 10: JSON Round-Trip Consistency

*For any* valid AnalysisResult, serializing to JSON and deserializing back SHALL produce an equivalent AnalysisResult object.

**Validates: Requirements 6.4**

### Property 11: Nested Loop Detection

*For any* Python source code containing a nested for-loop iterating over NumPy arrays or lists with array operations inside, the Pattern_Analyzer SHALL detect at least one NESTED_VECTORIZABLE issue.

**Validates: Requirements 2.1**

### Property 12: Redundant Computation Detection

*For any* Python source code containing a loop with an expression that does not depend on the loop variable, the Pattern_Analyzer SHALL detect at least one REDUNDANT_COMPUTATION issue.

**Validates: Requirements 2.2**

### Property 13: Model Loading in Loop Detection

*For any* Python source code containing a model load call (torch.load, load_model, etc.) inside a loop, the Pattern_Analyzer SHALL detect at least one MODEL_LOADING_IN_LOOP issue.

**Validates: Requirements 3.1**

### Property 14: One RefactorPlan Per Issue

*For any* detected Issue, the RefactorPlanner SHALL generate exactly one RefactorPlan. The number of plans equals the number of issues.

**Validates: Requirements 5.1**

## Error Handling

### File Access Errors

| Error Condition | Handling Strategy |
|----------------|-------------------|
| File not found | Log warning, skip file, continue monitoring |
| Permission denied | Log error with path, skip file, continue monitoring |
| File locked | Retry up to 3 times with exponential backoff, then skip |
| Encoding error | Attempt UTF-8, fall back to latin-1, log if both fail |

### Parse Errors

| Error Condition | Handling Strategy |
|----------------|-------------------|
| Syntax error in Python file | Return empty issue list, log parse error with line info |
| AST traversal error | Catch exception, log error, return partial results |

### Analysis Errors

| Error Condition | Handling Strategy |
|----------------|-------------------|
| Pattern detector throws | Catch exception, log error, continue with other detectors |
| Score calculation overflow | Cap at 0 (minimum score) |
| Refactor generation fails | Return plan with empty suggested_code, explanation noting failure |

## Testing Strategy

### Unit Tests

Unit tests verify specific examples and edge cases:

- **FileWatcher**: Test `.py` vs `.txt` vs `.python` extensions
- **PatternAnalyzer**: Test specific code snippets for each pattern type
- **ScoreCalculator**: Test boundary conditions (0 issues, max issues, mixed severities)
- **RefactorPlanner**: Test plan generation for each issue type
- **Reporter**: Test JSON validity and console output formatting

### Property-Based Tests

Property-based tests verify universal properties using the `hypothesis` library for Python.

**Configuration:**
- Minimum 100 iterations per property test
- Use `hypothesis.settings(max_examples=100)`
- Tag format: `# Feature: ecocode, Property N: <property_text>`

**Test Implementation Approach:**

1. **File Filtering Property**: Generate random file paths with various extensions, verify filtering logic
2. **Issue Structure Property**: Generate random issues, verify all required fields present
3. **Score Range Property**: Generate random issue lists, verify score in [0, 100]
4. **Score Determinism Property**: Generate issues, calculate score twice, verify equality
5. **Severity Ordering Property**: Generate issue pairs with different severities, verify penalty ordering
6. **JSON Round-Trip Property**: Generate AnalysisResult objects, serialize/deserialize, verify equality
7. **Pattern Detection Properties**: Generate code snippets with known patterns, verify detection

### Test File Organization

```
tests/
├── unit/
│   ├── test_file_watcher.py
│   ├── test_pattern_analyzer.py
│   ├── test_score_calculator.py
│   ├── test_refactor_planner.py
│   └── test_reporter.py
├── property/
│   ├── test_file_filtering_props.py
│   ├── test_score_props.py
│   ├── test_issue_props.py
│   ├── test_plan_props.py
│   └── test_serialization_props.py
└── fixtures/
    ├── sample_code/
    │   ├── nested_loops.py
    │   ├── redundant_computation.py
    │   ├── ml_in_loop.py
    │   └── clean_code.py
    └── expected_results/
```

### Property-Based Testing Library

Use **Hypothesis** for Python property-based testing:

```python
from hypothesis import given, strategies as st, settings

@settings(max_examples=100)
@given(st.lists(st.sampled_from(["low", "medium", "high"])))
def test_score_range_property(severities):
    # Feature: ecocode, Property 3: Green Score Range Invariant
    issues = [create_issue(severity=s) for s in severities]
    score = calculator.calculate(issues)
    assert 0 <= score.total_score <= 100
```
