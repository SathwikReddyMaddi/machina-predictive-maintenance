import hashlib
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

p = Path("nasa.zip")
if not p.exists():
    urllib.request.urlretrieve(
        "https://www.kaggle.com/api/v1/datasets/download/behrad3d/nasa-cmaps", p
    )
if (
    hashlib.sha256(p.read_bytes()).hexdigest()
    != "bb97bc5e283c38b869b227fcfda17772148113dd90b4d6fe0277864fd23e6c1a"
):
    raise ValueError("Archive changed")
Path("data").mkdir(exist_ok=True)
with zipfile.ZipFile(p) as z:
    for name, n in [("train", 20631), ("test", 13096), ("RUL", 100)]:
        x = np.loadtxt(z.open(f"CMaps/{name}_FD001.txt"))
        assert np.isfinite(x).all() and len(x) == n
        if n > 100:
            assert x.shape[1] == 26 and np.array_equal(
                np.unique(x[:, 0]), np.arange(1, 101)
            )
            for i in range(1, 101):
                c = x[x[:, 0] == i, 1]
                assert np.array_equal(c, np.arange(1, len(c) + 1))
        else:
            assert min(x) >= 0
        np.save("data/" + name, x)
