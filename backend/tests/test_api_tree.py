def test_tree_contains_all_persons_and_families(client, make_person):
    father, child = make_person("Vater"), make_person("Kind")
    client.post("/api/families", json={"partner1_id": father, "children": [{"child_id": child}]})

    body = client.get("/api/tree").json()
    assert [p["id"] for p in body["persons"]] == [father, child]
    assert len(body["families"]) == 1
    assert body["families"][0]["children"][0]["child_id"] == child


def test_empty_tree(client):
    assert client.get("/api/tree").json() == {"persons": [], "families": []}
