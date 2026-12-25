from src.db.models.data_change_log import DataChangeLog


def test_insert(db, session, test_movie_model):
    result = db.smart_update(
        session, test_movie_model, {"douban_id": 1, "title": "电影1"}, pk_field="douban_id"
    )
    assert result is True
    session.commit()

    movie = session.query(test_movie_model).filter(test_movie_model.douban_id == 1).first()
    assert movie is not None
    assert movie.title == "电影1"


def test_update(db, session, test_movie_model):
    db.smart_update(session, test_movie_model, {"douban_id": 1, "title": "电影1"}, pk_field="douban_id")
    session.commit()

    result = db.smart_update(
        session, test_movie_model, {"douban_id": 1, "title": "电影2"}, pk_field="douban_id"
    )
    assert result is True
    session.commit()

    movie = session.query(test_movie_model).filter(test_movie_model.douban_id == 1).first()
    assert movie.title == "电影2"


def test_skip_when_no_change(db, session, test_movie_model):
    db.smart_update(session, test_movie_model, {"douban_id": 1, "title": "电影1"}, pk_field="douban_id")
    session.commit()

    result = db.smart_update(
        session, test_movie_model, {"douban_id": 1, "title": "电影1"}, pk_field="douban_id"
    )
    assert result is False


def test_record_change_log_on_update(db, session, test_movie_model):
    db.smart_update(session, test_movie_model, {"douban_id": 1, "title": "电影1"}, pk_field="douban_id")
    session.commit()
    db.smart_update(session, test_movie_model, {"douban_id": 1, "title": "电影2"}, pk_field="douban_id")
    session.commit()

    logs = session.query(DataChangeLog).all()
    assert len(logs) == 1
    assert logs[0].table_name == "test_movie"
    assert logs[0].old_data == {"title": "电影1"}
    assert logs[0].new_data == {"title": "电影2"}


def test_no_change_log_on_skip(db, session, test_movie_model):
    db.smart_update(session, test_movie_model, {"douban_id": 1, "title": "电影1"}, pk_field="douban_id")
    session.commit()
    db.smart_update(session, test_movie_model, {"douban_id": 1, "title": "电影1"}, pk_field="douban_id")
    session.commit()

    logs = session.query(DataChangeLog).all()
    assert len(logs) == 0
