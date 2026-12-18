import hashlib
import math
import sys
from pathlib import Path

for name in sys.argv[1:]:
    data = Path(name).read_bytes().strip()
    n = 8
    alphabet = set(b"01234567")
    assert set(data) <= alphabet
    windows = [data[i:i+n] for i in range(len(data)-n+1)]
    hits = [s for s in windows if set(s) == alphabet]
    unique = len(set(hits))
    assert unique == math.factorial(n), (name, unique)
    print(name, "length", len(data), "unique", unique, "repeats", len(hits)-unique, "sha256", hashlib.sha256(data).hexdigest())
