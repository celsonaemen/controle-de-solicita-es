# Controle de Solicitações

MVP local de uma aplicação desktop para visualizar, filtrar e atualizar solicitações armazenadas localmente. O projeto combina uma API Flask, uma interface React, um shell Electron e persistência SQLite.

O fluxo atual é orientado a solicitações recebidas por e-mail. O projeto está em desenvolvimento e não é apresentado como sistema omnichannel, plataforma enterprise ou aplicação de produção.

## Status

### Implementado

- API local em Flask executada em `127.0.0.1:5001`;
- interface React executada em `127.0.0.1:3000`;
- shell Electron que abre a interface React local;
- persistência local em SQLite na tabela `pedidos`;
- modo mock com seed, reset e reseed;
- listagem de solicitações;
- filtros por status, empresa e remetente;
- filtragem local por intervalo de datas;
- ordenação e paginação no frontend;
- atualização de status entre `novo`, `visto`, `em_andamento` e `concluido`;
- marcação de uma solicitação como lida ao consultá-la;
- abertura de anexos pelo aplicativo padrão do Windows;
- integração Gmail em modo não mock para localizar mensagens da caixa de entrada com anexos e importar anexos `.xlsx`, `.pdf` e `.docx`;
- armazenamento local dos anexos importados;
- sincronização inicial do Gmail e sincronização periódica a cada cinco minutos quando `MOCK_MODE` não está ativo.

### Planejado ou não implementado

O código atual não implementa:

- WhatsApp;
- atendimento de balcão;
- conectores adicionais de canais;
- autenticação de usuários no painel;
- SLA operacional ou integração com uma ferramenta de SLA;
- notificações;
- servidor WSGI para execução do backend;
- observabilidade, retry e cobertura automatizada ampla da sincronização.

Esses itens aparecem como direção de evolução na documentação anterior, mas não fazem parte do fluxo implementado neste repositório.

## Arquitetura

```text
Gmail API (modo real, somente leitura)
              |
              v
       Flask / Python API
              |
              v
       SQLite + anexos locais
              ^
              |
      React frontend (HTTP)
              ^
              |
      Electron BrowserWindow
```

- **Flask:** expõe a API local, inicializa o banco, executa o modo mock ou sincroniza o Gmail.
- **React:** consulta a API, apresenta a tabela, aplica filtros/ordenação/paginação e solicita alterações de status ou abertura de anexos.
- **Electron:** cria uma janela desktop com `contextIsolation: true` e `nodeIntegration: false`, carregando `http://127.0.0.1:3000`. Ele funciona como shell da interface local; a lógica da aplicação permanece no React e no Flask.
- **SQLite:** armazena as solicitações e seus metadados localmente.
- **Gmail:** é uma fonte opcional no modo real. No modo mock, o Gmail é desativado e dados de demonstração são gerados localmente.

## Fluxo de uma solicitação

### Modo mock

1. O backend inicia o SQLite.
2. O seed cria registros de demonstração.
3. O React consulta `GET /pedidos`.
4. O usuário filtra, ordena e pagina os resultados no painel.
5. Alterações de status são enviadas à API local.
6. O Electron apresenta o frontend em uma janela desktop.

### Modo Gmail

1. O backend obtém autorização OAuth para o escopo `gmail.readonly`.
2. A API Gmail procura mensagens com anexos na caixa de entrada usando `has:attachment in:inbox`.
3. O projeto lê os metadados da mensagem e baixa somente anexos `.xlsx`, `.pdf` e `.docx`.
4. Os arquivos são gravados em `backend/attachments/` e seus metadados são inseridos na tabela `pedidos`.
5. O frontend consulta os registros locais por meio da API Flask.
6. O agendador repete a sincronização a cada cinco minutos enquanto o backend estiver no modo real.

A integração implementada é de leitura/importação. O código não envia e-mails nem altera mensagens do Gmail.

## Stack

### Frontend

- React 18;
- React DOM;
- Create React App via `react-scripts`.

A interface contém filtros por status, empresa, remetente e data, ordenação, paginação, atualização de status, mensagens de erro/sucesso e abertura de anexos.

### Backend

- Python;
- Flask;
- Flask-CORS;
- APScheduler;
- `python-dateutil`.

### Desktop

- Electron;
- `concurrently` e `wait-on` para a execução local coordenada.

### Data

- SQLite via `sqlite3`;
- arquivo local `backend/pedidos.db`;
- diretório local `backend/attachments/` para anexos importados.

### Integration

- Gmail API v1;
- Google OAuth para aplicativo instalado;
- escopo `https://www.googleapis.com/auth/gmail.readonly`.

## API local

Endpoints implementados em `backend/app.py`:

