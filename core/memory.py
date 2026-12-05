"""RAM measurement written by hand (recursive sys.getsizeof, no pympler)."""
import sys

MB = 1024 * 1024


def deep_sizeof(obj, seen=None):
    """Size in bytes of an object and everything it references (each object once)."""
    if seen is None:
        seen = set()
    oid = id(obj)
    if oid in seen:
        return 0
    seen.add(oid)
    size = sys.getsizeof(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            size += deep_sizeof(k, seen) + deep_sizeof(v, seen)
    elif isinstance(obj, (list, tuple, set, frozenset)):
        for item in obj:
            size += deep_sizeof(item, seen)
    return size


def matrix_ram(matrix):
    """A matrix is its object header + its contiguous numeric buffer.
    Row/column labels are the shared vocabulary / document list (stored once)."""
    return sys.getsizeof(matrix) + sys.getsizeof(matrix.data)


def to_mb(n_bytes):
    return n_bytes / MB
