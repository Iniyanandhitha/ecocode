"""Property-based tests for FileWatcher.

Tests the following correctness properties:
- Property 1: Python File Filtering - Only .py files trigger analysis

**Validates: Requirements 1.1, 1.2**
"""

from pathlib import Path

from hypothesis import given, settings, strategies as st

from ecocode.watcher import is_python_file


# Strategy for generating file extensions
# Include common extensions and edge cases
python_extensions = [".py"]
non_python_extensions = [
    ".txt", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".hpp",
    ".rb", ".go", ".rs", ".swift", ".kt", ".scala", ".php",
    ".html", ".css", ".json", ".xml", ".yaml", ".yml", ".md",
    ".pyc", ".pyo", ".pyw", ".pyi", ".pyx",  # Python-related but not .py
    ".python", ".py3", ".py2",  # Similar but not .py
    "", ".PY", ".Py", ".pY",  # Case variations (should be handled)
]

# Strategy for generating file names
filename_strategy = st.text(
    alphabet=st.characters(
        whitelist_categories=("L", "N"),  # Letters and numbers
        whitelist_characters="_-",
    ),
    min_size=1,
    max_size=50,
)


# Feature: ecocode, Property 1: Python File Filtering
@settings(max_examples=100)
@given(filename_strategy)
def test_property_1_python_files_detected(filename: str):
    """Property 1: Python File Filtering (positive case).
    
    *For any* file path with a .py extension, the is_python_file function
    SHALL return True, indicating the file should trigger analysis.
    
    **Validates: Requirements 1.1**
    """
    # Create a path with .py extension
    path = Path(f"/some/dir/{filename}.py")
    
    assert is_python_file(path) is True, \
        f"File with .py extension should be detected as Python: {path}"


@settings(max_examples=100)
@given(filename_strategy)
def test_property_1_python_files_case_insensitive(filename: str):
    """Property 1: Python File Filtering (case insensitivity).
    
    *For any* file path with a .PY, .Py, or .pY extension (case variations),
    the is_python_file function SHALL return True.
    
    **Validates: Requirements 1.1**
    """
    # Test various case combinations
    for ext in [".PY", ".Py", ".pY"]:
        path = Path(f"/some/dir/{filename}{ext}")
        assert is_python_file(path) is True, \
            f"File with {ext} extension should be detected as Python: {path}"


@settings(max_examples=100)
@given(
    filename_strategy,
    st.sampled_from(non_python_extensions),
)
def test_property_1_non_python_files_ignored(filename: str, extension: str):
    """Property 1: Python File Filtering (negative case).
    
    *For any* file path without a .py extension, the is_python_file function
    SHALL return False, indicating the file should NOT trigger analysis.
    
    **Validates: Requirements 1.2**
    """
    # Skip if extension happens to be .py (case insensitive)
    if extension.lower() == ".py":
        return
    
    path = Path(f"/some/dir/{filename}{extension}")
    
    assert is_python_file(path) is False, \
        f"File with {extension} extension should NOT be detected as Python: {path}"


@settings(max_examples=100)
@given(filename_strategy)
def test_property_1_similar_extensions_not_python(filename: str):
    """Property 1: Python File Filtering (similar extensions).
    
    *For any* file path with extensions similar to .py but not exactly .py
    (like .pyc, .pyo, .pyw, .pyi, .pyx, .python), the is_python_file function
    SHALL return False.
    
    **Validates: Requirements 1.2**
    """
    similar_extensions = [".pyc", ".pyo", ".pyw", ".pyi", ".pyx", ".python", ".py3", ".py2"]
    
    for ext in similar_extensions:
        path = Path(f"/some/dir/{filename}{ext}")
        assert is_python_file(path) is False, \
            f"File with {ext} extension should NOT be detected as Python: {path}"


def test_property_1_empty_extension_not_python():
    """Property 1: Python File Filtering (no extension).
    
    Files without any extension SHALL NOT be detected as Python files.
    
    **Validates: Requirements 1.2**
    """
    path = Path("/some/dir/filename")
    assert is_python_file(path) is False, \
        "File without extension should NOT be detected as Python"


def test_property_1_hidden_python_files():
    """Property 1: Python File Filtering (hidden files).
    
    Hidden Python files (starting with .) SHALL still be detected as Python.
    
    **Validates: Requirements 1.1**
    """
    path = Path("/some/dir/.hidden_file.py")
    assert is_python_file(path) is True, \
        "Hidden Python file should be detected as Python"


def test_property_1_deeply_nested_python_files():
    """Property 1: Python File Filtering (nested paths).
    
    Python files in deeply nested directories SHALL be detected.
    
    **Validates: Requirements 1.1**
    """
    path = Path("/a/very/deeply/nested/directory/structure/file.py")
    assert is_python_file(path) is True, \
        "Deeply nested Python file should be detected as Python"
