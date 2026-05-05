import pytest
import json
from unittest.mock import patch, MagicMock
import bank

@pytest.fixture
def mock_db():
    return {
        "users": {
            "giorgi": {
                "password": "123",
                "balance": 100.0,
                "transactions": []
            },
            "ana": {
                "password": "456",
                "balance": 50.0,
                "transactions": []
            }
        }
    }

def test_load_db_empty(tmp_path):
    db_file = tmp_path / "db.json"
    with patch("bank.DB_FILE", str(db_file)):
        db = bank.load_db()
        assert db == {"users": {}}

def test_register_success(mock_db):
    with patch("bank.load_db", return_value=mock_db), \
         patch("bank.save_db") as mock_save, \
         patch("builtins.input", return_value="new_user"), \
         patch("bank.getpass", return_value="pass123"):
        bank.register()
        assert "new_user" in mock_db["users"]
        mock_save.assert_called()

def test_register_existing_user(mock_db, capsys):
    with patch("bank.load_db", return_value=mock_db), \
         patch("builtins.input", return_value="giorgi"):
        bank.register()
        captured = capsys.readouterr()
        assert "already taken" in captured.out

def test_login_success(mock_db):
    with patch("bank.load_db", return_value=mock_db), \
         patch("builtins.input", return_value="giorgi"), \
         patch("bank.getpass", return_value="123"):
        assert bank.login() == "giorgi"

def test_login_fail(mock_db):
    with patch("bank.load_db", return_value=mock_db), \
         patch("builtins.input", return_value="giorgi"), \
         patch("bank.getpass", return_value="wrong"):
        assert bank.login() is None

def test_show_balance(mock_db, capsys):
    with patch("bank.load_db", return_value=mock_db):
        bank.show_balance("giorgi")
        captured = capsys.readouterr()
        assert "100.00" in captured.out

def test_deposit(mock_db):
    with patch("bank.load_db", return_value=mock_db), \
         patch("bank.save_db"), \
         patch("bank.read_amount", return_value=50.0):
        bank.deposit("giorgi")
        assert mock_db["users"]["giorgi"]["balance"] == 150.0
        assert mock_db["users"]["giorgi"]["transactions"][-1]["type"] == "deposit"

def test_withdraw_success(mock_db):
    with patch("bank.load_db", return_value=mock_db), \
         patch("bank.save_db"), \
         patch("bank.read_amount", return_value=40.0):
        bank.withdraw("giorgi")
        assert mock_db["users"]["giorgi"]["balance"] == 60.0

def test_withdraw_insufficient(mock_db, capsys):
    with patch("bank.load_db", return_value=mock_db), \
         patch("bank.read_amount", return_value=200.0):
        bank.withdraw("giorgi")
        captured = capsys.readouterr()
        assert "Insufficient funds" in captured.out

def test_transfer_success(mock_db):
    with patch("bank.load_db", return_value=mock_db), \
         patch("bank.save_db"), \
         patch("builtins.input", return_value="ana"), \
         patch("bank.read_amount", return_value=30.0):
        bank.transfer("giorgi")
        assert mock_db["users"]["giorgi"]["balance"] == 70.0
        assert mock_db["users"]["ana"]["balance"] == 80.0

def test_transfer_to_self(mock_db, capsys):
    with patch("bank.load_db", return_value=mock_db), \
         patch("builtins.input", return_value="giorgi"):
        bank.transfer("giorgi")
        captured = capsys.readouterr()
        assert "cannot transfer to yourself" in captured.out

def test_show_history_empty(mock_db, capsys):
    with patch("bank.load_db", return_value=mock_db):
        bank.show_history("giorgi")
        captured = capsys.readouterr()
        assert "No transactions yet" in captured.out

@pytest.mark.parametrize("val", ["abc", "-50", "0", ""])
def test_read_amount_invalid(val):
    with patch("builtins.input", return_value=val):
        assert bank.read_amount("prompt") is None