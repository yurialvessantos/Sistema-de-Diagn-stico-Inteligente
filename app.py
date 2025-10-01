from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import os
import pandas as pd
from trello import TrelloClient
from datetime import datetime
import re
import time

# Tenta carregar o arquivo .env
env_path = os.path.join(os.path.dirname(__file__), '.env')
print(f"Tentando carregar arquivo .env de: {env_path}")
if os.path.exists(env_path):
    print("Arquivo .env encontrado!")
    load_dotenv(env_path)
else:
    print("Arquivo .env não encontrado!")

# Verifica se as variáveis de ambiente foram carregadas
print("\nVerificando variáveis de ambiente:")
print(f"TRELLO_API_KEY presente: {'TRELLO_API_KEY' in os.environ}")
if 'TRELLO_API_KEY' in os.environ:
    print(f"TRELLO_API_KEY: {os.environ['TRELLO_API_KEY'][:5]}...")
print(f"TRELLO_TOKEN presente: {'TRELLO_TOKEN' in os.environ}")
if 'TRELLO_TOKEN' in os.environ:
    print(f"TRELLO_TOKEN: {os.environ['TRELLO_TOKEN'][:5]}...")
print(f"TRELLO_BOARD_ID presente: {'TRELLO_BOARD_ID' in os.environ}")
if 'TRELLO_BOARD_ID' in os.environ:
    print(f"TRELLO_BOARD_ID: {os.environ['TRELLO_BOARD_ID']}")

app = Flask(__name__)

# Configuração do cliente Trello
try:
    client = TrelloClient(
        api_key=os.getenv('TRELLO_API_KEY'),
        token=os.getenv('TRELLO_TOKEN')
    )
    print("\nCliente Trello inicializado com sucesso!")
except Exception as e:
    print(f"\nErro ao inicializar cliente Trello: {e}")
    if hasattr(e, 'response'):
        print(f"Status code: {e.response.status_code}")
        print(f"Resposta: {e.response.text}")

def processar_checklist(checklist_text):
    # Mantém os emojis e espaços extras
    checklist_text = checklist_text.strip()
    
    # Divide o texto em defeito e ações
    partes = checklist_text.split(':')
    if len(partes) >= 2:
        defeito = partes[0].strip()
        acoes = [acao.strip() for acao in partes[1].split('.') if acao.strip()]
        if acoes:  # Só retorna se houver ações
            return {
                'defeito': defeito,
                'acoes': acoes
            }
    return None

def processar_cartao(cartao_text):
    # Remove o texto entre parênteses se existir
    cartao_text = re.sub(r'\s*\([^)]*\)', '', cartao_text).strip()
    return cartao_text

# Função para carregar dados do Excel
def load_excel_data():
    try:
        df = pd.read_excel('banco_dados.xlsx')
        resultados = []
        
        for _, row in df.iterrows():
            cartao = processar_cartao(str(row['Cartão']))
            checklist_info = processar_checklist(str(row['Checklists']))
            
            if checklist_info:
                resultados.append({
                    'modelo': cartao,
                    'defeito': checklist_info['defeito'],
                    'acoes': checklist_info['acoes']
                })
        
        return pd.DataFrame(resultados)
    except Exception as e:
        print(f"Erro ao carregar arquivo Excel: {e}")
        return pd.DataFrame()

