from ems import auth


def test_hash_and_verify_round_trip():
    stored = auth.hash_password("s3cret!")
    assert auth.is_hashed(stored)
    assert auth.verify_password("s3cret!", stored)
    assert not auth.verify_password("wrong", stored)


def test_legacy_plain_text_passwords_still_verify():
    assert not auth.is_hashed("123456")
    assert auth.verify_password("123456", "123456")
    assert not auth.verify_password("1234567", "123456")


def test_malformed_hash_is_rejected():
    assert not auth.verify_password("anything", "$2b$12$not-a-real-hash")


def test_authenticate_upgrades_plain_text_password(monkeypatch):
    row = {"User_id": 7, "Username": "emp1", "Password": "123456", "Login_type": 3, "Emp_id": 1011, "Manager_id": None}
    executed = []
    monkeypatch.setattr(auth.db, "fetch_one", lambda sql, params: row)
    monkeypatch.setattr(auth.db, "execute", lambda sql, params: executed.append(params))

    user = auth.authenticate("  emp1 ", "123456")

    assert user == auth.User(user_id=7, username="emp1", role=auth.Role.EMPLOYEE, emp_id=1011)
    assert len(executed) == 1
    new_hash, user_id = executed[0]
    assert user_id == 7 and auth.verify_password("123456", new_hash)


def test_authenticate_rejects_bad_credentials(monkeypatch):
    monkeypatch.setattr(auth.db, "fetch_one", lambda sql, params: None)
    assert auth.authenticate("nobody", "x") is None
    assert auth.authenticate("", "") is None
