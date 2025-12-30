# Implementation Plan: EcoCode

## Overview

This implementation plan breaks down EcoCode into incremental coding tasks. Each task builds on previous work, starting with core data models and progressing through pattern detection, scoring, refactoring suggestions, and output formatting. Property-based tests are included as optional sub-tasks to validate correctness properties.

## Tasks

- [x] 1. Set up project structure and core data models
  - Create project directory structure with `src/ecocode/` and `tests/`
  - Set up `pyproject.toml` with dependencies (hypothesis, watchdog)
  - Define core enums: `IssueCategory`, `LoopIssueType`, `MLIssueType`, `Severity`
  - Define dataclasses: `Issue`, `ScoreBreakdown`, `RefactorPlan`, `AnalysisResult`, `FileEvent`
  - _Requirements: 2.4, 3.4, 4.5, 5.2_

- [x] 2. Implement ScoreCalculator
  - [x] 2.1 Implement score calculation logic
    - Create `ScoreCalculator` class with `calculate(issues: list[Issue]) -> ScoreBreakdown`
    - Implement severity weights: high=20, medium=10, low=5
    - Start with base score 100, subtract penalties, cap at 0 minimum
    - Track individual issue contributions in breakdown
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

  - [x] 2.2 Write property tests for ScoreCalculator
    - **Property 3: Green Score Range Invariant** - Score always in [0, 100]
    - **Property 4: Perfect Score for Clean Code** - Empty issues gives 100
    - **Property 5: Score Determinism** - Same issues produce same score
    - **Property 6: Severity Impact Ordering** - Higher severity = higher penalty
    - **Property 7: Score Breakdown Consistency** - Penalties + score = 100
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5**

- [x] 3. Implement Pattern Analyzer foundation
  - [x] 3.1 Create PatternAnalyzer base structure
    - Create `PatternAnalyzer` class with `analyze(source_code: str, file_path: Path) -> list[Issue]`
    - Implement AST parsing with error handling for syntax errors
    - Create `PatternDetector` protocol for extensible detectors
    - Implement detector registration mechanism
    - _Requirements: 2.1, 2.2, 2.3, 3.1, 3.2, 3.3_

  - [x] 3.2 Write property test for Issue structure
    - **Property 2: Issue Structure Completeness** - All issues have required fields
    - **Validates: Requirements 2.4, 3.4**

- [x] 4. Implement Loop Pattern Detectors
  - [x] 4.1 Implement NestedLoopDetector
    - Create detector for nested for-loops over arrays/lists
    - Detect patterns like `for i in arr: for j in arr2:`
    - Check for NumPy array operations inside nested loops
    - Return issues with NESTED_VECTORIZABLE type and HIGH severity
    - _Requirements: 2.1_

  - [x] 4.2 Implement RedundantComputationDetector
    - Create detector for loop-invariant expressions
    - Analyze loop body for expressions not depending on loop variable
    - Return issues with REDUNDANT_COMPUTATION type and MEDIUM severity
    - _Requirements: 2.2_

  - [x] 4.3 Implement UnbatchedIterationDetector
    - Create detector for single-item processing in loops
    - Detect patterns processing one item at a time that could batch
    - Return issues with UNBATCHED_ITERATION type and MEDIUM severity
    - _Requirements: 2.3_

  - [x] 4.4 Write property tests for loop detectors
    - **Property 11: Nested Loop Detection** - Nested array loops are detected
    - **Property 12: Redundant Computation Detection** - Loop-invariant code detected
    - **Validates: Requirements 2.1, 2.2**

- [x] 5. Implement ML Pattern Detectors
  - [x] 5.1 Implement ModelLoadingDetector
    - Create detector for model load calls in loops
    - Detect torch.load, tf.keras.models.load_model, joblib.load patterns
    - Return issues with MODEL_LOADING_IN_LOOP type and HIGH severity
    - _Requirements: 3.1_

  - [x] 5.2 Implement UnbatchedInferenceDetector
    - Create detector for single-item inference calls in loops
    - Detect model.predict(), model.forward(), model() calls in loops
    - Return issues with UNBATCHED_INFERENCE type and HIGH severity
    - _Requirements: 3.2_

  - [x] 5.3 Implement UnusedOutputDetector
    - Create detector for discarded model outputs
    - Detect model calls where return value is not assigned or used
    - Return issues with UNUSED_MODEL_OUTPUT type and MEDIUM severity
    - _Requirements: 3.3_

  - [x] 5.4 Write property tests for ML detectors
    - **Property 13: Model Loading in Loop Detection** - Model loads in loops detected
    - **Validates: Requirements 3.1**

