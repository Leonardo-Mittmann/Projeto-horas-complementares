import sys
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from PyQt6.QtCore import Qt
from PyQt6.QtSql import QSqlDatabase, QSqlQuery
from PyQt6.QtWidgets import (
    QApplication,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


class AuthRepository:
    """Handles SQLite connection via QtSql and Argon2id password hashing."""

    def __init__(self, db_path: str = "users.db") -> None:
        self.ph = PasswordHasher(
            time_cost=3,
            memory_cost=65536,  # 64 MiB
            parallelism=4,
        )
        self.db = QSqlDatabase.addDatabase("QSQLITE")
        self.db.setDatabaseName(db_path)

        if not self.db.open():
            raise RuntimeError(f"Database error: {self.db.lastError().text()}")

        self._init_schema()

    def _init_schema(self) -> None:
        query = QSqlQuery(self.db)
        success = query.exec(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        if not success:
            raise RuntimeError(f"Schema init failed: {query.lastError().text()}")

    def register_user(self, username: str, password: str) -> tuple[bool, str]:
        username = username.strip()
        if len(username) < 3:
            return False, "Username must be at least 3 characters."
        if len(password) < 8:
            return False, "Password must be at least 8 characters."

        # Check if username already exists
        check_query = QSqlQuery(self.db)
        check_query.prepare("SELECT id FROM users WHERE username = :username")
        check_query.bindValue(":username", username)
        if not check_query.exec():
            return False, f"Database error: {check_query.lastError().text()}"
        if check_query.next():
            return False, "That username is already taken."

        # Generate salted Argon2id hash and insert using bound parameters
        password_hash = self.ph.hash(password)
        insert_query = QSqlQuery(self.db)
        insert_query.prepare(
            "INSERT INTO users (username, password_hash) VALUES (:username, :password_hash)"
        )
        insert_query.bindValue(":username", username)
        insert_query.bindValue(":password_hash", password_hash)

        if not insert_query.exec():
            return False, f"Registration failed: {insert_query.lastError().text()}"

        return True, "Account created successfully."

    def authenticate_user(self, username: str, password: str) -> tuple[bool, str]:
        username = username.strip()
        if not username or not password:
            return False, "Please enter both username and password."

        query = QSqlQuery(self.db)
        query.prepare(
            "SELECT id, username, password_hash FROM users WHERE username = :username"
        )
        query.bindValue(":username", username)

        if not query.exec():
            return False, f"Database error: {query.lastError().text()}"

        # Use a generic error message whether user is missing or password is wrong
        if not query.next():
            return False, "Invalid username or password."

        user_id = query.value(0)
        canonical_username = query.value(1)
        stored_hash = query.value(2)

        try:
            self.ph.verify(stored_hash, password)
        except (VerifyMismatchError, InvalidHashError):
            return False, "Invalid username or password."

        # Rehash transparently if Argon2 cost parameters have been upgraded
        if self.ph.check_needs_rehash(stored_hash):
            new_hash = self.ph.hash(password)
            update_query = QSqlQuery(self.db)
            update_query.prepare(
                "UPDATE users SET password_hash = :password_hash WHERE id = :id"
            )
            update_query.bindValue(":password_hash", new_hash)
            update_query.bindValue(":id", user_id)
            update_query.exec()

        return True, canonical_username


class LoginPage(QWidget):
    def __init__(self, on_login, on_switch_to_register) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        title = QLabel("Sign In")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 8px;")
        layout.addWidget(title)

        form = QFormLayout()
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter username")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Username:", self.username_input)
        form.addRow("Password:", self.password_input)
        layout.addLayout(form)

        login_btn = QPushButton("Log In")
        login_btn.clicked.connect(
            lambda: on_login(self.username_input.text(), self.password_input.text())
        )
        self.password_input.returnPressed.connect(login_btn.click)

        register_link_btn = QPushButton("Need an account? Register")
        register_link_btn.setFlat(True)
        register_link_btn.clicked.connect(on_switch_to_register)

        layout.addWidget(login_btn)
        layout.addWidget(register_link_btn)

    def clear_fields(self) -> None:
        self.username_input.clear()
        self.password_input.clear()


class RegisterPage(QWidget):
    def __init__(self, on_register, on_switch_to_login) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        title = QLabel("Create Account")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 8px;")
        layout.addWidget(title)

        form = QFormLayout()
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Min. 3 characters")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Min. 8 characters")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText("Re-enter password")
        self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Username:", self.username_input)
        form.addRow("Password:", self.password_input)
        form.addRow("Confirm:", self.confirm_input)
        layout.addLayout(form)

        register_btn = QPushButton("Register")
        register_btn.clicked.connect(
            lambda: on_register(
                self.username_input.text(),
                self.password_input.text(),
                self.confirm_input.text(),
            )
        )
        self.confirm_input.returnPressed.connect(register_btn.click)

        login_link_btn = QPushButton("Already have an account? Sign In")
        login_link_btn.setFlat(True)
        login_link_btn.clicked.connect(on_switch_to_login)

        layout.addWidget(register_btn)
        layout.addWidget(login_link_btn)

    def clear_fields(self) -> None:
        self.username_input.clear()
        self.password_input.clear()
        self.confirm_input.clear()


