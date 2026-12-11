# Aplicativo de Horas Complementares

Aplicativo desktop para alunos enviarem atividades complementares e acompanharem
as horas aproveitadas, e para funcionários da secretaria analisarem os envios e
manterem os cursos e tipos de atividade.

## Funcionalidades

### Alunos

- Consultar atividades enviadas, estado, horas comprovadas e horas válidas.
- Acompanhar o total de horas válidas em relação às 120 horas necessárias.
- Enviar uma atividade com tipo, nome, horas comprovadas, data e certificado
  opcional em PDF ou imagem.
- Ver uma estimativa das horas que serão aproveitadas se a atividade for
  aprovada pela secretaria.
- Excluir uma atividade própria. A exclusão também remove o certificado
  correspondente quando ele estiver na pasta de certificados do aplicativo.

### Secretaria

- Consultar atividades enviadas por todos os alunos e abrir os certificados.
- Aprovar ou reprovar atividades pendentes.
- Cadastrar cursos.
- Cadastrar, listar, editar e excluir tipos de atividade. Um tipo associado a
  atividades não pode ser excluído.

## Regras de aproveitamento de horas

As horas aproveitadas por atividade são calculadas pela multiplicação das horas
comprovadas pelo percentual permitido no tipo de atividade. O total aproveitado
em cada tipo não pode ultrapassar o máximo de horas definido para aquela
categoria.

Somente atividades aprovadas contam para as horas válidas do aluno. Atividades
pendentes ou reprovadas aparecem na lista, mas contam como zero até serem
aprovadas. Ao enviar uma atividade, o aplicativo informa a estimativa caso ela
seja aprovada; essa estimativa considera as horas já aproveitadas em atividades
aprovadas da mesma categoria.

## Requisitos

- Python 3
- PyQt6
- qt-material
- argon2-cffi

## Instalação e execução

No PowerShell, na pasta do projeto:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install PyQt6 qt-material argon2-cffi
python main.py
```

Se o comando `py` não estiver disponível, use `python -m venv .venv` no
primeiro passo e siga os demais comandos.

## Primeiro uso

1. Abra **Registrar** e crie uma conta de funcionário.
2. Entre usando o perfil **Funcionário**.
3. Na aba **Cursos**, cadastre os cursos disponíveis.
4. Na aba **Tipos de atividade**, cadastre as categorias, seus limites de horas
   e percentuais permitidos.
5. Os alunos podem então criar uma conta associada a um curso, entrar pelo
   perfil **Aluno** e enviar atividades.
6. A secretaria analisa os envios no painel. As horas só passam a contar depois
   da aprovação.

## Dados locais

- O banco SQLite é criado como `banco.db` no diretório de trabalho usado para
  iniciar o programa.
- Os certificados enviados são copiados para uma pasta `certificados` no
  diretório de dados determinado pelo aplicativo. O caminho de cada arquivo é
  guardado junto à atividade.
- Senhas são armazenadas como hashes Argon2; não são salvas em texto puro.
- Ao abrir um banco de uma versão anterior, o aplicativo adiciona a coluna
  necessária para guardar o caminho do certificado.

Mantenha uma cópia de segurança do banco e da pasta de certificados para
preservar os registros e seus anexos.

## Arquivos principais

- `main.py`: inicializa a aplicação, configura o tema e abre a janela.
- `main_window.py`: telas de login, registro, aluno e secretaria.
- `banco_dados.py`: esquema SQLite, consultas, cadastros e regras de horas.
