from app.seed_demo import DEMO_ROWS, stable_id


def test_demo_seed_data_is_fictional_and_deterministic():
    assert set(DEMO_ROWS) == {"lahore", "karachi", "islamabad"}
    assert stable_id("lahore/case") == stable_id("lahore/case")
    assert stable_id("lahore/case") != stable_id("karachi/case")
    assert all("Fictional" in row["summary"] for row in DEMO_ROWS.values())
    assert all(row["evidence"][2].startswith("PT-") for row in DEMO_ROWS.values())
