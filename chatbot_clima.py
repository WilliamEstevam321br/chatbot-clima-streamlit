import streamlit as st
import requests
import pandas as pd
from datetime import datetime

# --- FUNÇÕES DE LÓGICA DO CHATBOT (Nenhuma alteração aqui) ---

def get_city_coordinates(city_name):
    """Converte o nome de uma cidade em latitude e longitude usando a API Geocoding da Open-Meteo."""
    try:
        url = f"https://geocoding-api.open-meteo.com/v1/search?name={city_name}&count=1&language=pt&format=json"
        response = requests.get(url)
        response.raise_for_status()  # Lança um erro para respostas ruins (4xx ou 5xx)
        data = response.json()
        if "results" in data and len(data['results']) > 0:
            location = data['results'][0]
            return {
                "latitude": location['latitude'],
                "longitude": location['longitude'],
                "name": f"{location['name']}, {location.get('admin1', '')}, {location['country']}"
            }
    except requests.exceptions.RequestException as e:
        st.error(f"Erro de conexão ao buscar coordenadas: {e}")
    except (KeyError, IndexError):
        # Ocorre se a API não retornar resultados para a cidade
        return None
    return None

def get_weather_data(latitude, longitude):
    """Busca os dados de clima para uma dada latitude e longitude usando a API Open-Meteo."""
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m&wind_speed_unit=ms&timezone=America/Sao_Paulo"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Erro de conexão ao buscar dados do clima: {e}")
    except Exception as e:
        st.error(f"Erro inesperado: {e}")
    return None

# Mapeia os códigos de clima da API para descrições e emojis
WEATHER_CODES = {
    0: "☀️ Céu limpo", 1: "🌤️ Principalmente limpo", 2: "🌥️ Parcialmente nublado", 3: "☁️ Nublado",
    45: "🌫️ Nevoeiro", 46: "🌫️ Nevoeiro gelado", 51: "🌦️ Chuvisco leve", 53: "🌦️ Chuvisco moderado",
    55: "🌧️ Chuvisco denso", 61: "💧 Chuva leve", 63: "💧 Chuva moderada", 65: "🌧️ Chuva forte",
    80: "⛈️ Pancadas de chuva leves", 81: "⛈️ Pancadas de chuva moderadas", 82: "⛈️ Pancadas de chuva violentas",
    95: "🌩️ Trovoada"
}

# --- INTERFACE CORRIGIDA DO STREAMLIT ---

# 1. CONFIGURAÇÕES INICIAIS DA PÁGINA E ESTILOS
st.set_page_config(page_title="Assistente de Clima", page_icon="🤖")

# Adiciona o CSS para estilizar as caixas de chat.
# Esta é a única vez que precisamos definir o estilo.
st.markdown("""
<style>
    /* Remove o espaço extra no topo da página */
    .block-container {
        padding-top: 2rem;
    }
    /* Estilo geral da caixa de mensagem */
    .chat-message {
        padding: 1.1rem;
        border-radius: 0.7rem; /* Bordas mais arredondadas */
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        line-height: 1.4;
    }
    /* Estilo específico para a mensagem do usuário */
    .chat-message.user {
        background-color: #2b313e;
    }
    /* Estilo específico para a mensagem do bot */
    .chat-message.bot {
        background-color: #1e1e3f;
    }
    /* Estilo para o texto dentro da mensagem */
    .chat-message .message {
        color: #fafafa;
        padding-left: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)

# 2. TÍTULO DA APLICAÇÃO
st.markdown("""
    <div style="text-align: center;">
        <h1>🤖 Assistente Virtual de Clima</h1>
        <p>Sempre online para ajudar</p>
    </div>
""", unsafe_allow_html=True)
st.divider()

# 3. INICIALIZAÇÃO DO HISTÓRICO DE CHAT
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Olá! Sou seu assistente virtual e posso te passar informações sobre o clima. Qual cidade você gostaria de consultar?"}
    ]

# 4. EXIBIÇÃO DO HISTÓRICO DE MENSAGENS USANDO O ESTILO CSS
# Este loop renderiza todas as mensagens salvas na sessão.
for message in st.session_state.messages:
    icon = "👤" if message["role"] == "user" else "🤖"
    st.markdown(f'<div class="chat-message {message["role"]}">{icon}<div class="message">{message["content"]}</div></div>', unsafe_allow_html=True)

# 5. CAPTURA A ENTRADA DO USUÁRIO E PROCESSA A LÓGICA
# O st.chat_input fica no final para garantir que sempre apareça na parte de baixo.
if prompt := st.chat_input("Qual a previsão para...?"):
    # Adiciona a mensagem do usuário ao histórico
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Gera a resposta do bot
    with st.spinner(f'Buscando informações para "{prompt}"...'):
        location_data = get_city_coordinates(prompt)
        if location_data:
            weather_data = get_weather_data(location_data['latitude'], location_data['longitude'])
            if weather_data and 'current' in weather_data:
                current_weather = weather_data['current']
                temp = current_weather.get('temperature_2m')
                feels_like = current_weather.get('apparent_temperature')
                humidity = current_weather.get('relative_humidity_2m')
                wind = current_weather.get('wind_speed_10m')
                weather_code = current_weather.get('weather_code')
                description = WEATHER_CODES.get(weather_code, "Condição desconhecida")

                response_text = f"""
                **Aqui está o tempo para {location_data['name']}:**
                - **Condição:** {description}
                - **Temperatura:** {temp}°C
                - **Sensação Térmica:** {feels_like}°C
                - **Umidade:** {humidity}%
                - **Vento:** {wind:.1f} m/s
                """
            else:
                response_text = "Não consegui obter os dados do clima para essa localização. Tente novamente."
        else:
            response_text = f'Desculpe, não consegui encontrar a cidade "{prompt}". Por favor, verifique o nome e tente novamente.'
        
        # Adiciona a resposta do bot ao histórico
        st.session_state.messages.append({"role": "assistant", "content": response_text})

    # Força a reapresentação da página para mostrar as novas mensagens
    st.rerun()