# Sistema de Diagnóstico Inteligente - Neotéc

Sistema web para integração entre banco de dados interno e Trello para gerenciamento de defeitos e soluções.

## Requisitos

- Python 3.8+
- Arquivo Excel com banco de dados de defeitos e soluções
- Conta no Trello com API Key e Token

## Configuração

1. Instale as dependências:
```bash
pip install -r requirements.txt
```

2. Configure as variáveis de ambiente:
Crie um arquivo `.env` com as seguintes variáveis:
```
TRELLO_API_KEY=sua_api_key
TRELLO_TOKEN=seu_token
TRELLO_BOARD_ID=id_do_seu_board
```

3. Execute o sistema:
```bash
python app.py
```

## Funcionalidades

- Consulta em tempo real ao Trello
- Busca de casos similares no banco de dados
- Atualização automática do banco de dados
- Interface para técnicos inserirem novos registros 