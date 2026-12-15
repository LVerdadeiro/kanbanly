"""Dados de exemplo: uma equipe fictícia trabalhando no "Portal do Cliente".

Uso (a partir da raiz do repositório):

    python backend/seed.py            # insere os dados só se o banco estiver vazio
    python backend/seed.py --reset    # apaga todas as tarefas e insere os dados de novo

Na execução normal (`python backend/main.py`) o seed roda sozinho na primeira vez.
"""
import sqlite3
import sys

from db import connect, init_db

# Equipe fictícia: nomes inventados, sem relação com pessoas reais.
TEAM = ["Ana Souza", "Bruno Lima", "Carla Mendes", "Diego Rocha", "Elisa Prado"]

# (status, título, descrição, responsável). A ordem define a posição na coluna.
TASKS = [
    # --- A fazer
    ("a_fazer", "Definir paleta de cores do portal",
     "Escolher cores primárias e neutras com bom contraste e registrar no guia de estilo.", "Elisa Prado"),
    ("a_fazer", "Documentar endpoints da API de pedidos",
     "Descrever rotas, parâmetros e exemplos de resposta no OpenAPI.", "Bruno Lima"),
    ("a_fazer", "Escrever testes de integração do checkout",
     "Cobrir pagamento aprovado, recusado e carrinho vazio.", "Diego Rocha"),
    ("a_fazer", "Revisar textos dos e-mails transacionais",
     "Padronizar o tom de voz e corrigir erros de português nos modelos de e-mail.", "Carla Mendes"),
    ("a_fazer", "Implementar paginação na listagem de clientes",
     "Limitar a 25 itens por página e manter o filtro ao trocar de página.", "Ana Souza"),
    ("a_fazer", "Configurar monitoramento de erros",
     "Enviar exceções não tratadas para a ferramenta de observabilidade do time.", "Diego Rocha"),
    # --- Em andamento
    ("em_andamento", "Implementar login com e-mail e senha",
     "Tela de login, validação dos campos e mensagens de erro claras.", "Ana Souza"),
    ("em_andamento", "Criar tela de histórico de pedidos",
     "Lista com status do pedido, data e valor total, ordenada do mais recente.", "Bruno Lima"),
    ("em_andamento", "Otimizar consulta de relatórios mensais",
     "A consulta leva mais de 8 segundos; avaliar índices e reescrita do SQL.", "Diego Rocha"),
    ("em_andamento", "Prototipar fluxo de recuperação de senha",
     "Protótipo navegável com os passos: pedir link, redefinir e confirmar.", "Elisa Prado"),
    # --- Concluída
    ("concluida", "Configurar repositório e pipeline de CI",
     "Pipeline roda lint e testes a cada push.", "Diego Rocha"),
    ("concluida", "Levantar requisitos com o time comercial",
     "Reunião realizada e requisitos priorizados em um documento compartilhado.", "Carla Mendes"),
    ("concluida", "Criar layout da página inicial",
     "Versões desktop e mobile aprovadas pelo time de produto.", "Elisa Prado"),
    ("concluida", "Modelar o banco de dados de clientes",
     "Diagrama das tabelas de clientes, endereços e contatos revisado pelo time.", "Ana Souza"),
    ("concluida", "Definir política de versionamento",
     "Adotado versionamento semântico e convenção de mensagens de commit.", "Bruno Lima"),
]


def seed(conn: sqlite3.Connection, *, reset: bool = False) -> int:
    """Insere os dados de exemplo. Retorna quantas tarefas foram inseridas.

    Sem `reset`, não faz nada se já existir alguma tarefa (nunca sobrescreve dados do usuário).
    """
    if reset:
        conn.execute("DELETE FROM tasks")
        conn.execute("DELETE FROM sqlite_sequence WHERE name = 'tasks'")
    elif conn.execute("SELECT 1 FROM tasks LIMIT 1").fetchone():
        return 0

    next_position: dict[str, int] = {}
    for status, title, description, assignee in TASKS:
        position = next_position.get(status, 0)
        next_position[status] = position + 1
        conn.execute(
            "INSERT INTO tasks (title, description, assignee, status, position) VALUES (?, ?, ?, ?, ?)",
            (title, description, assignee, status, position),
        )
    conn.commit()
    return len(TASKS)


def main() -> None:
    init_db()
    conn = connect()
    try:
        inserted = seed(conn, reset="--reset" in sys.argv[1:])
    finally:
        conn.close()
    print(f"{inserted} tarefas inseridas." if inserted else "Banco já tem tarefas; nada foi alterado (use --reset).")


if __name__ == "__main__":
    main()
