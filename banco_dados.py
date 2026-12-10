import sys
from dataclasses import dataclass
from pathlib import Path
from PyQt6.QtCore import QStandardPaths  # type: ignore
from PyQt6.QtSql import QSqlDatabase, QSqlQuery  # type: ignore


def obter_pasta_dados() -> Path:
    """
    Retorna a pasta onde o banco de dados e os vídeos gerados devem ser salvos.
    - Em desenvolvimento (executando pelo código): usa a raiz do projeto.
    - Quando compilado/instalado (via PyInstaller/Inno Setup): usa %LOCALAPPDATA%/MonitoramentoPesca.
    """
    if getattr(sys, "frozen", False):
        pasta = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    else:
        pasta = Path(__file__).resolve().parent.parent

    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


# Caminho padrão apontando para a pasta segura de dados
CAMINHO_BANCO_PADRAO = str(obter_pasta_dados() / "banco.db")


def conectar(caminho_banco: str = CAMINHO_BANCO_PADRAO) -> QSqlDatabase:
    """Conecta ao banco SQLite e inicializa o esquema de tabelas e índices."""
    db = QSqlDatabase.addDatabase("QSQLITE")
    db.setDatabaseName(caminho_banco)

    if not db.open():
        raise RuntimeError(f"Não foi possível abrir o banco: {db.lastError().text()}")

    # Ativa suporte a chaves estrangeiras no SQLite
    query_pragma = QSqlQuery(db)
    query_pragma.exec("PRAGMA foreign_keys = ON;")

    # Tabela de cursos
    query_curso = QSqlQuery()
    if not query_curso.exec(
        """ 
        CREATE TABLE IF NOT EXISTS curso (
            id_curso INTEGER PRIMARY KEY,
            nome_curso TEXT NOT NULL,
            carga_horaria_curso INTEGER NOT NULL
        );
        """
    ):
        raise RuntimeError(f"Erro ao criar tabela 'curso': {query_curso.lastError().text()}")

    # Tabela de funcionarios da secretaria 
    query_funcionario_secretaria = QSqlQuery()
    if not query_funcionario_secretaria.exec(
        """
        CREATE TABLE IF NOT EXISTS funcionario_secretaria (
            id_funcionario INTEGER PRIMARY KEY,
            nome TEXT NOT NULL,
            data_nascimento DATE NOT NULL,
            email TEXT NOT NULL,
            hash_senha TEXT NOT NULL,
            salt TEXT NOT NULL
        );
        """
    ):
        raise RuntimeError(f"Erro ao criar tabela 'funcionario_secretaria': {query_funcionario_secretaria.lastError().text()}")

    # Tabela de tipo de atividade complementar 
    query_tipo_atividade = QSqlQuery()
    if not query_tipo_atividade.exec(
        """
        CREATE TABLE IF NOT EXISTS tipo_atividade (
            id_tipo_atividade INTEGER PRIMARY KEY,
            descricao TEXT NOT NULL,
            max_horas_permitidas REAL NOT NULL,
            porcentagem_horas_permitidas REAL NOT NULL
        );
        """
    ):
        raise RuntimeError(f"Erro ao criar tabela 'tipo_atividade': {query_tipo_atividade.lastError().text()}")

    # Tabela de aluno 
    query_aluno = QSqlQuery()
    if not query_aluno.exec(
        """
        CREATE TABLE IF NOT EXISTS aluno (
            matricula INTEGER PRIMARY KEY,
            curso_id_curso INTEGER NOT NULL,
            nome TEXT NOT NULL,
            data_nascimento DATE NOT NULL,
            data_ingresso DATE NOT NULL,
            email TEXT NOT NULL,
            hash_senha TEXT NOT NULL,
            salt TEXT NOT NULL,
            FOREIGN KEY (curso_id_curso) REFERENCES curso (id_curso)
        );
        """
    ):
        raise RuntimeError(f"Erro ao criar tabela 'aluno': {query_aluno.lastError().text()}")

    # Tabela de atividades complementares
    query_atividade = QSqlQuery()
    if not query_atividade.exec(
        """
        CREATE TABLE IF NOT EXISTS atividade_complementar (
            ID_atividade INTEGER PRIMARY KEY AUTOINCREMENT,
            aluno_matricula INTEGER NOT NULL,
            tipo_atividade_id_tipo_atividade INTEGER NOT NULL,
            nome_atividade TEXT NOT NULL,
            horas_comprovadas REAL NOT NULL,
            data_atividade DATE NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Pendente' CHECK (estado IN ('Pendente', 'Aprovado', 'Rejeitado')),
            FOREIGN KEY (aluno_matricula) REFERENCES aluno (matricula),
            FOREIGN KEY (tipo_atividade_id_tipo_atividade) REFERENCES tipo_atividade (id_tipo_atividade)
        );
        """
    ):
        raise RuntimeError(
            f"Erro ao criar tabela 'atividade_complementar': {query_atividade.lastError().text()}"
        )

    return db

def aluno_ja_cadastrado(email:str) -> bool:
    query = QSqlQuery()
    query.prepare("SELECT COUNT(*) FROM aluno WHERE email = :email")
    query.bindValue(":email", email.strip())
    if not query.exec():
        raise RuntimeError(f"Erro ao verificar aluno: {query.lastError().text()}")
    
    if query.next():
        return query.value(0) > 0
    return False

def funcionario_ja_cadastrado(email:str) -> bool:
    query = QSqlQuery()
    query.prepare("SELECT COUNT(*) FROM funcionario_secretaria WHERE email = :email")
    query.bindValue(":email", email.strip())
    if not query.exec():
        raise RuntimeError(f"Erro ao verificar funcionário: {query.lastError().text()}")
    
    if query.next():
        return query.value(0) > 0
    return False


def registrar_aluno(email: str, matricula: int, nome: str, data_nascimento: str, data_ingresso: str, curso_id: int, hash_senha: str, salt: str) -> None:
    query = QSqlQuery()
    query.prepare(
        """
        INSERT INTO aluno (matricula, curso_id_curso, nome, data_nascimento, data_ingresso, email, hash_senha, salt)
        VALUES (:matricula, :curso_id_curso, :nome, :data_nascimento, :data_ingresso, :email, :hash_senha, :salt);
        """
    )
    query.bindValue(":matricula", matricula)
    query.bindValue(":curso_id_curso", curso_id)
    query.bindValue(":nome", nome)
    query.bindValue(":data_nascimento", data_nascimento)
    query.bindValue(":data_ingresso", data_ingresso)
    query.bindValue(":email", email.strip())
    query.bindValue(":hash_senha", hash_senha)
    query.bindValue(":salt", salt)

    if not query.exec():
        raise RuntimeError(f"Erro ao registrar aluno: {query.lastError().text()}")

def registrar_funcionario(email: str, nome: str, data_nascimento: str, hash_senha: str, salt: str) -> None:
    query = QSqlQuery()
    query.prepare(
        """
        INSERT INTO funcionario_secretaria (nome, data_nascimento, email, hash_senha, salt)
        VALUES (:nome, :data_nascimento, :email, :hash_senha, :salt);
        """
    )
    query.bindValue(":nome", nome)
    query.bindValue(":data_nascimento", data_nascimento)
    query.bindValue(":email", email.strip())
    query.bindValue(":hash_senha", hash_senha)
    query.bindValue(":salt", salt)

    if not query.exec():
        raise RuntimeError(f"Erro ao registrar funcionário da secretaria: {query.lastError().text()}")





