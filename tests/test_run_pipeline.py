import pandas as pd
import pytest

from pipeline.run_pipeline import save_outputs, validate


def test_validate_raises_on_empty_table():
    with pytest.raises(ValueError):
        validate(pd.DataFrame())


def test_save_outputs_writes_files(tmp_path):
    pytest.importorskip("pyarrow")
    df = pd.DataFrame({"team": ["KC"], "cover_margin": [7.0]})
    paths = save_outputs(df, df, tmp_path)
    assert all(path.exists() for path in paths.values())