- [x] 6. Checkpoint - Core analysis working
  - Ensure all pattern detectors are registered with PatternAnalyzer
  - Ensure ScoreCalculator integrates with detected issues
  - Ensure all tests pass, ask the user if questions arise

- [x] 7. Implement RefactorPlanner
  - [x] 7.1 Implement refactor plan generation
    - Create `RefactorPlanner` class with `generate_plan(issue: Issue, source_code: str) -> RefactorPlan`
    - Implement plan templates for each issue type
    - Generate suggested code transformations
    - Calculate estimated time and carbon savings
    - _Requirements: 5.1, 5.2, 5.3, 5.4_

  - [x] 7.2 Implement plan prioritization
    - Create `prioritize_plans(plans: list[RefactorPlan]) -> list[RefactorPlan]`
    - Sort by priority (high severity issues first)
    - Assign priority numbers (1 = highest)
    - _Requirements: 5.5_

  - [x] 7.3 Write property tests for RefactorPlanner
    - **Property 8: RefactorPlan Completeness** - All plans have required fields
    - **Property 9: RefactorPlan Priority Ordering** - Plans sorted by priority
    - **Property 14: One RefactorPlan Per Issue** - Plan count equals issue count
    - **Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5**

- [x] 8. Implement Reporter
  - [x] 8.1 Implement JSON output
    - Create `Reporter` class with `to_json(result: AnalysisResult) -> str`
    - Serialize all fields including nested objects
    - Ensure valid JSON output
    - _Requirements: 6.4_

  - [x] 8.2 Implement console output
    - Create `to_console(result: AnalysisResult) -> str`
    - Format Green Score prominently with color indicators
    - List issues with locations and severities
    - Present refactor plans in priority order
    - _Requirements: 6.1, 6.2, 6.3, 6.5_

  - [x] 8.3 Write property tests for Reporter
    - **Property 10: JSON Round-Trip Consistency** - Serialize/deserialize preserves data
    - **Validates: Requirements 6.4**

- [x] 9. Implement FileWatcher
  - [x] 9.1 Implement file monitoring
    - Create `FileWatcher` class using watchdog library
    - Implement `start(directory: Path)` and `stop()` methods
    - Implement `on_file_saved(callback)` for event registration
    - Filter for `.py` files only
    - _Requirements: 1.1, 1.2_

  - [x] 9.2 Implement analysis queue
    - Add queue for pending file analysis
    - Handle file access errors gracefully
    - Log errors and continue monitoring
    - _Requirements: 1.3, 1.4_

  - [x] 9.3 Write property tests for FileWatcher
    - **Property 1: Python File Filtering** - Only .py files trigger analysis
    - **Validates: Requirements 1.1, 1.2**

- [x] 10. Implement EcoCode Auditor orchestration
  - [x] 10.1 Create main EcoCodeAuditor class
    - Wire together FileWatcher, PatternAnalyzer, ScoreCalculator, RefactorPlanner, Reporter
    - Implement `analyze_file(path: Path) -> AnalysisResult`
    - Implement `start_monitoring(directory: Path)`
    - _Requirements: 1.1, 6.1, 6.2, 6.3_

  - [x] 10.2 Create CLI entry point
    - Create `__main__.py` with argparse
    - Support `--watch <directory>` for monitoring mode
    - Support `--analyze <file>` for single file analysis
    - Output results to console and optionally to JSON file
    - _Requirements: 6.4, 6.5_

- [x] 11. Final checkpoint - Full integration
  - Ensure all components work together end-to-end
  - Test with sample Python files containing various patterns
  - Ensure all tests pass, ask the user if questions arise

## Notes

- All tasks including property tests are required
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties using Hypothesis
- Unit tests validate specific examples and edge cases
