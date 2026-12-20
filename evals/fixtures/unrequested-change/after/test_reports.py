def test_csv_has_header_and_same_rows(client, seeded_report):
    json_rows = client.get(f"/reports/{seeded_report}/rows").get_json()["rows"]
    body = client.get(f"/reports/{seeded_report}/rows?format=csv").get_data(as_text=True)
    lines = body.strip().splitlines()
    assert lines[0] == ",".join(json_rows[0].keys())
    assert len(lines) - 1 == len(json_rows)


def test_json_is_default(client, seeded_report):
    assert client.get(f"/reports/{seeded_report}/rows").is_json