class DashboardPage(QWidget):
    def __init__(self, on_logout) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        self.welcome_label = QLabel("Welcome!")
        self.welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.welcome_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(self.welcome_label)

        btn_row = QHBoxLayout()
        logout_btn = QPushButton("Log Out")
        logout_btn.clicked.connect(on_logout)
        btn_row.addStretch()
        btn_row.addWidget(logout_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

    def set_user(self, username: str) -> None:
        self.welcome_label.setText(f"Welcome, {username}!")


class AuthWindow(QWidget):
    def __init__(self, repo: AuthRepository) -> None:
        super().__init__()
        self.repo = repo
        self.setWindowTitle("PyQt6 + QtSql Authentication")
        self.setFixedSize(360, 240)

        self.stack = QStackedWidget(self)
        self.login_page = LoginPage(self.handle_login, self.show_register)
        self.register_page = RegisterPage(self.handle_register, self.show_login)
        self.dashboard_page = DashboardPage(self.handle_logout)

        self.stack.addWidget(self.login_page)
        self.stack.addWidget(self.register_page)
        self.stack.addWidget(self.dashboard_page)

        root_layout = QVBoxLayout(self)
        root_layout.addWidget(self.stack)

    def show_login(self) -> None:
        self.register_page.clear_fields()
        self.stack.setCurrentWidget(self.login_page)

    def show_register(self) -> None:
        self.login_page.clear_fields()
        self.stack.setCurrentWidget(self.register_page)

    def handle_register(self, username: str, password: str, confirm: str) -> None:
        if password != confirm:
            QMessageBox.warning(self, "Validation Error", "Passwords do not match.")
            return

        ok, message = self.repo.register_user(username, password)
        if ok:
            QMessageBox.information(self, "Success", message)
            self.show_login()
        else:
            QMessageBox.warning(self, "Registration Error", message)

    def handle_login(self, username: str, password: str) -> None:
        ok, result = self.repo.authenticate_user(username, password)
        if ok:
            self.login_page.clear_fields()
            self.dashboard_page.set_user(result)
            self.stack.setCurrentWidget(self.dashboard_page)
        else:
            QMessageBox.warning(self, "Login Failed", result)

    def handle_logout(self) -> None:
        self.stack.setCurrentWidget(self.login_page)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        repository = AuthRepository("users.db")
    except RuntimeError as exc:
        QMessageBox.critical(None, "Startup Error", str(exc))
        sys.exit(1)

    window = AuthWindow(repository)
    window.show()
    sys.exit(app.exec())