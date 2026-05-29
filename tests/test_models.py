from app.models import Project, ResourceType, Entry, EntryProject


def test_project_defaults():
    p = Project()
    assert p.id == 0
    assert p.name == ""
    assert p.description is None
    assert p.sort_order == 0


def test_project_with_values():
    p = Project(id=1, name="Test", description="Desc", sort_order=2)
    assert p.id == 1
    assert p.name == "Test"
    assert p.description == "Desc"
    assert p.sort_order == 2


def test_resource_type_defaults():
    rt = ResourceType()
    assert rt.id == 0
    assert rt.name == ""


def test_entry_defaults():
    e = Entry()
    assert e.id == 0
    assert e.entry_key == ""
    assert e.value == ""
    assert e.resource_type_id == 0
    assert e.notes is None
    assert e.environment == "测试"


def test_entry_with_values():
    e = Entry(id=1, entry_key="key", value="val", resource_type_id=2, notes="note", environment="生产")
    assert e.entry_key == "key"
    assert e.value == "val"
    assert e.resource_type_id == 2
    assert e.notes == "note"
    assert e.environment == "生产"


def test_entry_project():
    ep = EntryProject(entry_id=1, project_id=2, sort_order=3)
    assert ep.entry_id == 1
    assert ep.project_id == 2
    assert ep.sort_order == 3