| Método | Endpoint | Função |
|---|---|---|
| `GET` | `/health` | Verifica se a API está respondendo. |
| `GET` | `/pedidos` | Lista solicitações; aceita `status`, `empresa` e `remetente`. |
| `GET` | `/pedidos/<id>` | Consulta uma solicitação e marca o registro como lido. |
| `PUT` | `/pedidos/<id>/status` | Atualiza o status após validação e controle de acesso local. |
| `GET` | `/anexo/<id>` | Abre o anexo pelo aplicativo padrão do sistema. |
| `POST` | `/mock/reset` | Remove registros mock quando o modo mock está ativo. |
| `POST` | `/mock/reseed` | Recria registros mock quando o modo mock está ativo. |

As rotas de escrita e as rotas de anexo aceitam somente chamadas locais (`127.0.0.1`/`::1`) e verificam a origem permitida. Quando `APP_WRITE_TOKEN` está configurado, as rotas de escrita também exigem o cabeçalho `X-App-Write-Token`.

## Gmail / OAuth

A sincronização usa a Gmail API com o fluxo OAuth de aplicativo instalado:

- credenciais OAuth esperadas em `backend/credentials/credentials.json`;
- token autorizado armazenado em `backend/credentials/token.json`;
- renovação do token quando possível;
- autorização com escopo somente leitura;
- consulta de mensagens da caixa de entrada com anexos;
- download restrito a `.xlsx`, `.pdf` e `.docx`;
- nomes de arquivos sanitizados antes do armazenamento local.

Os arquivos `credentials.json` e `token.json` não devem ser versionados ou expostos. A configuração OAuth é manual e depende de um projeto Google Cloud com a Gmail API habilitada.

## SQLite

A tabela `pedidos` contém:

- `id`;
- `empresa`;
- `remetente`;
- `assunto`;
- `mensagem`;
- `data`;
- `arquivo_path`;
- `arquivo_nome`;
- `status`;
- `lido`;
- `gmail_message_id` com restrição de unicidade.

O código cria a tabela se ela não existir e possui ajustes simples para adicionar as colunas `assunto` e `mensagem` em bases antigas. Não há um sistema de migrations separado.

## Desenvolvimento local

### Execução coordenada em modo mock

No Windows, com Node.js, npm e Python disponíveis:

```powershell
npm install
cd backend
pip install -r requirements.txt
cd ..
npm start
```

O script `npm start` executa `start:mock`, que:

- inicia o Flask em modo mock na porta `5001`;
- aguarda o endpoint `/health`;
- executa o reseed dos dados mock;
- inicia o frontend React na porta `3000`;
- aguarda o frontend e inicia o Electron.

### Execução manual

Terminal 1 — backend:

```powershell
cd backend
set MOCK_MODE=1
set PORT=5001
python app.py
```

Terminal 2 — frontend:

```powershell
cd frontend
npm install
npm start
```

Terminal 3 — Electron:

```powershell
npm install
npm run start:electron
```

### Comandos mock

```powershell
npm run mock:reset
npm run mock:reseed
```

### Modo Gmail

Para usar o modo real, configure as credenciais OAuth no caminho esperado e inicie o backend com `MOCK_MODE=0`. O primeiro ciclo de sincronização inicia o fluxo de autorização; ciclos posteriores usam o token local quando válido.

O modo real acessa a Gmail API e grava anexos no disco local. Use uma conta e dados apropriados para desenvolvimento.

## Estrutura do projeto

```text
.
├── backend/
│   ├── app.py
│   ├── db.py
│   ├── gmail_service.py
│   ├── mock_data.py
│   └── requirements.txt
├── frontend/
│   ├── package.json
│   └── src/
├── electron/
│   └── main.js
├── package.json
├── package-lock.json
└── README.md
```

## Testes e qualidade

Os manifests atuais fornecem scripts para execução e build do frontend:

```powershell
cd frontend
npm start
npm run build
```

O `package.json` da raiz coordena o backend, frontend e Electron, mas não define uma suíte automatizada de testes. Também não há workflow de CI ou script de type checking identificado nos arquivos principais consultados.

## Segurança e limitações

- O painel não possui autenticação de usuários implementada.
- O controle de escrita é local e pode usar `APP_WRITE_TOKEN`; isso não equivale a um sistema de identidade completo.
- O token OAuth e os anexos são armazenados localmente e exigem proteção do sistema de arquivos.
- O caminho dos anexos é aberto pelo sistema operacional; o projeto não fornece um serviço remoto de download.
- A execução usa o servidor de desenvolvimento Flask.
- O armazenamento é local, sem migrations dedicadas ou banco remoto.
- A integração Gmail depende de credenciais e autorização configuradas manualmente.
- O projeto não comprova execução em produção, alta disponibilidade, escala ou operação omnichannel.

## Estado atual

O repositório demonstra uma aplicação local híbrida: React fornece o painel, Flask fornece a API e a integração opcional com Gmail, SQLite mantém a persistência local e Electron fornece a janela desktop. O escopo atual está concentrado em solicitações importadas do Gmail e registros mock. Outros canais e capacidades operacionais permanecem como evolução futura.
