"""Sample code with redundant computation inside loops."""
import math

def process_data(items, config):
    """Loop with redundant computation."""
    results = []
    for item in items:
        # This computation doesn't depend on item
        threshold = math.sqrt(config['base']) * config['multiplier']
        if item > threshold:
            results.append(item)
    return results
