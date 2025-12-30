# Green Coding Best Practices

## Overview
This steering file guides the Kiro agent to prioritize energy efficiency and sustainability when reviewing or generating Python code.

## Rules

### Loop Optimization
- Always suggest NumPy vectorization for nested loops over arrays
- Flag loop-invariant computations that can be hoisted outside loops
- Recommend batching for single-item processing patterns

### ML Model Efficiency
- Never load ML models inside loops - load once and reuse
- Always batch inference calls when processing multiple items
- Ensure model outputs are used - flag discarded computations

### Code Review Priorities
1. HIGH: Model loading in loops (100-1000x performance impact)
2. HIGH: Unbatched inference (5-50x performance impact)
3. HIGH: Nested vectorizable loops (10-100x performance impact)
4. MEDIUM: Redundant computations (2-5x performance impact)
5. MEDIUM: Unbatched iterations (2-10x performance impact)

### Carbon Awareness
- When suggesting refactors, always mention estimated carbon savings
- Prioritize fixes with highest environmental impact first
- Use EcoCode's Green Score as the primary efficiency metric
