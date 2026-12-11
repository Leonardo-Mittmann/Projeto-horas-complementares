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
CAMINHO_BANCO_PADRAO = "banco.db"


@dataclass(frozen=True)
class AtividadeAluno:
    id_atividade: int
    nome_atividade: str
    tipo_atividade: str
    horas_comprovadas: float
    data_atividade: str
    estado: str
    id_tipo_atividade: int
    max_horas_permitidas: float
    porcentagem_horas_permitidas: float
    caminho_comprovante: str | None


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
            caminho_comprovante TEXT,
            FOREIGN KEY (aluno_matricula) REFERENCES aluno (matricula),
            FOREIGN KEY (tipo_atividade_id_tipo_atividade) REFERENCES tipo_atividade (id_tipo_atividade)
        );
        """
    ):
        raise RuntimeError(
            f"Erro ao criar tabela 'atividade_complementar': {query_atividade.lastError().text()}"
        )

    query_colunas_atividade = QSqlQuery(db)
    if not query_colunas_atividade.exec("PRAGMA table_info(atividade_complementar)"):
        raise RuntimeError(
            "Erro ao verificar o esquema das atividades: "
            f"{query_colunas_atividade.lastError().text()}"
        )
    colunas_atividade = set()
    while query_colunas_atividade.next():
        colunas_atividade.add(str(query_colunas_atividade.value(1)))

    if "caminho_comprovante" not in colunas_atividade:
        query_migracao = QSqlQuery(db)
        if not query_migracao.exec(
            "ALTER TABLE atividade_complementar ADD COLUMN caminho_comprovante TEXT"
        ):
            raise RuntimeError(
                "Erro ao adicionar o caminho do comprovante: "
                f"{query_migracao.lastError().text()}"
            )

    return db


def obter_matricula_por_email(email: str) -> int:
    query = QSqlQuery()
    query.prepare("SELECT matricula FROM aluno WHERE email = :email")
    query.bindValue(":email", email.strip())
    if not query.exec():
        raise RuntimeError(f"Erro ao buscar matrícula do aluno: {query.lastError().text()}")
    if not query.next():
        raise RuntimeError("Aluno não encontrado.")
    return int(query.value(0))


def listar_tipos_atividade() -> list[tuple[int, str]]:
    query = QSqlQuery()
    if not query.exec(
        "SELECT id_tipo_atividade, descricao FROM tipo_atividade "
        "ORDER BY descricao COLLATE NOCASE"
    ):
        raise RuntimeError(
            f"Erro ao listar tipos de atividade: {query.lastError().text()}"
        )

    tipos = []
    while query.next():
        tipos.append((int(query.value(0)), str(query.value(1))))
    return tipos


def listar_tipos_atividade_com_detalhes() -> list[tuple[int, str, float, float]]:
    query = QSqlQuery()
    if not query.exec(
        """
        SELECT
            id_tipo_atividade,
            descricao,
            max_horas_permitidas,
            porcentagem_horas_permitidas
        FROM tipo_atividade
        ORDER BY descricao COLLATE NOCASE
        """
    ):
        raise RuntimeError(
            f"Erro ao listar tipos de atividade: {query.lastError().text()}"
        )

    tipos = []
    while query.next():
        tipos.append(
            (
                int(query.value(0)),
                str(query.value(1)),
                float(query.value(2)),
                float(query.value(3)),
            )
        )
    return tipos


def atualizar_tipo_atividade(
    id_tipo_atividade: int,
    descricao: str,
    max_horas_permitidas: float,
    porcentagem_horas_permitidas: float,
) -> bool:
    query = QSqlQuery()
    query.prepare(
        """
        UPDATE tipo_atividade
        SET descricao = :descricao,
            max_horas_permitidas = :max_horas_permitidas,
            porcentagem_horas_permitidas = :porcentagem_horas_permitidas
        WHERE id_tipo_atividade = :id_tipo_atividade
        """
    )
    query.bindValue(":descricao", descricao.strip())
    query.bindValue(":max_horas_permitidas", max_horas_permitidas)
    query.bindValue(":porcentagem_horas_permitidas", porcentagem_horas_permitidas)
    query.bindValue(":id_tipo_atividade", id_tipo_atividade)
    if not query.exec():
        raise RuntimeError(
            f"Erro ao editar tipo de atividade: {query.lastError().text()}"
        )
    return query.numRowsAffected() == 1


def deletar_tipo_atividade(id_tipo_atividade: int) -> bool:
    query_uso = QSqlQuery()
    query_uso.prepare(
        """
        SELECT COUNT(*)
        FROM atividade_complementar
        WHERE tipo_atividade_id_tipo_atividade = :id_tipo_atividade
        """
    )
    query_uso.bindValue(":id_tipo_atividade", id_tipo_atividade)
    if not query_uso.exec():
        raise RuntimeError(
            "Erro ao verificar uso do tipo de atividade: "
            f"{query_uso.lastError().text()}"
        )
    if query_uso.next() and int(query_uso.value(0)) > 0:
        return False

    query = QSqlQuery()
    query.prepare(
        "DELETE FROM tipo_atividade WHERE id_tipo_atividade = :id_tipo_atividade"
    )
    query.bindValue(":id_tipo_atividade", id_tipo_atividade)
    if not query.exec():
        raise RuntimeError(
            f"Erro ao deletar tipo de atividade: {query.lastError().text()}"
        )
    return query.numRowsAffected() == 1


def listar_atividades_aluno(matricula: int) -> list[AtividadeAluno]:
    query = QSqlQuery()
    query.prepare(
        """
        SELECT
            ac.ID_atividade,
            ac.nome_atividade,
            ta.descricao,
            ac.horas_comprovadas,
            ac.data_atividade,
            ac.estado,
            ta.id_tipo_atividade,
            ta.max_horas_permitidas,
            ta.porcentagem_horas_permitidas,
            ac.caminho_comprovante
        FROM atividade_complementar AS ac
        JOIN tipo_atividade AS ta
            ON ta.id_tipo_atividade = ac.tipo_atividade_id_tipo_atividade
        WHERE ac.aluno_matricula = :matricula
        ORDER BY ac.ID_atividade
        """
    )
    query.bindValue(":matricula", matricula)
    if not query.exec():
        raise RuntimeError(
            f"Erro ao listar atividades do aluno: {query.lastError().text()}"
        )

    atividades = []
    while query.next():
        caminho_comprovante = query.value(9)
        atividades.append(
            AtividadeAluno(
                id_atividade=int(query.value(0)),
                nome_atividade=str(query.value(1)),
                tipo_atividade=str(query.value(2)),
                horas_comprovadas=float(query.value(3)),
                data_atividade=str(query.value(4)),
                estado=str(query.value(5)),
                id_tipo_atividade=int(query.value(6)),
                max_horas_permitidas=float(query.value(7)),
                porcentagem_horas_permitidas=float(query.value(8)),
                caminho_comprovante=(
                    str(caminho_comprovante) if caminho_comprovante else None
                ),
            )
        )
    return atividades


def deletar_atividade_aluno(
    id_atividade: int, matricula: int
) -> tuple[bool, str | None]:
    query_comprovante = QSqlQuery()
    query_comprovante.prepare(
        """
        SELECT caminho_comprovante
        FROM atividade_complementar
        WHERE ID_atividade = :id_atividade AND aluno_matricula = :matricula
        """
    )
    query_comprovante.bindValue(":id_atividade", id_atividade)
    query_comprovante.bindValue(":matricula", matricula)
    if not query_comprovante.exec():
        raise RuntimeError(
            "Erro ao buscar certificado da atividade: "
            f"{query_comprovante.lastError().text()}"
        )
    if not query_comprovante.next():
        return False, None

    caminho_comprovante = query_comprovante.value(0)
    caminho = str(caminho_comprovante) if caminho_comprovante else None
    query_comprovante.finish()

    query = QSqlQuery()
    query.prepare(
        """
        DELETE FROM atividade_complementar
        WHERE ID_atividade = :id_atividade AND aluno_matricula = :matricula
        """
    )
    query.bindValue(":id_atividade", id_atividade)
    query.bindValue(":matricula", matricula)
    if not query.exec():
        raise RuntimeError(
            f"Erro ao deletar atividade complementar: {query.lastError().text()}"
        )
    if query.numRowsAffected() != 1:
        return False, None
    return True, caminho


def calcular_horas_validas(
    atividades: list[AtividadeAluno],
) -> dict[int, float]:
    horas_por_tipo: dict[int, float] = {}
    horas_por_atividade: dict[int, float] = {}

    for atividade in atividades:
        if atividade.estado != "Aprovado":
            horas_por_atividade[atividade.id_atividade] = 0.0
            continue

        ja_aproveitadas = horas_por_tipo.get(atividade.id_tipo_atividade, 0.0)
        restantes = max(0.0, atividade.max_horas_permitidas - ja_aproveitadas)
        horas_proporcionais = max(
            0.0,
            atividade.horas_comprovadas
            * atividade.porcentagem_horas_permitidas
            / 100,
        )
        horas_validas = round(min(horas_proporcionais, restantes), 2)
        horas_por_tipo[atividade.id_tipo_atividade] = round(
            ja_aproveitadas + horas_validas, 2
        )
        horas_por_atividade[atividade.id_atividade] = horas_validas

    return horas_por_atividade


def estimar_horas_validas_atividade(
    matricula: int,
    tipo_atividade_id: int,
    horas_comprovadas: float,
) -> float:
    tipos = {
        id_tipo: (max_horas, porcentagem)
        for id_tipo, _, max_horas, porcentagem in listar_tipos_atividade_com_detalhes()
    }
    if tipo_atividade_id not in tipos:
        raise RuntimeError("O tipo de atividade selecionado não foi encontrado.")

    max_horas, porcentagem = tipos[tipo_atividade_id]
    atividades = listar_atividades_aluno(matricula)
    horas_existentes_por_atividade = calcular_horas_validas(atividades)
    horas_ja_aproveitadas = sum(
        horas_existentes_por_atividade[atividade.id_atividade]
        for atividade in atividades
        if atividade.id_tipo_atividade == tipo_atividade_id
    )
    horas_proporcionais = max(0.0, horas_comprovadas * porcentagem / 100)
    horas_restantes = max(0.0, max_horas - horas_ja_aproveitadas)
    return round(min(horas_proporcionais, horas_restantes), 2)


def registrar_atividade(
    matricula: int,
    tipo_atividade_id: int,
    nome_atividade: str,
    horas_comprovadas: float,
    data_atividade: str,
    caminho_comprovante: str | None,
) -> None:
    query = QSqlQuery()
    query.prepare(
        """
        INSERT INTO atividade_complementar (
            aluno_matricula,
            tipo_atividade_id_tipo_atividade,
            nome_atividade,
            horas_comprovadas,
            data_atividade,
            caminho_comprovante
        )
        VALUES (
            :aluno_matricula,
            :tipo_atividade_id,
            :nome_atividade,
            :horas_comprovadas,
            :data_atividade,
            :caminho_comprovante
        )
        """
    )
    query.bindValue(":aluno_matricula", matricula)
    query.bindValue(":tipo_atividade_id", tipo_atividade_id)
    query.bindValue(":nome_atividade", nome_atividade.strip())
    query.bindValue(":horas_comprovadas", horas_comprovadas)
    query.bindValue(":data_atividade", data_atividade)
    query.bindValue(":caminho_comprovante", caminho_comprovante)
    if not query.exec():
        raise RuntimeError(
            f"Erro ao registrar atividade complementar: {query.lastError().text()}"
        )


def verificar_email_existente(email: str, conta = "Aluno") -> bool:
    """
    Verifica se o e-mail fornecido já está registrado no banco de dados.
    Retorna True se o e-mail existir, caso contrário, retorna False.
    """
    query = QSqlQuery()
    
    if conta == "Aluno":
        query.prepare("SELECT COUNT(*) FROM aluno WHERE email = :email")
    elif conta == "Funcionário":
        query.prepare("SELECT COUNT(*) FROM funcionario_secretaria WHERE email = :email")
    else:
        raise ValueError("Tipo de conta inválido. Use 'Aluno' ou 'Funcionário'.")

    query.bindValue(":email", email.strip())
    if not query.exec():
        raise RuntimeError(f"Erro ao verificar e-mail: {query.lastError().text()}")
    
    if query.next():
        count = query.value(0)
        return count > 0

    return False

def listar_cursos() -> list[tuple[int, str]]:
    """Retorna o ID e o nome de cada curso cadastrado."""
    query = QSqlQuery()
    if not query.exec(
        "SELECT id_curso, nome_curso FROM curso ORDER BY nome_curso COLLATE NOCASE"
    ):
        raise RuntimeError(f"Erro ao listar cursos: {query.lastError().text()}")

    cursos = []
    while query.next():
        cursos.append((int(query.value(0)), str(query.value(1))))
    return cursos

def atualizar_estado_atividade(id_atividade: int, estado: str) -> bool:
    if estado not in ("Aprovado", "Rejeitado"):
        raise ValueError("O estado deve ser 'Aprovado' ou 'Rejeitado'.")

    query = QSqlQuery()
    query.prepare(
        """
        UPDATE atividade_complementar
        SET estado = :estado
        WHERE ID_atividade = :id_atividade AND estado = 'Pendente'
        """
    )
    query.bindValue(":estado", estado)
    query.bindValue(":id_atividade", id_atividade)
    if not query.exec():
        raise RuntimeError(
            f"Erro ao atualizar atividade complementar: {query.lastError().text()}"
        )
    return query.numRowsAffected() == 1

def cadastrar_curso(nome_curso: str, carga_horaria_curso: int) -> None:
    query = QSqlQuery()
    query.prepare(
        """
        INSERT INTO curso (nome_curso, carga_horaria_curso)
        VALUES (:nome_curso, :carga_horaria_curso)
        """
    )
    query.bindValue(":nome_curso", nome_curso.strip())
    query.bindValue(":carga_horaria_curso", carga_horaria_curso)
    if not query.exec():
        raise RuntimeError(f"Erro ao cadastrar curso: {query.lastError().text()}")

def cadastrar_tipo_atividade(
    descricao: str,
    max_horas_permitidas: float,
    porcentagem_horas_permitidas: float,
) -> None:
    query = QSqlQuery()
    query.prepare(
        """
        INSERT INTO tipo_atividade (
            descricao,
            max_horas_permitidas,
            porcentagem_horas_permitidas
        )
        VALUES (
            :descricao,
            :max_horas_permitidas,
            :porcentagem_horas_permitidas
        )
        """
    )
    query.bindValue(":descricao", descricao.strip())
    query.bindValue(":max_horas_permitidas", max_horas_permitidas)
    query.bindValue(":porcentagem_horas_permitidas", porcentagem_horas_permitidas)
    if not query.exec():
        raise RuntimeError(
            f"Erro ao cadastrar tipo de atividade: {query.lastError().text()}"
        )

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

def validar_senha(email: str, hash_senha: str, conta = "Aluno") -> bool:
    """
    Valida a senha fornecida para o usuário com o e-mail especificado.
    Retorna True se a senha estiver correta, caso contrário, retorna False.
    """
    query = QSqlQuery()
    
    if conta == "Aluno":
        query.prepare("SELECT hash_senha, salt FROM aluno WHERE email = :email")
    elif conta == "Funcionário":
        query.prepare("SELECT hash_senha, salt FROM funcionario_secretaria WHERE email = :email")
    else:
        raise ValueError("Tipo de conta inválido. Use 'Aluno' ou 'Funcionário'.")

    query.bindValue(":email", email.strip())
    if not query.exec():
        raise RuntimeError(f"Erro ao validar senha: {query.lastError().text()}")
    
    if query.next():
        hash_armazenado = query.value(0)
        salt_armazenado = query.value(1)
        

        return hash_senha == hash_armazenado

    return False

def obter_hash_e_salt(email: str, conta = "Aluno") -> tuple[str, str]:
    """
    Retorna o hash da senha e o salt para o usuário com o e-mail especificado.
    """
    query = QSqlQuery()
    
    if conta == "Aluno":
        query.prepare("SELECT hash_senha, salt FROM aluno WHERE email = :email")
    elif conta == "Funcionário":
        query.prepare("SELECT hash_senha, salt FROM funcionario_secretaria WHERE email = :email")
    else:
        raise ValueError("Tipo de conta inválido. Use 'Aluno' ou 'Funcionário'.")

    query.bindValue(":email", email.strip())
    if not query.exec():
        raise RuntimeError(f"Erro ao obter hash e salt: {query.lastError().text()}")
    
    if query.next():
        hash_armazenado = query.value(0)
        salt_armazenado = query.value(1)
        return hash_armazenado, salt_armazenado

    raise RuntimeError("Usuário não encontrado.")


