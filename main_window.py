import sys
import shutil
from pathlib import Path
from uuid import uuid4
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from PyQt6.QtCore import QDate, QUrl, Qt  # type: ignore
from PyQt6.QtGui import QDesktopServices, QIntValidator, QPixmap  # type: ignore
from PyQt6.QtSql import QSqlQuery, QSqlQueryModel  # type: ignore
from PyQt6.QtWidgets import (  # type: ignore
    QAbstractItemView,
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
    QListView,
    QPlainTextEdit,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QSpinBox,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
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

        caminho_logo = Path(__file__).with_name("logo.png")
        logo_pixmap = QPixmap(str(caminho_logo))
        if logo_pixmap.isNull():
            raise RuntimeError(f"Não foi possível carregar a logo da universidade: {caminho_logo}")

        logo_universidade = QLabel()
        logo_universidade.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_universidade.setPixmap(
            logo_pixmap.scaled(
                300,
                120,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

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

        layout_card.addWidget(logo_universidade)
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

        self.botao_registrar.clicked.connect(self.abrir_tela_registro)
        self.botao_login.clicked.connect(self.realizar_login)
            

    def hash_senha(self, senha: str) -> tuple[str, str]:
        ph = PasswordHasher()
        hash_senha = ph.hash(senha)
        salt = hash_senha.split('$')[4]  # Extrai o salt do hash
        return hash_senha, salt
    
    def verificar_senha(self, senha: str, hash_senha: str) -> bool:
        ph = PasswordHasher()
        try:
            ph.verify(hash_senha, senha)
            return True
        except (VerifyMismatchError, InvalidHashError):
            return False

    def registrar_usuario(self, email: str, senha: str, tipo_usuario: str, **kwargs) -> None:
        hash_senha, salt = self.hash_senha(senha)
        if tipo_usuario == "Aluno":
            db.registrar_aluno(email=email, hash_senha=hash_senha, salt=salt, **kwargs)
        elif tipo_usuario == "Funcionário":
            db.registrar_funcionario(email=email, hash_senha=hash_senha, salt=salt, **kwargs)
        else:
            raise ValueError("Tipo de usuário inválido. Deve ser 'Aluno' ou 'Funcionário'.")

    def realizar_login(self):
        email = self.campo_email.text().strip()
        senha = self.campo_senha.text()

        if not email or not senha:
            QMessageBox.warning(self, "Campos Vazios", "Por favor, preencha todos os campos.")
            return

        tipo_usuario = "Aluno" if self.radio_aluno.isChecked() else "Funcionário"

        try:
            if db.verificar_email_existente(email, tipo_usuario):
                hash_senha, salt = db.obter_hash_e_salt(email, tipo_usuario)
                if self.verificar_senha(senha, hash_senha):
                    if tipo_usuario == "Funcionário":
                        self._abrir_tela_secretaria(email)
                        QMessageBox.information(
                            self,
                            "Login Bem-Sucedido",
                            f"Bem-vindo(a), {email}!",
                        )
                    else:
                        matricula = db.obter_matricula_por_email(email)
                        self._abrir_tela_aluno(matricula, email)
                        QMessageBox.information(
                            self,
                            "Login Bem-Sucedido",
                            f"Bem-vindo(a), {email}!",
                        )
                else:
                    QMessageBox.warning(self, "Senha Incorreta", "A senha fornecida está incorreta.")
            else:
                QMessageBox.warning(self, "E-mail Não Encontrado", "O e-mail fornecido não está registrado.")
        except RuntimeError as erro:
            QMessageBox.critical(self, "Erro de Login", str(erro))

    def _abrir_tela_aluno(self, matricula: int, email: str) -> None:
        self.matricula_aluno = matricula
        if not hasattr(self, "tela_aluno"):
            self.tela_aluno = QWidget()
            layout_principal = QVBoxLayout(self.tela_aluno)
            layout_principal.setContentsMargins(24, 24, 24, 24)

            cabecalho = QHBoxLayout()
            titulo = QLabel("Painel do Aluno")
            titulo.setObjectName("tituloAluno")
            self.rotulo_usuario_aluno = QLabel()
            botao_sair = QPushButton("Sair")
            botao_sair.clicked.connect(self._sair_da_tela_aluno)
            cabecalho.addWidget(titulo)
            cabecalho.addStretch()
            cabecalho.addWidget(self.rotulo_usuario_aluno)
            cabecalho.addWidget(botao_sair)
            layout_principal.addLayout(cabecalho)

            self.abas_aluno = QTabWidget()
            self.abas_aluno.addTab(
                self._criar_aba_atividades_aluno(), "Minhas atividades"
            )
            self.abas_aluno.addTab(
                self._criar_aba_envio_atividade(), "Enviar atividade"
            )
            layout_principal.addWidget(self.abas_aluno)
            self.pilha.addWidget(self.tela_aluno)

        self.rotulo_usuario_aluno.setText(email)
        self._atualizar_lista_atividades_aluno()
        self.pilha.setCurrentWidget(self.tela_aluno)

    def _criar_aba_atividades_aluno(self) -> QWidget:
        aba = QWidget()
        layout = QVBoxLayout(aba)

        resumo = QHBoxLayout()
        self.rotulo_horas_validas = QLabel()
        self.progresso_horas = QProgressBar()
        self.progresso_horas.setRange(0, 120)
        self.progresso_horas.setFormat("%v / 120 horas")
        botao_atualizar = QPushButton("Atualizar")
        botao_deletar = QPushButton("Deletar atividade selecionada")
        botao_atualizar.clicked.connect(self._atualizar_lista_atividades_aluno)
        botao_deletar.clicked.connect(self._deletar_atividade_aluno)
        resumo.addWidget(self.rotulo_horas_validas)
        resumo.addWidget(self.progresso_horas)
        resumo.addWidget(botao_atualizar)
        resumo.addWidget(botao_deletar)
        layout.addLayout(resumo)

        self.tabela_atividades_aluno = QTableWidget(0, 8)
        self.tabela_atividades_aluno.setHorizontalHeaderLabels(
            [
                "ID",
                "Categoria",
                "Atividade",
                "Horas comprovadas",
                "Horas válidas",
                "Data",
                "Estado",
                "Certificado",
            ]
        )
        self.tabela_atividades_aluno.setColumnHidden(0, True)
        self.tabela_atividades_aluno.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.tabela_atividades_aluno.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.tabela_atividades_aluno.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.tabela_atividades_aluno.setAlternatingRowColors(True)
        cabecalho = self.tabela_atividades_aluno.horizontalHeader()
        if cabecalho is not None:
            cabecalho.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabela_atividades_aluno)
        return aba

    def _atualizar_lista_atividades_aluno(self) -> None:
        try:
            atividades = db.listar_atividades_aluno(self.matricula_aluno)
        except RuntimeError as erro:
            QMessageBox.critical(
                self, "Erro ao Carregar Atividades", str(erro)
            )
            return

        horas_por_atividade = db.calcular_horas_validas(atividades)
        self.tabela_atividades_aluno.setRowCount(len(atividades))
        total_horas_validas = 0.0

        for linha, atividade in enumerate(atividades):
            horas_validas = horas_por_atividade[atividade.id_atividade]
            total_horas_validas += horas_validas
            valores = (
                str(atividade.id_atividade),
                atividade.tipo_atividade,
                atividade.nome_atividade,
                f"{atividade.horas_comprovadas:.2f}",
                f"{horas_validas:.2f}",
                atividade.data_atividade,
                atividade.estado,
                "Anexado" if atividade.caminho_comprovante else "Não",
            )
            for coluna, valor in enumerate(valores):
                self.tabela_atividades_aluno.setItem(
                    linha, coluna, QTableWidgetItem(valor)
                )

        total_horas_validas = round(total_horas_validas, 2)
        self.rotulo_horas_validas.setText(
            f"Horas válidas: {total_horas_validas:.2f} / 120"
        )
        self.progresso_horas.setValue(
            min(120, int(total_horas_validas))
        )

    def _deletar_atividade_aluno(self) -> None:
        modelo_selecao = self.tabela_atividades_aluno.selectionModel()
        if modelo_selecao is None:
            QMessageBox.warning(
                self, "Lista Indisponível", "Não foi possível acessar a lista."
            )
            return

        linhas_selecionadas = modelo_selecao.selectedRows()
        if not linhas_selecionadas:
            QMessageBox.warning(
                self, "Nenhuma Atividade", "Selecione uma atividade para deletar."
            )
            return

        linha = linhas_selecionadas[0].row()
        item_id = self.tabela_atividades_aluno.item(linha, 0)
        if item_id is None:
            QMessageBox.warning(
                self,
                "Atividade Inválida",
                "Não foi possível identificar a atividade selecionada.",
            )
            return

        confirmacao = QMessageBox.question(
            self,
            "Confirmar Exclusão",
            "Deseja realmente deletar esta atividade? Esta ação não pode ser desfeita.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmacao != QMessageBox.StandardButton.Yes:
            return

        try:
            deletado, caminho_comprovante = db.deletar_atividade_aluno(
                int(item_id.text()), self.matricula_aluno
            )
        except RuntimeError as erro:
            QMessageBox.critical(self, "Erro ao Deletar Atividade", str(erro))
            return

        if not deletado:
            QMessageBox.warning(
                self,
                "Atividade Não Encontrada",
                "A atividade não pertence a este aluno ou já foi removida.",
            )
            self._atualizar_lista_atividades_aluno()
            return

        self._atualizar_lista_atividades_aluno()
        if caminho_comprovante:
            try:
                pasta_certificados = (
                    db.obter_pasta_dados() / "certificados"
                ).resolve()
                arquivo_certificado = Path(caminho_comprovante).resolve()
                arquivo_certificado.relative_to(pasta_certificados)
                if arquivo_certificado.is_file():
                    arquivo_certificado.unlink()
            except ValueError:
                QMessageBox.warning(
                    self,
                    "Certificado Não Removido",
                    "A atividade foi deletada, mas o certificado está fora da "
                    "pasta gerenciada pelo aplicativo e não foi removido.",
                )
                return
            except OSError as erro:
                QMessageBox.warning(
                    self,
                    "Certificado Não Removido",
                    f"A atividade foi deletada, mas não foi possível remover "
                    f"o certificado: {erro}",
                )
                return

        QMessageBox.information(
            self, "Atividade Deletada", "A atividade foi deletada com sucesso."
        )

    def _criar_aba_envio_atividade(self) -> QWidget:
        aba = QWidget()
        layout = QVBoxLayout(aba)
        formulario = QFormLayout()

        self.campo_tipo_atividade_aluno = QComboBox()
        try:
            tipos_atividade = db.listar_tipos_atividade()
        except RuntimeError as erro:
            QMessageBox.critical(
                self, "Erro ao Carregar Tipos de Atividade", str(erro)
            )
            tipos_atividade = []

        texto_inicial = (
            "Selecione um tipo"
            if tipos_atividade
            else "Nenhum tipo de atividade cadastrado"
        )
        self.campo_tipo_atividade_aluno.addItem(texto_inicial, None)
        for id_tipo, descricao in tipos_atividade:
            self.campo_tipo_atividade_aluno.addItem(descricao, id_tipo)
        self.campo_tipo_atividade_aluno.setMinimumContentsLength(50)
        self.campo_tipo_atividade_aluno.setMinimumWidth(700)
        self.campo_tipo_atividade_aluno.setMinimumHeight(46)
        lista_tipos = QListView(self.campo_tipo_atividade_aluno)
        lista_tipos.setWordWrap(True)
        lista_tipos.setTextElideMode(Qt.TextElideMode.ElideNone)
        lista_tipos.setMinimumWidth(700)
        self.campo_tipo_atividade_aluno.setView(lista_tipos)
        formulario.addRow("Tipo de atividade:", self.campo_tipo_atividade_aluno)

        self.campo_nome_atividade = QLineEdit()
        self.campo_nome_atividade.setPlaceholderText("Nome da atividade")
        formulario.addRow("Atividade:", self.campo_nome_atividade)

        self.campo_horas_comprovadas = QDoubleSpinBox()
        self.campo_horas_comprovadas.setRange(0.01, 100000)
        self.campo_horas_comprovadas.setDecimals(2)
        self.campo_horas_comprovadas.setSuffix(" horas")
        formulario.addRow("Horas comprovadas:", self.campo_horas_comprovadas)

        self.campo_data_atividade = QDateEdit()
        self.campo_data_atividade.setCalendarPopup(True)
        self.campo_data_atividade.setDisplayFormat("dd/MM/yyyy")
        self.campo_data_atividade.setDateRange(QDate(1900, 1, 1), QDate.currentDate())
        self.campo_data_atividade.setDate(QDate.currentDate())
        formulario.addRow("Data da atividade:", self.campo_data_atividade)

        self.caminho_certificado_selecionado: str | None = None
        linha_certificado = QHBoxLayout()
        self.rotulo_certificado = QLabel("Nenhum certificado selecionado")
        botao_certificado = QPushButton("Anexar certificado")
        botao_certificado.clicked.connect(self._selecionar_certificado)
        linha_certificado.addWidget(self.rotulo_certificado)
        linha_certificado.addWidget(botao_certificado)
        formulario.addRow("Certificado:", linha_certificado)
        layout.addLayout(formulario)

        botao_enviar = QPushButton("Enviar atividade")
        botao_enviar.clicked.connect(self._enviar_atividade)
        layout.addWidget(botao_enviar)
        layout.addStretch()
        return aba

    def _selecionar_certificado(self) -> None:
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar certificado",
            "",
            "Certificados (*.pdf *.png *.jpg *.jpeg *.bmp *.gif *.webp *.tif *.tiff)",
        )
        if not caminho:
            return

        extensao = Path(caminho).suffix.lower()
        extensoes_permitidas = {
            ".pdf",
            ".png",
            ".jpg",
            ".jpeg",
            ".bmp",
            ".gif",
            ".webp",
            ".tif",
            ".tiff",
        }
        if extensao not in extensoes_permitidas:
            self.caminho_certificado_selecionado = None
            self.rotulo_certificado.setText("Nenhum certificado selecionado")
            QMessageBox.warning(
                self,
                "Formato Não Suportado",
                "Selecione um certificado PDF ou uma imagem.",
            )
            return

        self.caminho_certificado_selecionado = caminho
        self.rotulo_certificado.setText(Path(caminho).name)

    def _enviar_atividade(self) -> None:
        tipo_atividade_id = self.campo_tipo_atividade_aluno.currentData()
        nome_atividade = self.campo_nome_atividade.text().strip()
        if tipo_atividade_id is None:
            QMessageBox.warning(
                self, "Tipo Obrigatório", "Selecione um tipo de atividade."
            )
            return
        if not nome_atividade:
            QMessageBox.warning(
                self, "Atividade Obrigatória", "Informe o nome da atividade."
            )
            return

        horas_comprovadas = self.campo_horas_comprovadas.value()
        try:
            horas_a_aproveitar = db.estimar_horas_validas_atividade(
                self.matricula_aluno,
                int(tipo_atividade_id),
                horas_comprovadas,
            )
        except RuntimeError as erro:
            QMessageBox.critical(
                self, "Erro ao Calcular Horas Válidas", str(erro)
            )
            return

        caminho_comprovante: Path | None = None
        if self.caminho_certificado_selecionado:
            arquivo_origem = Path(self.caminho_certificado_selecionado)
            pasta_certificados = None
            try:
                pasta_certificados = db.obter_pasta_dados() / "certificados"
                pasta_certificados.mkdir(parents=True, exist_ok=True)
                caminho_comprovante = (
                    pasta_certificados
                    / f"{uuid4().hex}{arquivo_origem.suffix.lower()}"
                )
                shutil.copy2(arquivo_origem, caminho_comprovante)
            except OSError as erro:
                if caminho_comprovante and caminho_comprovante.exists():
                    try:
                        caminho_comprovante.unlink()
                    except OSError as erro_limpeza:
                        QMessageBox.critical(
                            self,
                            "Erro ao Salvar Certificado",
                            f"{erro}\nTambém não foi possível remover o arquivo "
                            f"incompleto: {erro_limpeza}",
                        )
                        return
                QMessageBox.critical(
                    self, "Erro ao Salvar Certificado", str(erro)
                )
                return

        try:
            db.registrar_atividade(
                matricula=self.matricula_aluno,
                tipo_atividade_id=int(tipo_atividade_id),
                nome_atividade=nome_atividade,
                horas_comprovadas=horas_comprovadas,
                data_atividade=self.campo_data_atividade.date().toString(
                    Qt.DateFormat.ISODate
                ),
                caminho_comprovante=(
                    str(caminho_comprovante) if caminho_comprovante else None
                ),
            )
        except RuntimeError as erro:
            if caminho_comprovante and caminho_comprovante.exists():
                try:
                    caminho_comprovante.unlink()
                except OSError as erro_limpeza:
                    QMessageBox.critical(
                        self,
                        "Erro ao Enviar Atividade",
                        f"{erro}\nTambém não foi possível remover o certificado "
                        f"copiado: {erro_limpeza}",
                    )
                    return
            QMessageBox.critical(self, "Erro ao Enviar Atividade", str(erro))
            return

        self.campo_nome_atividade.clear()
        self.campo_horas_comprovadas.setValue(0.01)
        self.campo_data_atividade.setDate(QDate.currentDate())
        self.caminho_certificado_selecionado = None
        self.rotulo_certificado.setText("Nenhum certificado selecionado")
        self._atualizar_lista_atividades_aluno()
        self.abas_aluno.setCurrentIndex(0)
        QMessageBox.information(
            self,
            "Atividade Enviada",
            "A atividade foi enviada e está aguardando análise da secretaria.\n"
            f"Se aprovada, serão aproveitadas {horas_a_aproveitar:.2f} horas.",
        )

    def _sair_da_tela_aluno(self) -> None:
        self.campo_email.clear()
        self.campo_senha.clear()
        self.pilha.setCurrentWidget(self.tela_login)

    def _abrir_tela_secretaria(self, email: str) -> None:
        if not hasattr(self, "tela_secretaria"):
            self.tela_secretaria = QWidget()
            layout_principal = QVBoxLayout(self.tela_secretaria)
            layout_principal.setContentsMargins(24, 24, 24, 24)

            cabecalho = QHBoxLayout()
            titulo = QLabel("Painel da Secretaria")
            titulo.setObjectName("tituloSecretaria")
            self.rotulo_usuario_secretaria = QLabel()
            botao_sair = QPushButton("Sair")
            botao_sair.clicked.connect(self._sair_da_secretaria)
            cabecalho.addWidget(titulo)
            cabecalho.addStretch()
            cabecalho.addWidget(self.rotulo_usuario_secretaria)
            cabecalho.addWidget(botao_sair)
            layout_principal.addLayout(cabecalho)

            self.abas_secretaria = QTabWidget()
            self.abas_secretaria.addTab(
                self._criar_aba_atividades(), "Atividades complementares"
            )
            self.abas_secretaria.addTab(self._criar_aba_cursos(), "Cursos")
            self.abas_secretaria.addTab(
                self._criar_aba_tipos_atividade(), "Tipos de atividade"
            )
            layout_principal.addWidget(self.abas_secretaria)
            self.pilha.addWidget(self.tela_secretaria)

        self.rotulo_usuario_secretaria.setText(email)
        self._atualizar_lista_atividades()
        self.pilha.setCurrentWidget(self.tela_secretaria)

    def _criar_aba_atividades(self) -> QWidget:
        aba = QWidget()
        layout = QVBoxLayout(aba)

        botoes = QHBoxLayout()
        botao_atualizar = QPushButton("Atualizar lista")
        botao_aprovar = QPushButton("Aprovar")
        botao_rejeitar = QPushButton("Reprovar")
        botao_certificado = QPushButton("Abrir certificado")
        botao_atualizar.clicked.connect(self._atualizar_lista_atividades)
        botao_aprovar.clicked.connect(
            lambda: self._alterar_estado_atividade("Aprovado")
        )
        botao_rejeitar.clicked.connect(
            lambda: self._alterar_estado_atividade("Rejeitado")
        )
        botoes.addWidget(botao_atualizar)
        botoes.addStretch()
        botoes.addWidget(botao_aprovar)
        botoes.addWidget(botao_rejeitar)
        botoes.addWidget(botao_certificado)
        botao_certificado.clicked.connect(self._abrir_certificado_atividade)
        layout.addLayout(botoes)

        self.modelo_atividades = QSqlQueryModel(self)
        self.tabela_atividades = QTableView()
        self.tabela_atividades.setModel(self.modelo_atividades)
        self.tabela_atividades.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.tabela_atividades.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.tabela_atividades.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.tabela_atividades.setAlternatingRowColors(True)
        cabecalho_tabela = self.tabela_atividades.horizontalHeader()
        if cabecalho_tabela is not None:
            cabecalho_tabela.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela_atividades.setColumnHidden(0, True)
        layout.addWidget(self.tabela_atividades)
        return aba

    def _atualizar_lista_atividades(self) -> None:
        query = QSqlQuery(self.db)
        if not query.exec(
            """
            SELECT
                ac.ID_atividade AS id,
                a.matricula AS matricula,
                a.nome AS aluno,
                ta.descricao AS tipo_atividade,
                ac.nome_atividade AS atividade,
                ac.horas_comprovadas AS horas,
                ac.data_atividade AS data,
                ac.estado AS estado,
                ac.caminho_comprovante AS caminho_comprovante
            FROM atividade_complementar AS ac
            JOIN aluno AS a ON a.matricula = ac.aluno_matricula
            JOIN tipo_atividade AS ta
                ON ta.id_tipo_atividade = ac.tipo_atividade_id_tipo_atividade
            ORDER BY
                CASE ac.estado
                    WHEN 'Pendente' THEN 0
                    WHEN 'Aprovado' THEN 1
                    ELSE 2
                END,
                date(ac.data_atividade) DESC,
                ac.ID_atividade DESC
            """
        ):
            QMessageBox.critical(
                self,
                "Erro ao Carregar Atividades",
                query.lastError().text(),
            )
            return

        self.modelo_atividades.setQuery(query)
        self.tabela_atividades.setColumnHidden(0, True)
        self.tabela_atividades.setColumnHidden(8, True)

    def _abrir_certificado_atividade(self) -> None:
        modelo_selecao = self.tabela_atividades.selectionModel()
        if modelo_selecao is None:
            QMessageBox.warning(
                self, "Lista Indisponível", "Não foi possível acessar a lista."
            )
            return

        linhas_selecionadas = modelo_selecao.selectedRows()
        if not linhas_selecionadas:
            QMessageBox.warning(
                self, "Nenhuma Atividade", "Selecione uma atividade na lista."
            )
            return

        linha = linhas_selecionadas[0].row()
        valor_caminho = self.modelo_atividades.index(linha, 8).data()
        if not valor_caminho:
            QMessageBox.information(
                self,
                "Sem Certificado",
                "Esta atividade não possui certificado anexado.",
            )
            return

        caminho = Path(str(valor_caminho))
        if not caminho.is_file():
            QMessageBox.warning(
                self,
                "Certificado Indisponível",
                "O arquivo do certificado não foi encontrado.",
            )
            return

        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho))):
            QMessageBox.warning(
                self,
                "Não Foi Possível Abrir",
                "Não há um aplicativo associado a este tipo de arquivo.",
            )

    def _alterar_estado_atividade(self, estado: str) -> None:
        modelo_selecao = self.tabela_atividades.selectionModel()
        if modelo_selecao is None:
            QMessageBox.warning(
                self, "Lista Indisponível", "Não foi possível acessar a lista."
            )
            return

        linhas_selecionadas = modelo_selecao.selectedRows()
        if not linhas_selecionadas:
            QMessageBox.warning(
                self, "Nenhuma Atividade", "Selecione uma atividade na lista."
            )
            return

        linha = linhas_selecionadas[0].row()
        id_atividade = self.modelo_atividades.index(linha, 0).data()
        if id_atividade is None:
            QMessageBox.warning(
                self,
                "Atividade Inválida",
                "Não foi possível identificar a atividade selecionada.",
            )
            return

        try:
            atualizado = db.atualizar_estado_atividade(int(id_atividade), estado)
        except RuntimeError as erro:
            QMessageBox.critical(self, "Erro ao Atualizar Atividade", str(erro))
            return

        if not atualizado:
            QMessageBox.warning(
                self,
                "Atividade Já Processada",
                "A atividade não está mais pendente. A lista será atualizada.",
            )
            self._atualizar_lista_atividades()
            return

        self._atualizar_lista_atividades()
        QMessageBox.information(
            self,
            "Atividade Atualizada",
            f"A atividade foi marcada como {estado.lower()}.",
        )

    def _criar_aba_cursos(self) -> QWidget:
        aba = QWidget()
        layout = QVBoxLayout(aba)
        formulario = QFormLayout()

        self.campo_nome_curso = QLineEdit()
        self.campo_nome_curso.setPlaceholderText("Nome do curso")
        formulario.addRow("Nome:", self.campo_nome_curso)

        self.campo_carga_horaria_curso = QSpinBox()
        self.campo_carga_horaria_curso.setRange(1, 100000)
        self.campo_carga_horaria_curso.setSuffix(" horas")
        formulario.addRow("Carga horária:", self.campo_carga_horaria_curso)
        layout.addLayout(formulario)

        botao_cadastrar = QPushButton("Cadastrar curso")
        botao_cadastrar.clicked.connect(self._cadastrar_curso)
        layout.addWidget(botao_cadastrar)
        layout.addStretch()
        return aba

    def _cadastrar_curso(self) -> None:
        nome = self.campo_nome_curso.text().strip()
        if not nome:
            QMessageBox.warning(self, "Campo Obrigatório", "Informe o nome do curso.")
            return

        try:
            db.cadastrar_curso(nome, self.campo_carga_horaria_curso.value())
        except RuntimeError as erro:
            QMessageBox.critical(self, "Erro ao Cadastrar Curso", str(erro))
            return

        self.campo_nome_curso.clear()
        self.campo_carga_horaria_curso.setValue(1)
        QMessageBox.information(
            self, "Curso Cadastrado", "O curso foi cadastrado com sucesso."
        )

    def _criar_aba_tipos_atividade(self) -> QWidget:
        aba = QWidget()
        layout = QVBoxLayout(aba)

        self.tabela_tipos_atividade = QTableWidget(0, 4)
        self.tabela_tipos_atividade.setHorizontalHeaderLabels(
            ["ID", "Descrição", "Máximo de horas", "Percentual permitido"]
        )
        self.tabela_tipos_atividade.setColumnHidden(0, True)
        self.tabela_tipos_atividade.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.tabela_tipos_atividade.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.tabela_tipos_atividade.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.tabela_tipos_atividade.setWordWrap(True)
        self.tabela_tipos_atividade.setTextElideMode(Qt.TextElideMode.ElideNone)
        cabecalho = self.tabela_tipos_atividade.horizontalHeader()
        if cabecalho is not None:
            cabecalho.setSectionResizeMode(
                0, QHeaderView.ResizeMode.ResizeToContents
            )
            cabecalho.setSectionResizeMode(
                1, QHeaderView.ResizeMode.Stretch
            )
            cabecalho.setSectionResizeMode(
                2, QHeaderView.ResizeMode.ResizeToContents
            )
            cabecalho.setSectionResizeMode(
                3, QHeaderView.ResizeMode.ResizeToContents
            )
        cabecalho_vertical = self.tabela_tipos_atividade.verticalHeader()
        if cabecalho_vertical is not None:
            cabecalho_vertical.setSectionResizeMode(
                QHeaderView.ResizeMode.ResizeToContents
            )
        self.tabela_tipos_atividade.setMinimumHeight(240)
        self.tabela_tipos_atividade.itemSelectionChanged.connect(
            self._selecionar_tipo_atividade
        )
        layout.addWidget(self.tabela_tipos_atividade)

        formulario = QFormLayout()

        self.campo_descricao_tipo_atividade = QPlainTextEdit()
        self.campo_descricao_tipo_atividade.setPlaceholderText(
            "Descrição do tipo de atividade"
        )
        self.campo_descricao_tipo_atividade.setMinimumHeight(90)
        formulario.addRow("Descrição:", self.campo_descricao_tipo_atividade)

        self.campo_max_horas_permitidas = QDoubleSpinBox()
        self.campo_max_horas_permitidas.setRange(0.01, 100000)
        self.campo_max_horas_permitidas.setDecimals(2)
        self.campo_max_horas_permitidas.setSuffix(" horas")
        formulario.addRow("Máximo de horas:", self.campo_max_horas_permitidas)

        self.campo_porcentagem_horas = QDoubleSpinBox()
        self.campo_porcentagem_horas.setRange(0, 100)
        self.campo_porcentagem_horas.setDecimals(2)
        self.campo_porcentagem_horas.setSuffix(" %")
        formulario.addRow(
            "Percentual permitido:", self.campo_porcentagem_horas
        )
        layout.addLayout(formulario)

        botoes = QHBoxLayout()
        botao_atualizar = QPushButton("Atualizar lista")
        botao_novo = QPushButton("Novo")
        botao_cadastrar = QPushButton("Cadastrar tipo de atividade")
        self.botao_editar_tipo_atividade = QPushButton("Salvar edição")
        self.botao_deletar_tipo_atividade = QPushButton("Deletar tipo")
        self.botao_editar_tipo_atividade.setEnabled(False)
        self.botao_deletar_tipo_atividade.setEnabled(False)
        botao_atualizar.clicked.connect(self._atualizar_lista_tipos_atividade)
        botao_novo.clicked.connect(self._novo_tipo_atividade)
        botao_cadastrar.clicked.connect(self._cadastrar_tipo_atividade)
        self.botao_editar_tipo_atividade.clicked.connect(
            self._salvar_edicao_tipo_atividade
        )
        self.botao_deletar_tipo_atividade.clicked.connect(
            self._deletar_tipo_atividade
        )
        botoes.addWidget(botao_atualizar)
        botoes.addWidget(botao_novo)
        botoes.addWidget(botao_cadastrar)
        botoes.addWidget(self.botao_editar_tipo_atividade)
        botoes.addWidget(self.botao_deletar_tipo_atividade)
        layout.addLayout(botoes)
        layout.addStretch()

        self.id_tipo_atividade_em_edicao: int | None = None
        self._atualizar_lista_tipos_atividade()
        return aba

    def _atualizar_lista_tipos_atividade(self) -> None:
        try:
            tipos = db.listar_tipos_atividade_com_detalhes()
        except RuntimeError as erro:
            QMessageBox.critical(
                self, "Erro ao Carregar Tipos de Atividade", str(erro)
            )
            return

        self._novo_tipo_atividade()
        self.tabela_tipos_atividade.setRowCount(len(tipos))
        for linha, (id_tipo, descricao, max_horas, porcentagem) in enumerate(tipos):
            valores = (
                str(id_tipo),
                descricao,
                f"{max_horas:.2f}",
                f"{porcentagem:.2f}%",
            )
            for coluna, valor in enumerate(valores):
                self.tabela_tipos_atividade.setItem(
                    linha, coluna, QTableWidgetItem(valor)
                )
        self.tabela_tipos_atividade.resizeRowsToContents()

    def _novo_tipo_atividade(self) -> None:
        self.tabela_tipos_atividade.blockSignals(True)
        self.tabela_tipos_atividade.clearSelection()
        self.tabela_tipos_atividade.setCurrentCell(-1, -1)
        self.tabela_tipos_atividade.blockSignals(False)
        self._resetar_formulario_tipo_atividade()

    def _resetar_formulario_tipo_atividade(self) -> None:
        self.id_tipo_atividade_em_edicao = None
        self.campo_descricao_tipo_atividade.clear()
        self.campo_max_horas_permitidas.setValue(0.01)
        self.campo_porcentagem_horas.setValue(0)
        self.botao_editar_tipo_atividade.setEnabled(False)
        self.botao_deletar_tipo_atividade.setEnabled(False)

    def _selecionar_tipo_atividade(self) -> None:
        linha = self.tabela_tipos_atividade.currentRow()
        if linha < 0:
            self._resetar_formulario_tipo_atividade()
            return

        item_id = self.tabela_tipos_atividade.item(linha, 0)
        item_descricao = self.tabela_tipos_atividade.item(linha, 1)
        item_max_horas = self.tabela_tipos_atividade.item(linha, 2)
        item_porcentagem = self.tabela_tipos_atividade.item(linha, 3)
        if (
            item_id is None
            or item_descricao is None
            or item_max_horas is None
            or item_porcentagem is None
        ):
            return

        self.id_tipo_atividade_em_edicao = int(item_id.text())
        self.campo_descricao_tipo_atividade.setPlainText(item_descricao.text())
        self.campo_max_horas_permitidas.setValue(float(item_max_horas.text()))
        self.campo_porcentagem_horas.setValue(
            float(item_porcentagem.text().rstrip("%"))
        )
        self.botao_editar_tipo_atividade.setEnabled(True)
        self.botao_deletar_tipo_atividade.setEnabled(True)

    def _cadastrar_tipo_atividade(self) -> None:
        descricao = self.campo_descricao_tipo_atividade.toPlainText().strip()
        if not descricao:
            QMessageBox.warning(
                self, "Campo Obrigatório", "Informe a descrição do tipo de atividade."
            )
            return

        try:
            db.cadastrar_tipo_atividade(
                descricao,
                self.campo_max_horas_permitidas.value(),
                self.campo_porcentagem_horas.value(),
            )
        except RuntimeError as erro:
            QMessageBox.critical(
                self, "Erro ao Cadastrar Tipo de Atividade", str(erro)
            )
            return

        self._atualizar_lista_tipos_atividade()
        QMessageBox.information(
            self,
            "Tipo Cadastrado",
            "O tipo de atividade foi cadastrado com sucesso.",
        )

    def _salvar_edicao_tipo_atividade(self) -> None:
        id_tipo = self.id_tipo_atividade_em_edicao
        descricao = self.campo_descricao_tipo_atividade.toPlainText().strip()
        if id_tipo is None:
            QMessageBox.warning(
                self, "Nenhum Tipo Selecionado", "Selecione um tipo para editar."
            )
            return
        if not descricao:
            QMessageBox.warning(
                self, "Campo Obrigatório", "Informe a descrição do tipo de atividade."
            )
            return

        try:
            atualizado = db.atualizar_tipo_atividade(
                id_tipo,
                descricao,
                self.campo_max_horas_permitidas.value(),
                self.campo_porcentagem_horas.value(),
            )
        except RuntimeError as erro:
            QMessageBox.critical(
                self, "Erro ao Editar Tipo de Atividade", str(erro)
            )
            return

        if not atualizado:
            QMessageBox.warning(
                self,
                "Tipo Não Encontrado",
                "O tipo selecionado não existe mais.",
            )
            self._atualizar_lista_tipos_atividade()
            return

        self._atualizar_lista_tipos_atividade()
        QMessageBox.information(
            self,
            "Tipo Atualizado",
            "O tipo de atividade foi atualizado com sucesso.",
        )

    def _deletar_tipo_atividade(self) -> None:
        id_tipo = self.id_tipo_atividade_em_edicao
        if id_tipo is None:
            QMessageBox.warning(
                self, "Nenhum Tipo Selecionado", "Selecione um tipo para deletar."
            )
            return

        confirmacao = QMessageBox.question(
            self,
            "Confirmar Exclusão",
            "Deseja realmente deletar o tipo de atividade selecionado?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmacao != QMessageBox.StandardButton.Yes:
            return

        try:
            deletado = db.deletar_tipo_atividade(id_tipo)
        except RuntimeError as erro:
            QMessageBox.critical(
                self, "Erro ao Deletar Tipo de Atividade", str(erro)
            )
            return

        if not deletado:
            QMessageBox.warning(
                self,
                "Tipo em Uso",
                "Não é possível deletar um tipo associado a atividades.",
            )
            return

        self._atualizar_lista_tipos_atividade()
        QMessageBox.information(
            self,
            "Tipo Deletado",
            "O tipo de atividade foi deletado com sucesso.",
        )

    def _sair_da_secretaria(self) -> None:
        self.campo_email.clear()
        self.campo_senha.clear()
        self.pilha.setCurrentWidget(self.tela_login)

    def abrir_tela_registro(self):
        tipo_usuario = "Aluno" if self.radio_aluno.isChecked() else "Funcionário"

        cursos: list[tuple[int, str]] = []
        if tipo_usuario == "Aluno":
            try:
                cursos = db.listar_cursos()
            except RuntimeError as erro:
                QMessageBox.critical(self, "Erro ao Carregar Cursos", str(erro))
                return

        if (
            hasattr(self, "tela_registro")
            and self.tipo_registro == tipo_usuario
        ):
            if tipo_usuario == "Aluno":
                self.campo_curso.clear()
                texto_inicial = (
                    "Selecione um curso" if cursos else "Nenhum curso cadastrado"
                )
                self.campo_curso.addItem(texto_inicial, None)
                for curso_id, nome_curso in cursos:
                    self.campo_curso.addItem(nome_curso, curso_id)
            self.pilha.setCurrentWidget(self.tela_registro)
            return

        if hasattr(self, "tela_registro"):
            self.pilha.removeWidget(self.tela_registro)
            self.tela_registro.deleteLater()

        self.tipo_registro = tipo_usuario
        self.tela_registro = QWidget()
        layout_externo = QVBoxLayout(self.tela_registro)
        layout_externo.setContentsMargins(24, 24, 24, 24)

        card = QFrame()
        card.setObjectName("cardRegistro")
        card.setMaximumWidth(480)

        layout_card = QVBoxLayout(card)
        layout_card.setContentsMargins(28, 28, 28, 28)
        layout_card.setSpacing(14)

        titulo_registro = QLabel("Registrar Novo Usuário")
        titulo_registro.setObjectName("tituloRegistro")
        titulo_registro.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitulo_registro = QLabel("Preencha os campos abaixo para criar uma nova conta.")
        subtitulo_registro.setObjectName("subtituloRegistro")
        subtitulo_registro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitulo_registro.setWordWrap(True)
        layout_card.addWidget(titulo_registro)
        layout_card.addWidget(subtitulo_registro)

        formulario = QFormLayout()
        self.campo_nome_registro = QLineEdit()
        self.campo_nome_registro.setPlaceholderText("Nome completo")
        formulario.addRow("Nome:", self.campo_nome_registro)

        self.campo_email_registro = QLineEdit()
        self.campo_email_registro.setPlaceholderText("E-mail")
        formulario.addRow("E-mail:", self.campo_email_registro)

        self.campo_data_nascimento = QDateEdit()
        self.campo_data_nascimento.setCalendarPopup(True)
        self.campo_data_nascimento.setDisplayFormat("dd/MM/yyyy")
        self.campo_data_nascimento.setDateRange(QDate(1900, 1, 1), QDate.currentDate())
        self.campo_data_nascimento.setDate(QDate.currentDate())
        formulario.addRow("Data de nascimento:", self.campo_data_nascimento)

        if tipo_usuario == "Aluno":
            self.campo_matricula = QLineEdit()
            self.campo_matricula.setValidator(QIntValidator(1, 2_147_483_647, self))
            self.campo_matricula.setPlaceholderText("Número da matrícula")
            formulario.addRow("Matrícula:", self.campo_matricula)

            self.campo_data_ingresso = QDateEdit()
            self.campo_data_ingresso.setCalendarPopup(True)
            self.campo_data_ingresso.setDisplayFormat("dd/MM/yyyy")
            self.campo_data_ingresso.setDateRange(QDate(1900, 1, 1), QDate.currentDate())
            self.campo_data_ingresso.setDate(QDate.currentDate())
            formulario.addRow("Data de ingresso:", self.campo_data_ingresso)

            self.campo_curso = QComboBox()
            texto_inicial = (
                "Selecione um curso" if cursos else "Nenhum curso cadastrado"
            )
            self.campo_curso.addItem(texto_inicial, None)
            for curso_id, nome_curso in cursos:
                self.campo_curso.addItem(nome_curso, curso_id)
            formulario.addRow("Curso:", self.campo_curso)

        self.campo_senha_registro = QLineEdit()
        self.campo_senha_registro.setPlaceholderText("Senha")
        self.campo_senha_registro.setEchoMode(QLineEdit.EchoMode.Password)
        formulario.addRow("Senha:", self.campo_senha_registro)

        self.campo_confirmar_senha = QLineEdit()
        self.campo_confirmar_senha.setPlaceholderText("Digite a senha novamente")
        self.campo_confirmar_senha.setEchoMode(QLineEdit.EchoMode.Password)
        formulario.addRow("Confirmar senha:", self.campo_confirmar_senha)
        layout_card.addLayout(formulario)

        botoes = QHBoxLayout()
        botao_voltar = QPushButton("Voltar")
        botao_salvar = QPushButton("Criar conta")
        botao_salvar.setDefault(True)
        botoes.addWidget(botao_voltar)
        botoes.addWidget(botao_salvar)
        layout_card.addLayout(botoes)

        layout_externo.addStretch()
        linha_central = QHBoxLayout()
        linha_central.addStretch()
        linha_central.addWidget(card)
        linha_central.addStretch()
        layout_externo.addLayout(linha_central)
        layout_externo.addStretch()

        def registrar():
            nome = self.campo_nome_registro.text().strip()
            email = self.campo_email_registro.text().strip()
            senha = self.campo_senha_registro.text()
            confirmar_senha = self.campo_confirmar_senha.text()

            if not nome or not email or not senha or not confirmar_senha:
                QMessageBox.warning(
                    self, "Campos Vazios", "Preencha todos os campos obrigatórios."
                )
                return

            if senha != confirmar_senha:
                QMessageBox.warning(
                    self, "Senhas Diferentes", "As senhas informadas não coincidem."
                )
                return

            dados_usuario: dict[str, str | int] = {
                "nome": nome,
                "data_nascimento": self.campo_data_nascimento.date().toString(
                    Qt.DateFormat.ISODate
                ),
            }

            if tipo_usuario == "Aluno":
                texto_matricula = self.campo_matricula.text().strip()
                curso_id = self.campo_curso.currentData()
                if not texto_matricula:
                    QMessageBox.warning(
                        self,
                        "Campos Vazios",
                        "Informe a matrícula.",
                    )
                    return

                if curso_id is None:
                    mensagem = (
                        "Nenhum curso cadastrado. Cadastre um curso antes de "
                        "registrar um aluno."
                        if self.campo_curso.count() == 1
                        else "Selecione um curso."
                    )
                    QMessageBox.warning(self, "Curso Obrigatório", mensagem)
                    return

                try:
                    matricula = int(texto_matricula)
                except ValueError:
                    QMessageBox.warning(
                        self,
                        "Dados Inválidos",
                        "A matrícula deve ser um número inteiro.",
                    )
                    return

                dados_usuario.update(
                    {
                        "matricula": matricula,
                        "data_ingresso": self.campo_data_ingresso.date().toString(
                            Qt.DateFormat.ISODate
                        ),
                        "curso_id": curso_id,
                    }
                )

            try:
                if db.verificar_email_existente(email, tipo_usuario):
                    QMessageBox.warning(
                        self,
                        "E-mail Cadastrado",
                        "Já existe uma conta desse tipo com esse e-mail.",
                    )
                    return

                self.registrar_usuario(email, senha, tipo_usuario, **dados_usuario)
            except RuntimeError as erro:
                QMessageBox.critical(self, "Erro ao Registrar", str(erro))
                return

            QMessageBox.information(
                self, "Cadastro Concluído", "A conta foi criada com sucesso."
            )
            self.campo_email.setText(email)
            self.campo_senha.clear()
            self.radio_aluno.setChecked(tipo_usuario == "Aluno")
            self.radio_funcionario.setChecked(tipo_usuario == "Funcionário")
            self.pilha.setCurrentWidget(self.tela_login)

        botao_voltar.clicked.connect(
            lambda: self.pilha.setCurrentWidget(self.tela_login)
        )
        botao_salvar.clicked.connect(registrar)

        self.pilha.addWidget(self.tela_registro)
        self.pilha.setCurrentWidget(self.tela_registro)