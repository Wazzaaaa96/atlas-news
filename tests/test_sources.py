import pytest
from pipeline.sources import load_sources
from pipeline.models import REGIONS


def test_real_sources_file_loads():
    srcs = load_sources("sources.yaml")
    regional = [s for s in srcs if s.region]
    assert all(s.region in REGIONS for s in regional)
    for r in REGIONS:
        assert sum(1 for s in regional if s.region == r) >= 3, r
    assert {s.sector for s in srcs if s.sector} >= {"ai", "markets", "students", "health", "science", "renewables"}


def test_unknown_region_raises(tmp_path):
    p = tmp_path / "s.yaml"
    p.write_text("regions:\n  mars:\n    - {name: X, url: 'http://x'}\n")
    with pytest.raises(ValueError):
        load_sources(str(p))
