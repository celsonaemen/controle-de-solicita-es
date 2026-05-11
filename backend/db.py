import os
import sqlite3
from contextlib import closing

DB_PATH = os.path.join(os.path.dirname(__file__), 'pedidos.db')


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_conn()) as conn:
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS pedidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                empresa TEXT NOT NULL,
                remetente TEXT NOT NULL,
                assunto TEXT NOT NULL DEFAULT '',
                mensagem TEXT NOT NULL DEFAULT '',
                data TEXT NOT NULL,
                arquivo_path TEXT NOT NULL,
                arquivo_nome TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'novo',
                lido INTEGER NOT NULL DEFAULT 0,
                gmail_message_id TEXT UNIQUE
            )
            '''
        )
        cols = [r[1] for r in conn.execute("PRAGMA table_info(pedidos)").fetchall()]
        if 'assunto' not in cols:
            conn.execute("ALTER TABLE pedidos ADD COLUMN assunto TEXT NOT NULL DEFAULT ''")
        if 'mensagem' not in cols:
            conn.execute("ALTER TABLE pedidos ADD COLUMN mensagem TEXT NOT NULL DEFAULT ''")
        conn.commit()


def insert_pedido(empresa, remetente, assunto, mensagem, data, arquivo_path, arquivo_nome, gmail_message_id):
    with closing(get_conn()) as conn:
        conn.execute(
            '''
            INSERT OR IGNORE INTO pedidos (empresa, remetente, assunto, mensagem, data, arquivo_path, arquivo_nome, status, lido, gmail_message_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'novo', 0, ?)
            ''',
            (empresa, remetente, assunto, mensagem, data, arquivo_path, arquivo_nome, gmail_message_id),
        )
        conn.commit()


def list_pedidos(status=None, empresa=None, remetente=None):
    query = 'SELECT * FROM pedidos WHERE 1=1'
    params = []
    if status:
        query += ' AND status = ?'
        params.append(status)
    if empresa:
        query += ' AND empresa LIKE ?'
        params.append(f'%{empresa}%')
    if remetente:
        query += ' AND remetente LIKE ?'
        params.append(f'%{remetente}%')
    query += ' ORDER BY datetime(data) DESC, id DESC'

    with closing(get_conn()) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_pedido(pedido_id):
    with closing(get_conn()) as conn:
        row = conn.execute('SELECT * FROM pedidos WHERE id = ?', (pedido_id,)).fetchone()
        return dict(row) if row else None


def update_status(pedido_id, status):
    with closing(get_conn()) as conn:
        conn.execute('UPDATE pedidos SET status = ?, lido = 1 WHERE id = ?', (status, pedido_id))
        conn.commit()


def mark_as_seen(pedido_id):
    with closing(get_conn()) as conn:
        conn.execute('UPDATE pedidos SET lido = 1 WHERE id = ?', (pedido_id,))
        conn.commit()


def clear_mock_pedidos():
    with closing(get_conn()) as conn:
        conn.execute("DELETE FROM pedidos WHERE gmail_message_id LIKE 'mock-msg-%'")
        conn.commit()
