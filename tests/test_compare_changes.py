class MockObj:
    name = "old"
    age = 30


def test_basic_compare(db):
    changes = db.compare_changes(MockObj(), {"name": "new", "age": 30, "missing": 1})
    # name 变了，age 没变，missing 不存在于对象上
    assert changes == {"name": ("old", "new")}


def test_ignore_fields(db):
    changes = db.compare_changes(MockObj(), {"name": "new"}, ignore_fields={"name"})
    assert changes == {}


def test_protect_rules_block_update(db):
    changes = db.compare_changes(
        MockObj(), {"name": "new"}, protect_rules={"name": lambda old, new: False}
    )
    assert changes == {}


def test_type_unification_str_to_int(db):
    # 数据库值是 int，传入数字字符串，应统一成 int 对比
    changes = db.compare_changes(MockObj(), {"age": "31"})
    assert changes == {"age": (30, 31)}


def test_no_change_returns_empty(db):
    changes = db.compare_changes(MockObj(), {"name": "old", "age": 30})
    assert changes == {}