# Função para buscar cartões no Trello
def search_trello_cards(modelo, defeito):
    try:
        board_id = os.getenv('TRELLO_BOARD_ID')
        api_key = os.getenv('TRELLO_API_KEY')
        token = os.getenv('TRELLO_TOKEN')
        
        print(f"Tentando acessar o board: {board_id}")
        print(f"API Key: {api_key[:5]}...")  # Mostra apenas os primeiros 5 caracteres por segurança
        print(f"Token: {token[:5]}...")  # Mostra apenas os primeiros 5 caracteres por segurança
        
        # Verifica se as credenciais estão presentes
        if not all([board_id, api_key, token]):
            print("Erro: Credenciais do Trello não encontradas no arquivo .env")
            return []
            
        board = client.get_board(board_id)
        print(f"Board encontrado: {board.name}")
        
        # Termos de busca
        search_term = (modelo + " " + defeito).strip()
        
        # Usa a API de pesquisa do Trello diretamente com parâmetros corretos
        search_results = client.search(
            query=search_term,
            models=["cards"],  # Busca apenas por cartões
            board_ids=[board_id],
            cards_limit=1000  # Limite de cartões retornados
        )
        
        print(f"Resultados da pesquisa: {len(search_results)}")
        
        resultados = []
        
        # Se não encontrou nada com a busca direta, tenta alternativas
        if not search_results:
            print("Tentando busca alternativa...")
            # Busca parcial pelo modelo ou defeito
            if modelo:
                search_results_modelo = client.search(
                    query=modelo,
                    models=["cards"],
                    board_ids=[board_id],
                    cards_limit=1000
                )
                search_results.extend(search_results_modelo)
            
            if defeito:
                search_results_defeito = client.search(
                    query=defeito,
                    models=["cards"],
                    board_ids=[board_id],
                    cards_limit=1000
                )
                search_results.extend(search_results_defeito)
                
            print(f"Resultados da busca alternativa: {len(search_results)}")
        
        # Processa os resultados da pesquisa
        for card in search_results:
            print(f"Verificando cartão: {card.name}")
            
            # Busca os checklists deste cartão
            try:
                checklists = card.fetch_checklists()
                
                # Pula cartões sem checklists
                if not checklists:
                    print(f"Cartão ignorado (sem checklists): {card.name}")
                    continue
                    
                # Formata os checklists para exibição
                checklist_items = []
                for checklist in checklists:
                    for item in checklist.items:
                        checklist_items.append(item)
                
                if checklist_items:
                    print(f"Cartão encontrado com checklists: {card.name}")
                    resultados.append({
                        'titulo': card.name,
                        'descricao': "\n".join([f"- {item['name']}" for item in checklist_items]),
                        'data': card.dateLastActivity
                    })
            except Exception as checklist_error:
                print(f"Erro ao buscar checklists para o cartão {card.name}: {checklist_error}")
                continue
        
        print(f"Total de resultados encontrados no Trello: {len(resultados)}")
        return resultados
    except Exception as e:
        print(f"Erro detalhado ao buscar no Trello: {str(e)}")
        if hasattr(e, 'response'):
            print(f"Status code: {e.response.status_code}")
            print(f"Resposta: {e.response.text}")
        return []

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/buscar', methods=['POST'])
def buscar():
    try:
        data = request.json
        modelo = data.get('modelo', '').strip()
        defeito = data.get('defeito', '').strip()
        
        # Se ambos os campos estiverem vazios, retorna erro
        if not modelo and not defeito:
            return jsonify({'error': 'Digite pelo menos um termo para buscar'}), 400
        
        print(f"Buscando para modelo: {modelo} e defeito: {defeito}")
        
        # Busca no banco de dados Excel
        df = load_excel_data()
        
        # Cria a condição de busca
        condicoes = []
        if modelo:
            condicoes.append(df['modelo'].str.lower().str.contains(modelo.lower(), na=False))
        if defeito:
            condicoes.append(df['defeito'].str.lower().str.contains(defeito.lower(), na=False))
        
        # Aplica as condições de busca
        if condicoes:
            resultados_excel = df[condicoes[0] if len(condicoes) == 1 else condicoes[0] | condicoes[1]].to_dict('records')
        else:
            resultados_excel = []
        
        # Adiciona a fonte dos dados
        for resultado in resultados_excel:
            resultado['fonte'] = 'Banco de dados'
        
        print(f"Encontrados {len(resultados_excel)} resultados no Excel")
        
        # Busca no Trello
        resultados_trello = []
        if modelo or defeito:
            resultados_trello = search_trello_cards(modelo, defeito)
        
        # Adiciona a fonte dos dados
        for resultado in resultados_trello:
            resultado['fonte'] = 'Trello'
        
        print(f"Encontrados {len(resultados_trello)} resultados no Trello")
        
        # Combina os resultados
        todos_resultados = resultados_excel + resultados_trello
        
        return jsonify({
            'resultados': todos_resultados
        })
    except Exception as e:
        print(f"Erro na rota /buscar: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True) 