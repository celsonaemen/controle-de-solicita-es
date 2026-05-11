import os
from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask, jsonify, request
from flask_cors import CORS

from db import clear_mock_pedidos, get_pedido, init_db, list_pedidos, mark_as_seen, update_status
from gmail_service import sync_gmail_to_db
from mock_data import seed_mock_data

VALID_STATUS = {'novo', 'visto', 'em_andamento', 'concluido'}

app = Flask(__name__)
CORS(
    app,
    resources={
        r"/*": {
            "origins": [
                "http://localhost:3000",
                "http://127.0.0.1:3000",
            ]
        }
    },
)

scheduler = BackgroundScheduler(daemon=True)


def run_sync():
    try:
        sync_gmail_to_db()
    except Exception as exc:
        print(f'[sync] erro: {exc}')


def is_mock_mode():
    return os.environ.get('MOCK_MODE', '1') == '1'


def _require_local_write_access():
    remote = request.remote_addr or ''
    if remote not in {'127.0.0.1', '::1'}:
        return jsonify({'error': 'Acesso não autorizado'}), 403

    origin = request.headers.get('Origin', '')
    if origin and origin not in {'http://localhost:3000', 'http://127.0.0.1:3000'}:
        return jsonify({'error': 'Origem não autorizada'}), 403

    expected_token = os.environ.get('APP_WRITE_TOKEN')
    if expected_token:
        provided_token = request.headers.get('X-App-Write-Token', '')
        if provided_token != expected_token:
            return jsonify({'error': 'Token de escrita inválido'}), 403
    return None


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'ok': True})


@app.route('/pedidos', methods=['GET'])
def pedidos():
    status = request.args.get('status')
    empresa = request.args.get('empresa')
    remetente = request.args.get('remetente')
    items = list_pedidos(status=status, empresa=empresa, remetente=remetente)
    return jsonify(items)


@app.route('/pedidos/<int:pedido_id>', methods=['GET'])
def pedido_detail(pedido_id):
    pedido = get_pedido(pedido_id)
    if not pedido:
        return jsonify({'error': 'Pedido não encontrado'}), 404
    mark_as_seen(pedido_id)
    pedido['lido'] = 1
    return jsonify(pedido)


@app.route('/pedidos/<int:pedido_id>/status', methods=['PUT'])
def pedido_status(pedido_id):
    access_error = _require_local_write_access()
    if access_error:
        return access_error

    data = request.get_json(silent=True) or {}
    status = data.get('status')
    if status not in VALID_STATUS:
        return jsonify({'error': f'Status inválido. Use: {sorted(VALID_STATUS)}'}), 400

    pedido = get_pedido(pedido_id)
    if not pedido:
        return jsonify({'error': 'Pedido não encontrado'}), 404

    update_status(pedido_id, status)
    updated = get_pedido(pedido_id)
    return jsonify(updated)


@app.route('/anexo/<int:pedido_id>', methods=['GET'])
def open_attachment(pedido_id):
    pedido = get_pedido(pedido_id)
    if not pedido:
        return jsonify({'error': 'Pedido não encontrado'}), 404

    path = pedido['arquivo_path']
    if not os.path.exists(path):
        return jsonify({'error': 'Arquivo não encontrado no disco'}), 404

    remote = request.remote_addr or ''
    if remote not in {'127.0.0.1', '::1'}:
        return jsonify({'error': 'Acesso não autorizado'}), 403

    origin = request.headers.get('Origin', '')
    if origin and origin not in {'http://localhost:3000', 'http://127.0.0.1:3000'}:
        return jsonify({'error': 'Origem não autorizada'}), 403

    try:
        os.startfile(path)
        return jsonify({'ok': True, 'path': path})
    except Exception as exc:
        return jsonify({'error': f'Falha ao abrir anexo: {exc}'}), 500


@app.route('/mock/reset', methods=['POST'])
def mock_reset():
    access_error = _require_local_write_access()
    if access_error:
        return access_error

    if not is_mock_mode():
        return jsonify({'error': 'Rota disponível apenas em modo mock'}), 400
    clear_mock_pedidos()
    return jsonify({'ok': True})


@app.route('/mock/reseed', methods=['POST'])
def mock_reseed():
    access_error = _require_local_write_access()
    if access_error:
        return access_error

    if not is_mock_mode():
        return jsonify({'error': 'Rota disponível apenas em modo mock'}), 400
    clear_mock_pedidos()
    seed_mock_data()
    return jsonify({'ok': True})


if __name__ == '__main__':
    init_db()
    if is_mock_mode():
        seed_mock_data()
        print('[mock] modo mock ativo. Gmail desativado.')
    else:
        run_sync()
        scheduler.add_job(run_sync, 'interval', minutes=5, id='gmail_sync', replace_existing=True)
        scheduler.start()
    port = int(os.environ.get('PORT', '5001'))
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'
    app.run(host='127.0.0.1', port=port, debug=debug)
