# ATLAS

Assistente virtual pessoal inspirado no JARVIS, desenvolvido do zero com arquitetura híbrida de IA (modelos locais e APIs na nuvem), memória persistente e ferramentas próprias.

## Princípios

Economia, privacidade, modularidade, independência de provedor, autonomia (funcionar offline), segurança e evolução incremental.

## Estado atual

| Área | Situação |
|---|---|
| Fase 2: núcleo conversacional | Concluída (chat, sessões, histórico, logs) |
| Frontend (F1 a F3) | Concluído (chat, lista de sessões, testes) |
| Fase 3: arquitetura híbrida | Em andamento (decisões aprovadas, implementação iniciando) |
| Fase 1: IA local (Ollama) | Adiada |
| Fases 4 a 6: memória de longo prazo, ferramentas, voz, expansão | Planejadas |

### Já funciona

- `POST /chat` com provedor Groq (`openai/gpt-oss-120b`, configurável).
- Persistência em SQLite com sessões; histórico das últimas N mensagens enviado ao modelo.
- `GET /sessions` e `GET /sessions/{id}`.
- Logs em `chave=valor`, sem segredos nem conteúdo de mensagens.
- Interface web em React com visual futurista.

### Planejado na Fase 3

- Gemini (plano gratuito) como provedor secundário, com failover automático a partir do Groq.
- `Policy Engine` (categorias de privacidade), `Task Classifier` e `AI Router`.
- `UsageManager` para controle de consumo por provedor.

## Arquitetura

| Camada | Tecnologia |
|---|---|
| Backend | Python + FastAPI |
| Banco | SQLite (`sqlite3` da biblioteca padrão) |
| Provedores | Interface comum `LLMProvider`; `GroqProvider` via `httpx` |
| Frontend | React + TypeScript (Vite, CSS Modules) |
| IA local (futuro) | Ollama + Qwen 2.5 1.5B Instruct (CPU) |
| Voz (futuro) | Whisper.cpp (STT) e Piper (TTS), candidatos |

Estrutura:

```text
ATLAS_project/
├── data/                  # banco SQLite (não versionado)
├── backend/
│   ├── app/
│   │   ├── ai/            # prompts e provedores
│   │   ├── api/           # rotas e dependências
│   │   ├── core/          # config, banco, logging
│   │   ├── memory/        # repositório de conversas
│   │   └── main.py
│   └── tests/
└── frontend/
    └── src/               # api, hooks, components
```

## Requisitos

- Python 3.11 ou superior
- Node.js (versão compatível com Vite)
- Chave de API do Groq

## Instalação e execução

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # preencher os valores
uvicorn app.main:app --reload
```

Verificação: `curl http://127.0.0.1:8000/health` deve retornar `{"status": "ok"}`.

Execute sempre os comandos do backend de dentro de `backend/`.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env   # definir VITE_API_URL
npm run dev
```

A interface fica em `http://localhost:5173`.

## Configuração

Variáveis lidas de `backend/.env`, todas com prefixo `ATLAS_`.

| Variável | Obrigatória | Descrição |
|---|---|---|
| `ATLAS_GROQ_API_KEY` | Sim | Chave da API do Groq |
| `ATLAS_GROQ_MODEL` | Sim | Modelo do Groq (ex.: `openai/gpt-oss-120b`) |
| `ATLAS_DB_PATH` | Não | Caminho do banco (padrão: `data/atlas.db` na raiz) |
| `ATLAS_HISTORY_MESSAGES` | Não | Mensagens de histórico enviadas ao modelo (padrão: 10) |
| `ATLAS_LOG_LEVEL` | Não | `DEBUG`, `INFO`, `WARNING`, `ERROR` ou `CRITICAL` (padrão: `INFO`) |

Não deixe variáveis com valor vazio no `.env`: uma linha `ATLAS_DB_PATH=` vazia é lida como caminho inválido. Remova ou comente a linha para usar o padrão.

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | Estado do serviço |
| POST | `/chat` | Envia uma mensagem; `session_id` é opcional e, se ausente, cria uma sessão |
| GET | `/sessions` | Lista sessões por atividade recente |
| GET | `/sessions/{id}` | Sessão com suas mensagens |

Exemplo:

```bash
curl -s -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Quem é você?"}'
```

Erros: `404` para sessão inexistente, `422` para entrada inválida (mensagem vazia ou acima de 4000 caracteres) e `502` para falha do provedor.

## Testes

```bash
# backend (dentro de backend/)
python -m pytest -v

# frontend (dentro de frontend/)
npm test
npm run lint
npm run build
```

Os testes não usam rede nem a chave real: o backend mocka `httpx` e o frontend mocka `fetch`.

## Segurança

- Segredos ficam apenas no `.env`, que não é versionado. A chave usa `SecretStr` e nunca aparece em logs.
- A API não possui autenticação nesta versão: mantenha-a acessível apenas na máquina local ou na rede doméstica.
- O CORS aceita somente `http://localhost:5173` e `http://127.0.0.1:5173`.
- Planos gratuitos de APIs externas podem usar os dados enviados para treinamento. O `Policy Engine` (Fase 3) controlará o que pode sair do servidor.

## Roadmap

1. Fase 3: provedor secundário, Policy Engine, Task Classifier, UsageManager e AI Router.
2. Fase 1: Ollama e Qwen 2.5 1.5B no servidor dedicado.
3. Fase 4: memória de longo prazo e Tool Registry.
4. Fase 5: voz, autenticação e interface definitiva.
5. Fase 6: busca semântica, integrações, IoT e acesso remoto seguro.

## Documentação

As decisões de arquitetura e os registros de desenvolvimento ficam em `docs/` (documento de decisões v2.0, roadmap e registros por etapa).