# Quadro de Tarefas (Kanbanly)

Sistema web de controle de tarefas para uma equipe, em formato de quadro kanban.
Projeto de demonstração: back-end em **Python (FastAPI) + SQLite** e front-end em **HTML, CSS e JavaScript puro**, sem etapa de build. Um único comando sobe tudo.

![Quadro kanban com as colunas A fazer, Em andamento e Concluída](docs/quadro.png)

## O problema

Equipes pequenas costumam controlar tarefas em planilhas, mensagens soltas ou na memória de cada pessoa. O resultado é conhecido:

- ninguém sabe ao certo **o que está parado, em andamento ou concluído**;
- fica difícil ver **quanto cada pessoa tem nas mãos**;
- atualizar o status dá trabalho, então a informação envelhece rápido.

Este projeto resolve isso com um quadro visual: cada tarefa é um cartão que se **arrasta** entre as colunas, o **responsável** aparece no próprio cartão, dá para **filtrar por pessoa** e um **contador por status** mostra o andamento de relance.

## O que o sistema faz

- Quadro com três colunas: **A fazer**, **Em andamento** e **Concluída**.
- **Arrastar e soltar** para mudar a tarefa de coluna ou reordená-la dentro da coluna.
- **Criar e editar** tarefas em um modal (título, descrição, responsável e status), além de **excluir** com confirmação.
- **Filtro por responsável**; os contadores acompanham o filtro.
- **Contador por status** nas colunas e um resumo no topo.
- Layout **responsivo**: três colunas no desktop, uma coluna no celular.
- **Dados de exemplo** (equipe fictícia de 5 pessoas e 15 tarefas) carregados na primeira execução.

| Edição em modal | Filtro por responsável |
|---|---|
| ![Modal de edição de tarefa](docs/modal-edicao.png) | ![Quadro filtrado pelo responsável Diego Rocha](docs/filtro-responsavel.png) |

<p align="center">
  <img src="docs/mobile.png" alt="Quadro no celular, com as colunas empilhadas" width="320">
</p>

## Como rodar

Requisitos: **Python 3.10 ou superior**.

Na raiz do repositório:

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python backend/main.py
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
python backend/main.py
```

Depois abra **http://127.0.0.1:8000** no navegador. A documentação interativa da API fica em **http://127.0.0.1:8000/docs**.

Na primeira execução o banco (`backend/kanban.db`) é criado e preenchido com os dados de exemplo. Para voltar ao estado inicial:

```bash
python backend/seed.py --reset
```

### Configuração (opcional)

| Variável | Padrão | Para que serve |
|---|---|---|
| `KANBAN_PORT` | `8000` | Porta do servidor |
| `KANBAN_HOST` | `127.0.0.1` | Endereço em que o servidor escuta |
| `KANBAN_DB` | `backend/kanban.db` | Caminho do arquivo SQLite |
| `KANBAN_AUTOSEED` | `1` | Com `0`, não carrega os dados de exemplo |

> **Atenção:** por padrão o servidor só aceita conexões do próprio computador (`127.0.0.1`) e a API **não tem login**. Não use `KANBAN_HOST=0.0.0.0` nem publique na internet sem antes adicionar autenticação.

## Testes

```bash
pip install -r tests/requirements.txt
python -m pytest tests
```

Os testes usam um banco SQLite temporário; o seu `kanban.db` não é tocado. Eles cobrem criação, edição, movimentação entre colunas, filtro, contadores, exclusão, validação, requisições paralelas, o seed e o servidor de arquivos estáticos.

## Estrutura do repositório

```
.
├── backend/
│   ├── main.py            # API FastAPI + servidor dos arquivos do frontend
│   ├── db.py              # conexão e schema do SQLite
│   ├── schemas.py         # modelos de entrada e saída (Pydantic)
│   ├── seed.py            # dados de exemplo
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js             # JavaScript puro, sem dependências
├── tests/                 # testes automatizados (pytest)
├── docs/                  # prints usados neste README
└── README.md
```

## API

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/tasks?assignee=` | Lista as tarefas (filtro opcional por responsável) |
| `POST` | `/api/tasks` | Cria uma tarefa, no fim da coluna |
| `GET` | `/api/tasks/{id}` | Busca uma tarefa |
| `PUT` | `/api/tasks/{id}` | Edita título, descrição e responsável |
| `PATCH` | `/api/tasks/{id}/move` | Muda o status e a posição (arrastar e soltar) |
| `DELETE` | `/api/tasks/{id}` | Exclui a tarefa |
| `GET` | `/api/stats?assignee=` | Contador por status |
| `GET` | `/api/assignees` | Lista de responsáveis |

Valores de `status`: `a_fazer`, `em_andamento` e `concluida`.

## Decisões e limitações

- **SQLite com a biblioteca padrão** (`sqlite3`), sem ORM: o esquema tem uma única tabela, então o SQL direto fica mais simples de ler.
- **Ordem dentro da coluna:** cada tarefa tem um campo `position`, que o servidor renumera a cada movimentação ou exclusão.
- **Servidor de arquivos estáticos:** o FastAPI serve apenas a pasta `frontend/`; nada fora dela é exposto.
- **Sem autenticação:** é uma demo local. O responsável é um texto livre, não um usuário cadastrado.
- **Arrastar no celular:** o arrastar e soltar do navegador (HTML5) não funciona com toque. Nesse caso, mude o status pelo campo "Status" do modal de edição.
