"""Sample clean code with no efficiency issues."""
import numpy as np

def efficient_matrix_multiply(a, b):
    """Efficient matrix multiplication using NumPy."""
    return np.matmul(a, b)

def process_data_efficiently(items, config):
    """Efficient processing with computation outside loop."""
    import math
    threshold = math.sqrt(config['base']) * config['multiplier']
    return [item for item in items if item > threshold]

def predict_all_efficiently(model, image_paths):
    """Efficient batch prediction with model loaded once."""
    images = [load_image(path) for path in image_paths]
    return model(images)

def load_image(path):
    """Placeholder for image loading."""
    return None
