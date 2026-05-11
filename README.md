# App Desktop - Gestao de Solicitacoes (Operacao do Gerente)

Eu construi este app desktop com backend em Flask + Gmail API + SQLite e frontend em React + Electron.

## Visao do Produto (Escala Enterprise)

Este painel deve evoluir para ser o **painel central do gerente da empresa**, concentrando todas as solicitacoes dos clientes e da operacao interna em um unico lugar.

### Canais de entrada previstos

- E-mail (ja implementado no MVP)
- WhatsApp (leitura e ingestao de mensagens)
- Balcao/atendimento presencial (cadastro manual pelo colaborador)
- Outros canais futuros (formularios, API externa, chatbot, etc.)

### Diretriz de evolucao

- O produto **nao deve ficar restrito a solicitacao de passagem por e-mail**.
- O modelo deve ser multi-solicitacao, com possibilidade de tipos como:
  - passagem
  - reembolso
  - alteracao de reserva
  - suporte ao cliente
  - solicitacoes administrativas
- O fluxo deve permitir triagem, priorizacao, responsavel, SLA e status por etapa.

## Status do meu MVP

Este projeto esta pronto como **MVP interno em modo mock/local**.

### O que ja deixei pronto

- Painel com listagem de pedidos (remetente, assunto/mensagem, data, status e anexo)
- Filtro por status e busca por remetente
- Atualizacao de status
- Abertura de anexo no app padrao do sistema
- Base SQLite local
- Modo mock estavel com seed automatico e rotas de reset/reseed

### Limites atuais

- Execucao em servidor de desenvolvimento (Flask dev server)
- Sem autenticacao de usuario no painel
- Sem monitoramento/alerta de falhas
- Integracao Gmail depende de configuracao OAuth manual

### O que eu preciso fazer para producao real

1. Configurar OAuth2 do Google corretamente no ambiente final (consentimento e usuarios).
2. Rodar o backend com servidor WSGI de producao.
3. Adicionar logs estruturados, retry e observabilidade da sincronizacao.
4. Cobrir API e sincronizacao com testes automatizados.
5. Implementar conectores multicanal (WhatsApp e formulario/balcao).

## Estrutura

- `backend/`: API REST, integracao com Gmail, SQLite e agendamento
- `frontend/`: painel React
- `electron/`: shell desktop

## Pre-requisitos

- Python 3.10+
- Node.js 18+
- Conta Google com Gmail API habilitada (somente se eu for usar modo real)

## Configuracao Gmail OAuth2 (modo real)

1. No Google Cloud Console, habilito a Gmail API.
2. Crio credenciais OAuth Client ID (Desktop app).
3. Salvo o arquivo JSON em:
   - `backend/credentials/credentials.json`
4. Na primeira execucao do backend em modo real, o navegador abre para autorizacao e gera:
   - `backend/credentials/token.json`

## Instalacao

### Backend

```bash
cd backend
pip install -r requirements.txt
```

### Frontend

```bash
cd frontend
npm install
```

### Desktop (Electron)

```bash
cd ..
npm install
```

## Execucao

### Opcao 1: tudo junto (recomendado)

```bash
npm start
```

`npm start` (=`npm run start:mock`) sobe backend mock (`5001`), reseed dos dados mock, frontend (`3000`) e Electron.

### Opcao 2: manual (3 terminais)

```bash
# terminal 1
cd backend
set MOCK_MODE=1
set PORT=5001
python app.py

# terminal 2
cd frontend
npm start

# terminal 3
cd ..
npm run start:electron
```

## API REST

- `GET /health`
- `GET /pedidos` (filtros opcionais: `status`, `empresa`, `remetente`)
- `GET /pedidos/:id`
- `PUT /pedidos/:id/status` body: `{ "status": "novo|visto|em_andamento|concluido" }`
- `GET /anexo/:id` (abre arquivo no app padrao do sistema)
- `POST /mock/reset` (remove pedidos mock)
- `POST /mock/reseed` (recria pedidos mock)

## Banco SQLite

Tabela `pedidos`:

- `id`
- `empresa`
- `remetente`
- `assunto`
- `mensagem`
- `data`
- `arquivo_path`
- `arquivo_nome`
- `status`
- `lido`
- `gmail_message_id` (unico)

## Agendamento

- Em modo real, eu sincronizo com Gmail na inicializacao.
- Em modo real, faco nova verificacao a cada 5 minutos (APScheduler).

## Portas padrao

- Backend Flask: `127.0.0.1:5001`
- Frontend React: `127.0.0.1:3000`

## Comandos mock uteis

```bash
npm run mock:reset
npm run mock:reseed
```
