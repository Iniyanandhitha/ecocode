"""Sample code with ML model loading inside loops."""
import torch

def predict_all(image_paths):
    """Inefficient model loading in loop."""
    results = []
    for path in image_paths:
        # Model loaded on every iteration - very inefficient!
        model = torch.load('model.pt')
        image = load_image(path)
        result = model(image)
        results.append(result)
    return results

def load_image(path):
    """Placeholder for image loading."""
    return None
