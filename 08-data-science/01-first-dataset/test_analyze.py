"""python -m pytest 08-data-science/01-first-dataset"""
import pandas as pd

import analyze


def test_demo_finds_planted_problems(tmp_path):
    df = analyze.demo()
    assert analyze.numeric_columns(df) == ["temp_c", "humidity"]      # millis مستبعد
    assert len(analyze.gaps(df)) == 1                                  # الكابل اللي تحيد
    assert sorted(analyze.outliers(df["temp_c"]).tolist()) == [14.5, 29.0, 30.0]
    assert analyze.main(["--demo", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "demo_temp_c.png").exists()


def test_logger_csv_with_nan(tmp_path):
    csv = tmp_path / "x_dht11.csv"
    csv.write_text("host_time,millis,temp_c,humidity\n"
                   "2026-01-01T10:00:00,1000,22.1,48\n"
                   "2026-01-01T10:00:02,3000,nan,nan\n"
                   "2026-01-01T10:00:04,5000,22.3,47\n")
    df = analyze.load(csv)
    assert analyze.summary(df, ["temp_c"]).loc["temp_c", "count"] == 2
    assert analyze.main([str(csv)]) == 0


def test_few_points_no_outliers():
    assert analyze.outliers(pd.Series([1.0, 50.0])).empty
