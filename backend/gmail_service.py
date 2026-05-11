import base64
import os
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from dateutil import parser as date_parser
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from db import insert_pedido

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
BASE_DIR = os.path.dirname(__file__)
CREDENTIALS_PATH = os.path.join(BASE_DIR, 'credentials', 'credentials.json')
TOKEN_PATH = os.path.join(BASE_DIR, 'credentials', 'token.json')
ATTACHMENTS_DIR = os.path.join(BASE_DIR, 'attachments')


def _sanitize_filename(name):
    return re.sub(r'[^a-zA-Z0-9._-]', '_', name)


def _extract_header(headers, name):
    for h in headers:
        if h.get('name', '').lower() == name.lower():
            return h.get('value', '')
    return ''


def _extract_empresa(subject, sender):
    if subject and '-' in subject:
        return subject.split('-')[0].strip()
    return sender.split('@')[0].strip()


def get_gmail_service():
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(
                    f'Arquivo de credencial não encontrado: {CREDENTIALS_PATH}. '
                    'Baixe do Google Cloud Console e salve nesse caminho.'
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(
                port=0,
                open_browser=False,
                authorization_prompt_message=(
                    "Abra esta URL no navegador para autorizar o Gmail:\n{url}\n"
                ),
            )
        with open(TOKEN_PATH, 'w', encoding='utf-8') as token:
            token.write(creds.to_json())

    return build('gmail', 'v1', credentials=creds)


def _message_datetime(date_header):
    try:
        return parsedate_to_datetime(date_header).astimezone(timezone.utc).isoformat()
    except Exception:
        try:
            return date_parser.parse(date_header).astimezone(timezone.utc).isoformat()
        except Exception:
            return datetime.now(timezone.utc).isoformat()


def _download_attachment(service, message_id, attachment_id):
    attachment = (
        service.users()
        .messages()
        .attachments()
        .get(userId='me', messageId=message_id, id=attachment_id)
        .execute()
    )
    data = attachment.get('data', '')
    if not data:
        return b''
    return base64.urlsafe_b64decode(data.encode('UTF-8'))


def _collect_parts(parts):
    found = []
    for part in parts or []:
        if part.get('parts'):
            found.extend(_collect_parts(part['parts']))
        found.append(part)
    return found


def _iter_attachments(payload):
    parts = _collect_parts(payload.get('parts', []))
    if not parts and payload.get('filename'):
        parts = [payload]
    for part in parts:
        filename = part.get('filename')
        if not filename:
            continue
        ext = os.path.splitext(filename)[1].lower()
        if ext not in {'.xlsx', '.pdf', '.docx'}:
            continue
        body = part.get('body', {})
        attachment_id = body.get('attachmentId')
        if not attachment_id:
            continue
        yield filename, attachment_id


def sync_gmail_to_db():
    os.makedirs(ATTACHMENTS_DIR, exist_ok=True)
    service = get_gmail_service()

    page_token = None
    while True:
        result = (
            service.users()
            .messages()
            .list(
                userId='me',
                q='has:attachment in:inbox',
                maxResults=100,
                pageToken=page_token,
            )
            .execute()
        )
        messages = result.get('messages', [])

        for msg in messages:
            message_id = msg['id']
            full = service.users().messages().get(userId='me', id=message_id, format='full').execute()
            payload = full.get('payload', {})
            headers = payload.get('headers', [])

            sender = _extract_header(headers, 'From')
            subject = _extract_header(headers, 'Subject')
            snippet = full.get('snippet', '')
            date_header = _extract_header(headers, 'Date')
            empresa = _extract_empresa(subject, sender)
            received_at = _message_datetime(date_header)

            for filename, attachment_id in _iter_attachments(payload):
                content = _download_attachment(service, message_id, attachment_id)
                if not content:
                    continue

                safe_name = _sanitize_filename(filename)
                stored_name = f"{message_id}_{safe_name}"
                file_path = os.path.join(ATTACHMENTS_DIR, stored_name)

                if not os.path.exists(file_path):
                    with open(file_path, 'wb') as f:
                        f.write(content)

                insert_pedido(
                    empresa=empresa,
                    remetente=sender,
                    assunto=subject,
                    mensagem=snippet,
                    data=received_at,
                    arquivo_path=file_path,
                    arquivo_nome=filename,
                    gmail_message_id=f'{message_id}:{stored_name}',
                )

        page_token = result.get('nextPageToken')
        if not page_token:
            break
