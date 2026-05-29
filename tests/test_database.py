from app.database import DatabaseHelper
from app.models import Project, ResourceType, Entry


def test_initialize_creates_tables(db):
    types = db.get_all_resource_types()
    assert len(types) >= 3  # 账号、地址、配置


def test_insert_and_get_project(db):
    p = Project(name="TestProject", description="A test project")
    pid = db.insert_project(p)
    assert pid > 0
    got = db.get_project_by_id(pid)
    assert got is not None
    assert got.name == "TestProject"
    assert got.description == "A test project"


def test_get_all_projects(db):
    db.insert_project(Project(name="A"))
    db.insert_project(Project(name="B"))
    projects = db.get_all_projects()
    assert len(projects) >= 2


def test_update_project(db):
    pid = db.insert_project(Project(name="Old"))
    db.update_project(Project(id=pid, name="New", sort_order=1))
    got = db.get_project_by_id(pid)
    assert got.name == "New"


def test_delete_project(db):
    pid = db.insert_project(Project(name="DeleteMe"))
    assert db.delete_project(pid) is True
    assert db.get_project_by_id(pid) is None


def test_resource_type_crud(db):
    rtid = db.insert_resource_type("测试类型")
    assert rtid > 0
    types = db.get_all_resource_types()
    assert any(t.name == "测试类型" for t in types)
    db.delete_resource_type(rtid)
    types = db.get_all_resource_types()
    assert not any(t.id == rtid for t in types)


def test_insert_and_get_entry(db):
    rtid = db.get_all_resource_types()[0].id
    eid = db.insert_entry(Entry(entry_key="mykey", value="myval", resource_type_id=rtid))
    assert eid > 0
    got = db.get_entry_by_id(eid)
    assert got is not None
    assert got.entry_key == "mykey"
    assert got.value == "myval"


def test_update_entry(db):
    rtid = db.get_all_resource_types()[0].id
    eid = db.insert_entry(Entry(entry_key="old", value="oldval", resource_type_id=rtid))
    db.update_entry(Entry(id=eid, entry_key="new", value="newval", resource_type_id=rtid))
    got = db.get_entry_by_id(eid)
    assert got.entry_key == "new"
    assert got.value == "newval"


def test_delete_entry(db):
    rtid = db.get_all_resource_types()[0].id
    eid = db.insert_entry(Entry(entry_key="del", value="del", resource_type_id=rtid))
    assert db.delete_entry(eid) is True
    assert db.get_entry_by_id(eid) is None


def test_entry_project_association(db):
    rtid = db.get_all_resource_types()[0].id
    pid = db.insert_project(Project(name="Proj"))
    eid = db.insert_entry(Entry(entry_key="k", value="v", resource_type_id=rtid))
    db.set_entry_projects(eid, [pid])
    pids = db.get_project_ids_for_entry(eid)
    assert pid in pids


def test_get_entries_by_project(db):
    rtid = db.get_all_resource_types()[0].id
    pid = db.insert_project(Project(name="Proj"))
    eid1 = db.insert_entry(Entry(entry_key="a", value="1", resource_type_id=rtid))
    eid2 = db.insert_entry(Entry(entry_key="b", value="2", resource_type_id=rtid))
    db.set_entry_projects(eid1, [pid])
    db.set_entry_projects(eid2, [pid])
    entries = db.get_entries_by_project(pid)
    assert len(entries) == 2


def test_search_entries(db):
    rtid = db.get_all_resource_types()[0].id
    db.insert_entry(Entry(entry_key="findme", value="val", resource_type_id=rtid))
    db.insert_entry(Entry(entry_key="other", value="val", resource_type_id=rtid))
    results = db.search_entries("find")
    assert len(results) == 1
    assert results[0].entry_key == "findme"


def test_settings(db):
    db.set_setting("key1", "value1")
    assert db.get_setting("key1") == "value1"
    db.set_setting("key1", "value2")
    assert db.get_setting("key1") == "value2"
    assert db.get_setting("nonexistent") is None


def test_environment_filter(db):
    rtid = db.get_all_resource_types()[0].id
    pid = db.insert_project(Project(name="Proj"))
    e1 = db.insert_entry(Entry(entry_key="a", value="1", resource_type_id=rtid, environment="测试"))
    e2 = db.insert_entry(Entry(entry_key="b", value="2", resource_type_id=rtid, environment="生产"))
    db.set_entry_projects(e1, [pid])
    db.set_entry_projects(e2, [pid])

    test_entries = db.get_entries_by_project(pid, environment="测试")
    assert len(test_entries) == 1
    assert test_entries[0].environment == "测试"

    prod_entries = db.get_entries_by_project(pid, environment="生产")
    assert len(prod_entries) == 1
    assert prod_entries[0].environment == "生产"

    all_entries = db.get_entries_by_project(pid)
    assert len(all_entries) == 2


def test_environment_search(db):
    rtid = db.get_all_resource_types()[0].id
    db.insert_entry(Entry(entry_key="k1", value="v1", resource_type_id=rtid, environment="测试"))
    db.insert_entry(Entry(entry_key="k2", value="v2", resource_type_id=rtid, environment="生产"))
    results = db.search_entries("k", environment="测试")
    assert len(results) == 1
    assert results[0].environment == "测试"
