import sys
import time
from pathlib import Path
import csv
import shutil
from PyQt6.QtCore import QDate, Qt  # type: ignore
from PyQt6.QtSql import QSqlQueryModel  # type: ignore
from PyQt6.QtWidgets import (  # type: ignore
    QHeaderView,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressDialog,
    QRadioButton,
    QPushButton,
    QFrame,
    QStackedWidget,
    QTableView,
    QLabel,
    QFormLayout,
    QButtonGroup,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QLineEdit,
    QApplication,
    QFileDialog
)
import banco_dados as db




class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Aplicativo de Horas Complementares")
        self.resize(1200, 800)

        # Conexão com o banco
        try:
            self.db = db.conectar()
        except RuntimeError as erro:
            QMessageBox.critical(self, "Erro de Conexão", str(erro))
            sys.exit(1)

        self.pilha = QStackedWidget()
        self.setCentralWidget(self.pilha)

        # Tela 1: Tela de login
        self._iniciar_tela_login()

        # Tela 2: tela de listagem
    
    def _iniciar_tela_login(self):
        self.tela_login = QWidget()
        layout_externo = QVBoxLayout(self.tela_login)
        layout_externo.setContentsMargins(24, 24, 24, 24)

        card = QFrame()
        card.setObjectName("cardLogin")
        card.setMaximumWidth(420)

        layout_card = QVBoxLayout(card)
        layout_card.setContentsMargins(28, 28, 28, 28)
        layout_card.setSpacing(14)

        titulo_login = QLabel("Horas Complementares")
        titulo_login.setObjectName("tituloLogin")
        titulo_login.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitulo_login = QLabel("Bem-vindo! Faça login para continuar.")
        subtitulo_login.setObjectName("subtituloLogin")
        subtitulo_login.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitulo_login.setWordWrap(True)

        # Seletor de perfil (Aluno / Funcionário)
        self.radio_aluno = QRadioButton("Aluno")
        self.radio_funcionario = QRadioButton("Funcionário")
        self.radio_aluno.setChecked(True)

        self.grupo_perfil = QButtonGroup(self.tela_login)
        self.grupo_perfil.addButton(self.radio_aluno, id=1)
        self.grupo_perfil.addButton(self.radio_funcionario, id=2)

        layout_perfil = QHBoxLayout()
        layout_perfil.setSpacing(16)
        layout_perfil.addWidget(self.radio_aluno)
        layout_perfil.addWidget(self.radio_funcionario)
        layout_perfil.addStretch()

        self.campo_email = QLineEdit()
        self.campo_email.setPlaceholderText("E-mail")
        self.campo_email.setToolTip("Digite seu e-mail cadastrado")
        self.campo_email.setMinimumHeight(38)

        self.campo_senha = QLineEdit()
        self.campo_senha.setPlaceholderText("Senha")
        self.campo_senha.setToolTip("Digite sua senha")
        self.campo_senha.setEchoMode(QLineEdit.EchoMode.Password)
        self.campo_senha.setMinimumHeight(38)

        self.botao_login = QPushButton("Login")
        self.botao_login.setObjectName("botaoLogin")
        self.botao_login.setMinimumHeight(40)
        self.botao_login.setCursor(Qt.CursorShape.PointingHandCursor)

        self.botao_registrar = QPushButton("Registrar")
        self.botao_registrar.setObjectName("botaoRegistrar")
        self.botao_registrar.setMinimumHeight(40)
        self.botao_registrar.setCursor(Qt.CursorShape.PointingHandCursor)

        layout_botoes = QHBoxLayout()
        layout_botoes.setSpacing(10)
        layout_botoes.addWidget(self.botao_registrar)
        layout_botoes.addWidget(self.botao_login)

        layout_card.addWidget(titulo_login)
        layout_card.addWidget(subtitulo_login)
        layout_card.addSpacing(6)
        layout_card.addLayout(layout_perfil)
        layout_card.addWidget(self.campo_email)
        layout_card.addWidget(self.campo_senha)
        layout_card.addSpacing(8)
        layout_card.addLayout(layout_botoes)

        layout_externo.addStretch()
        linha_central = QHBoxLayout()
        linha_central.addStretch()
        linha_central.addWidget(card)
        linha_central.addStretch()
        layout_externo.addLayout(linha_central)
        layout_externo.addStretch()

        self.pilha.addWidget(self.tela_login)
        self.pilha.setCurrentIndex(0)
            
    def _iniciar_tela_listagem(self):
        pass

    def voltar_interface_principal(self):
        self.pilha.setCurrentIndex(0)

    def atualiza_tabela(self):
        pass
    
   