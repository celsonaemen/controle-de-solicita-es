import os
from datetime import datetime, timedelta, timezone

from db import insert_pedido

BASE_DIR = os.path.dirname(__file__)
ATTACHMENTS_DIR = os.path.join(BASE_DIR, 'attachments')


def _ensure_file(path):
    if not os.path.exists(path):
        with open(path, 'wb') as f:
            f.write(b'Arquivo mock para testes')


def seed_mock_data():
    os.makedirs(ATTACHMENTS_DIR, exist_ok=True)
    now = datetime.now(timezone.utc)

    rows = [
        (
            'Cliente Alpha',
            'compras@clientealpha.com',
            'Pedido mensal maio',
            'Segue anexo com solicitação de passagens do mês.',
            (now - timedelta(hours=2)).isoformat(),
            os.path.join(ATTACHMENTS_DIR, 'mock_pedido_alpha.pdf'),
            'mock_pedido_alpha.pdf',
            'mock-msg-001:mock_pedido_alpha.pdf',
        ),
        (
            'Cliente Beta',
            'financeiro@clientebeta.com',
            'Solicitação de passagens',
            'Bom dia, favor considerar o arquivo anexo.',
            (now - timedelta(days=1, hours=1)).isoformat(),
            os.path.join(ATTACHMENTS_DIR, 'mock_pedido_beta.xlsx'),
            'mock_pedido_beta.xlsx',
            'mock-msg-002:mock_pedido_beta.xlsx',
        ),
        (
            'Cliente Gama',
            'rh@clientegama.com',
            'Pedido consolidado',
            'Encaminho pedido consolidado para junho.',
            (now - timedelta(days=2)).isoformat(),
            os.path.join(ATTACHMENTS_DIR, 'mock_pedido_gama.docx'),
            'mock_pedido_gama.docx',
            'mock-msg-003:mock_pedido_gama.docx',
        ),
    ]

    for empresa, remetente, assunto, mensagem, data, arquivo_path, arquivo_nome, msg_id in rows:
        _ensure_file(arquivo_path)
        insert_pedido(
            empresa=empresa,
            remetente=remetente,
            assunto=assunto,
            mensagem=mensagem,
            data=data,
            arquivo_path=arquivo_path,
            arquivo_nome=arquivo_nome,
            gmail_message_id=msg_id,
        )
