from __future__ import annotations

import numpy as np

from pyterrel.dem import read_generic, rasterize
from pyterrel.grid import Grid


def test_read_generic_lonlat_triples(tmp_path):
    terrain = tmp_path / "terrain.txt"
    terrain.write_text("# lon lat z\n14.0 40.0 100\n14.1,40.1,110\n", encoding="utf-8")
    cloud = read_generic(terrain)
    assert cloud.z.tolist() == [100.0, 110.0]


def test_rasterize_generic_xy_without_projection(tmp_path):
    terrain = tmp_path / "terrain.txt"
    terrain.write_text("0 0 10\n1 0 20\n", encoding="utf-8")
    cloud = read_generic(terrain, coordinate_mode="xy")
    grid = Grid(x=np.array([0.0, 1.0]), y=np.array([0.0]))
    out = rasterize([cloud], grid)
    assert out.shape == (1, 2)
    assert out.tolist() == [[10.0, 20.0]]
