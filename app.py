import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# ──────────────────────────────────────────────────────────────────────────
# CONFIGURAÇÃO DA PÁGINA
# ──────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Auditoria EIA - Usina Ipê",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilo personalizado
st.markdown("""
    <style>
        h1 { font-size: 2rem !important; color: #1E4620 !important; }
        h2 { font-size: 1.5rem !important; }
        h3 { font-size: 1.3rem !important; }
        .stMetricValue { font-size: 2rem !important; font-weight: 800 !important; }
        
        .card-ar {
            background-color: #1a237e;
            border-left: 5px solid #64b5f6;
            padding: 15px;
            margin: 10px 0;
            border-radius: 10px;
            color: white;
        }
        .card-agua {
            background-color: #004d40;
            border-left: 5px solid #4db6ac;
            padding: 15px;
            margin: 10px 0;
            border-radius: 10px;
            color: white;
        }
        .card-meli {
            background-color: #4a148c;
            border-left: 5px solid #ce93d8;
            padding: 15px;
            margin: 10px 0;
            border-radius: 10px;
            color: white;
        }
        .card-ar strong, .card-agua strong, .card-meli strong {
            color: #ffeb3b;
            font-size: 1.1rem;
        }
    </style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────
# CARREGAMENTO DOS DADOS
# ──────────────────────────────────────────────────────────────────────────

@st.cache_data
def carregar_todos_dados():
    """Carrega todas as abas necessárias com tratamento robusto"""
    
    dados = {}
    
    # Caminho do arquivo Excel (relativo - funciona localmente e no Streamlit Cloud)
    excel_path = Path("dados_apresentacao.xlsx")
    
    if not excel_path.exists():
        st.error(f"❌ Arquivo não encontrado: {excel_path}")
        st.stop()
    
    try:
        # 1. Lacunas principais
        df_lac = pd.read_excel(excel_path, sheet_name='lacunas', header=0)
        df_lac.columns = df_lac.columns.str.strip()
        
        # Renomear colunas para facilitar
        df_lac = df_lac.rename(columns={
            'ID': 'ID',
            'Tema Geral': 'Tema_Geral',
            'Tema Especifico': 'Tema_Especifico',
            'Camada': 'Camada',
            'Classificação': 'Classificacao',
            'Secção EIA': 'Secao_EIA',
            'Descrição': 'Descricao',
            'Recomendação': 'Recomendacao'
        })
        
        # Remover linhas de cabeçalho (onde ID não é um código L##)
        df_lac = df_lac.dropna(subset=['ID'])
        df_lac = df_lac[df_lac['ID'].astype(str).str.startswith('L', na=False)]
        
        dados['lacunas'] = df_lac
        
        # 2. Emissões atmosféricas
        df_emi = pd.read_excel(excel_path, sheet_name='emissões_atmosféricas_caldeiras')
        dados['emissoes'] = df_emi
        
        # 3. Outorgas - CARREGAMENTO COMPLETO
        try:
            df_out = pd.read_excel(excel_path, sheet_name='RH_outorgas', header=0)
            df_out.columns = df_out.columns.str.strip()
            # Manter TODOS os dados originais sem alteração
            dados['outorgas'] = df_out
        except Exception as e:
            st.warning(f"Erro ao carregar outorgas: {str(e)[:100]}")
            dados['outorgas'] = pd.DataFrame()
        
        # 4. Entrevistados
        df_ent = pd.read_excel(excel_path, sheet_name='entrevistados')
        df_ent.columns = df_ent.columns.str.strip()
        # Remover linha de total geral
        if 'Questão 2 - Município de residência do Entrevistado' in df_ent.columns:
            df_ent = df_ent[~df_ent['Questão 2 - Município de residência do Entrevistado'].astype(str).str.contains('Total', na=False)]
        dados['entrevistados'] = df_ent
        
        # 5. Dados das fazendas para ZA
        df_faz = pd.read_excel(excel_path, sheet_name='dados_fazendas_2')
        df_faz.columns = df_faz.columns.str.strip()
        
        # Identificar e renomear colunas
        colunas_faz = df_faz.columns.tolist()
        
        if 'COD<br>Fazenda' in colunas_faz:
            df_faz = df_faz.rename(columns={'COD<br>Fazenda': 'COD_Fazenda'})
        if 'COD Fazenda' in colunas_faz:
            df_faz = df_faz.rename(columns={'COD Fazenda': 'COD_Fazenda'})
        if 'Nome Da Propriedade' in colunas_faz:
            df_faz = df_faz.rename(columns={'Nome Da Propriedade': 'Nome_Propriedade'})
        if 'Município' in colunas_faz:
            df_faz = df_faz.rename(columns={'Município': 'Municipio'})
        if 'Área (ha)' in colunas_faz:
            df_faz = df_faz.rename(columns={'Área (ha)': 'Area_ha'})
        
        dados['fazendas'] = df_faz
        
        return dados
        
    except Exception as e:
        st.error(f"❌ Erro ao carregar dados: {str(e)}")
        st.stop()

# Carregar dados
dfs = carregar_todos_dados()
df_lac = dfs['lacunas']

# ──────────────────────────────────────────────────────────────────────────
# SIDEBAR - FILTROS
# ──────────────────────────────────────────────────────────────────────────
st.sidebar.markdown('<p style="color: white; font-size: 1.2rem; font-weight: bold;">🔍 Filtros da Auditoria</p>', unsafe_allow_html=True)
st.sidebar.markdown("---")

# Filtro por Tema Geral (coluna B da planilha)
if 'Tema_Geral' in df_lac.columns:
    temas_validos = sorted(df_lac['Tema_Geral'].dropna().unique().tolist())
    tema_selecionado = st.sidebar.multiselect("📂 Tema Geral", options=temas_validos, default=temas_validos)
else:
    tema_selecionado = []

# Filtro por Classificação
if 'Classificacao' in df_lac.columns:
    classificacoes = sorted(df_lac['Classificacao'].dropna().unique().tolist())
    classif_selecionada = st.sidebar.multiselect("⚠️ Classificação", options=classificacoes, default=classificacoes)
else:
    classif_selecionada = []

# Filtro por Camada
if 'Camada' in df_lac.columns:
    camadas = sorted(df_lac['Camada'].dropna().unique().tolist())
    camada_selecionada = st.sidebar.multiselect("📊 Camada Técnica", options=camadas, default=camadas)
else:
    camada_selecionada = []

# Aplicar filtros
df_filtrado = df_lac.copy()
if tema_selecionado:
    df_filtrado = df_filtrado[df_filtrado['Tema_Geral'].isin(tema_selecionado)]
if classif_selecionada:
    df_filtrado = df_filtrado[df_filtrado['Classificacao'].isin(classif_selecionada)]
if camada_selecionada:
    df_filtrado = df_filtrado[df_filtrado['Camada'].isin(camada_selecionada)]

# ──────────────────────────────────────────────────────────────────────────
# CABEÇALHO
# ──────────────────────────────────────────────────────────────────────────
st.title("🔬 Auditoria Técnica - EIA Usina Ipê")
st.caption("Processo CETESB 021339/2023-87 | Ampliação 4Mt → 6Mt | Análise de consistência técnica")

# Cards de métricas
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("📋 Total de Lacunas", len(df_lac))
with col2:
    criticas = len(df_lac[df_lac['Classificacao'] == 'Crítica'])
    st.metric("🔴 Críticas", criticas)
with col3:
    graves = len(df_lac[df_lac['Classificacao'] == 'Grave'])
    st.metric("🟠 Graves", graves)
with col4:
    moderadas = len(df_lac[df_lac['Classificacao'] == 'Moderada'])
    st.metric("🟡 Moderadas", moderadas)
with col5:
    st.metric("📊 Qualidade Cobertura", "1,8/5")

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# OS 3 EIXOS CRÍTICOS
# ──────────────────────────────────────────────────────────────────────────
st.markdown("### 🚨 Os 3 Eixos Críticos da Auditoria")

col_c1, col_c2, col_c3 = st.columns(3)

with col_c1:
    st.markdown("""
    <div class="card-ar">
    <strong>🌫️ 1. AR E MODELAGEM</strong><br>
    • Estudo de Dispersão ausente (citado mas não localizado)<br>
    • MP: 958 → 1.917 t/ano (+100%) sem modelagem<br>
    • Caldeira 1 excedeu limite CONAMA em 2018 (209) e 2019 (276)
    </div>
    """, unsafe_allow_html=True)

with col_c2:
    st.markdown("""
    <div class="card-agua">
    <strong>💧 2. ÁGUA E VINHAÇA</strong><br>
    • Outorga subterrânea vencida desde Julho/2024<br>
    • Balanço de K⁺ não verificável (CTC do solo não informado)<br>
    • 5,3 milhões m³/safra de vinhaça sem programa específico
    </div>
    """, unsafe_allow_html=True)

with col_c3:
    st.markdown("""
    <div class="card-meli">
    <strong>🐝 3. MELISSOFAUNA (POLINIZADORES)</strong><br>
    • Apenas 4 espécies observadas vs 78 potenciais (5,1%)<br>
    • Ignorada na matriz de impactos (Tabela 177)<br>
    • Ausência de programa de recuperação de polinizadores
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# VERIFICAÇÃO CONAMA 001/86
# ──────────────────────────────────────────────────────────────────────────
st.markdown("### 📜 Verificação da Resolução CONAMA nº 001/86")

with st.expander("🔍 Clique para verificar os 9 componentes obrigatórios do EIA", expanded=False):
    
    dados_conama = {
        "Componente": [
            "1. Compatibilidade com planos e programas governamentais",
            "2. Justificativas do empreendimento",
            "3. Caracterização do empreendimento",
            "4. Áreas de Influência (AII, AID, ADA)",
            "5. Diagnóstico ambiental (meios físico, biótico, socioeconômico)",
            "6. Avaliação de impactos ambientais",
            "7. Medidas mitigadoras e programas ambientais",
            "8. Modelagem matemática e estudos específicos",
            "9. Conclusão sobre aptidão ao licenciamento"
        ],
        "Status": [
            "✅ Presente",
            "✅ Presente",
            "✅ Presente",
            "✅ Presente",
            "✅ Presente",
            "✅ Presente",
            "✅ Presente",
            "⚠️ Parcial",
            "✅ Presente"
        ],
        "Insuficiência identificada": [
            "Não quantifica compatibilidade com Planos de Bacia (UGRHIs)",
            "Não conecta com diagnóstico socioeconômico; sem projeção de PIB/emprego",
            "Equipamentos detalhados mas não usados na modelagem (ausente)",
            "AII (53 municípios) diagnosticada apenas em 18 (33,9%); 4 UGRHIs monitorada apenas 1",
            "Balanço hídrico desatualizado (1953-1970); melissofauna subamostrada (5,1%)",
            "Nenhum impacto classificado como Alta Significância; viés de otimismo consistente",
            "Vinhaça (MS) sem programa específico; nenhum programa cumpre 5 critérios",
            "Estudo de Dispersão citado mas não localizado nos arquivos fornecidos",
            "Não menciona lacunas do diagnóstico (melissofauna, modelagem ausente)"
        ],
        "Lacuna associada": [
            "L54, L55",
            "L42",
            "L03, L05",
            "L54, L55",
            "L01, L27",
            "L29, L45",
            "L46, L47",
            "L03, L04, L05",
            "L27, L03"
        ]
    }
    
    df_conama = pd.DataFrame(dados_conama)
    
    def color_status(val):
        if '✅' in str(val):
            return 'background-color: #c8e6c9; color: #2e7d32'
        elif '⚠️' in str(val):
            return 'background-color: #fff3e0; color: #e65100'
        return ''
    
    styled_conama = df_conama.style.map(color_status, subset=['Status'])
    st.dataframe(styled_conama, use_container_width=True, height=400)
    st.caption("Legenda: ✅ Atende | ⚠️ Parcial/Insuficiente | ❌ Ausente (não ocorreu)")

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# TABELA DE LACUNAS
# ──────────────────────────────────────────────────────────────────────────
st.markdown("### 📋 Lista de Lacunas (com filtros ativos)")
st.caption(f"Exibindo {len(df_filtrado)} de {len(df_lac)} lacunas totais")

def highlight_classif(val):
    if val == 'Crítica':
        return 'background-color: #ffcccc; color: #cc0000; font-weight: bold'
    elif val == 'Grave':
        return 'background-color: #fff3e0; color: #e65100'
    elif val == 'Moderada':
        return 'background-color: #fffde7; color: #f9a825'
    return ''

colunas_tabela = ['ID', 'Tema_Geral', 'Camada', 'Classificacao', 'Descricao', 'Recomendacao']
colunas_existentes = [c for c in colunas_tabela if c in df_filtrado.columns]

if colunas_existentes:
    styled_df = df_filtrado[colunas_existentes].style.map(highlight_classif, subset=['Classificacao'])
    st.dataframe(styled_df, use_container_width=True, height=500)
else:
    st.info("Nenhuma coluna disponível para exibição")

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# FAZENDAS NA ZONA DE AMORTECIMENTO
# ──────────────────────────────────────────────────────────────────────────
st.markdown("### 🗺️ Fazendas na Zona de Amortecimento (PEA/PERP)")

df_faz = dfs['fazendas']
if not df_faz.empty:
    col_uc = 'UC' if 'UC' in df_faz.columns else None
    col_status = 'Status' if 'Status' in df_faz.columns else None
    col_area = 'Area_ha' if 'Area_ha' in df_faz.columns else None
    col_mun = 'Municipio' if 'Municipio' in df_faz.columns else None
    
    if col_uc:
        df_za = df_faz[df_faz[col_uc].isin(['PEA', 'PERP'])].copy()
        
        if not df_za.empty:
            if col_status and col_status in df_za.columns:
                status_opts = ['Todos'] + sorted(df_za[col_status].dropna().unique().tolist())
                status_sel = st.radio("📌 Filtrar por Status:", status_opts, horizontal=True)
                if status_sel != 'Todos':
                    df_za = df_za[df_za[col_status] == status_sel]
            
            st.success(f"🌳 **{len(df_za)} propriedades** encontradas na Zona de Amortecimento")
            
            c1, c2 = st.columns(2)
            with c1:
                if col_area:
                    st.metric("Área total na ZA", f"{df_za[col_area].sum():,.0f} ha")
                st.metric("Nº propriedades", len(df_za))
                if col_mun:
                    st.metric("Municípios envolvidos", df_za[col_mun].nunique())
            
            with c2:
                if col_mun and col_area:
                    top_mun = df_za.groupby(col_mun)[col_area].sum().sort_values(ascending=False).head(8)
                    if not top_mun.empty:
                        fig_mun = px.bar(
                            x=top_mun.values, 
                            y=top_mun.index, 
                            orientation='h',
                            labels={'x': 'Área (ha)', 'y': 'Município'},
                            color=top_mun.values, 
                            color_continuous_scale='Greens'
                        )
                        fig_mun.update_layout(height=300)
                        st.plotly_chart(fig_mun, use_container_width=True)
            
            with st.expander("📋 Lista completa das propriedades na Zona de Amortecimento"):
                cols_mostrar = [c for c in ['COD_Fazenda', 'Nome_Propriedade', col_mun, col_status, 'Vinculo', col_uc, col_area] if c in df_za.columns]
                if cols_mostrar:
                    st.dataframe(df_za[cols_mostrar], use_container_width=True)
                else:
                    st.dataframe(df_za, use_container_width=True)
        else:
            st.info("Nenhuma fazenda classificada como PEA ou PERP encontrada")
else:
    st.warning("Dados das fazendas não disponíveis")

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# RECURSOS HÍDRICOS E OUTORGAS - EXIBIÇÃO COMPLETA
# ──────────────────────────────────────────────────────────────────────────
st.markdown("### 💧 Recursos Hídricos e Outorgas")

df_out = dfs['outorgas']
if not df_out.empty and 'Corpo Hídrico' in df_out.columns:
    # Exibir TODOS os dados completos da planilha
    st.dataframe(df_out, use_container_width=True, height=250)
    
    st.markdown("---")
    st.markdown("#### 🔴 Alertas Críticos")
    
    # Identificar outorga com vencimento em 2024 (L12)
    mask_2024 = df_out['Status'].astype(str).str.contains('2024|Julho/2024', na=False, case=False)
    outorgas_vencendo = df_out[mask_2024]
    
    if not outorgas_vencendo.empty:
        for _, row in outorgas_vencendo.iterrows():
            corpo = row.get('Corpo Hídrico', 'Desconhecido')
            status = row.get('Status', 'Sem informação')
            vazao = row.get('Vazão (m³/h)', 'N/I')
            st.error(f"**🚨 Irregularidade Crítica (L12)**\n\n"
                    f"📌 **{corpo}**\n"
                    f"   - Vazão: {vazao} m³/h\n"
                    f"   - Status: {status}\n\n")
    else:
        st.info("Nenhuma outorga com vencimento em 2024 identificada.")
    
    # Verificar outras outorgas com status crítico
    mask_critico = df_out['Status'].astype(str).str.contains('vencida|Vencida|venc|expirada', na=False, case=False)
    outorgas_criticas = df_out[mask_critico & ~mask_2024]
    
    if not outorgas_criticas.empty:
        for _, row in outorgas_criticas.iterrows():
            corpo = row.get('Corpo Hídrico', 'Desconhecido')
            status = row.get('Status', 'Sem informação')
            st.warning(f"⚠️ **Atenção - {corpo}**\nStatus: {status}")
else:
    st.warning("Dados de outorgas não disponíveis. Verifique a aba 'RH_outorgas' do arquivo Excel.")

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# EMISSÕES ATMOSFÉRICAS
# ──────────────────────────────────────────────────────────────────────────
st.markdown("### 💨 Emissões Atmosféricas - Material Particulado")

df_emi = dfs['emissoes']
if not df_emi.empty and 'Parâmetros' in df_emi.columns:
    df_mp = df_emi[df_emi['Parâmetros'] == 'Material Particulado'].copy()
    
    if not df_mp.empty:
        fig_mp = go.Figure()
        
        if 'Resultados - Caldeira 1 (BIO IPÊ)' in df_mp.columns:
            fig_mp.add_trace(go.Scatter(
                x=df_mp['Anos'], 
                y=df_mp['Resultados - Caldeira 1 (BIO IPÊ)'],
                name='Caldeira 1 (BIO IPÊ)',
                mode='lines+markers',
                line=dict(color='#2E7D32', width=3),
                marker=dict(size=12)
            ))
        
        if 'Resultados - Caldeira 2 (BVE)' in df_mp.columns:
            fig_mp.add_trace(go.Scatter(
                x=df_mp['Anos'], 
                y=df_mp['Resultados - Caldeira 2 (BVE)'],
                name='Caldeira 2 (BVE)',
                mode='lines+markers',
                line=dict(color='#1565C0', width=3),
                marker=dict(size=12)
            ))
        
        if 'CONAMA 382/06' in df_mp.columns:
            fig_mp.add_trace(go.Scatter(
                x=df_mp['Anos'], 
                y=df_mp['CONAMA 382/06'],
                name='Limite CONAMA 382/06 (200 mg/Nm³)',
                mode='lines',
                line=dict(color='red', dash='dash', width=2)
            ))
        
        fig_mp.update_layout(
            title="Histórico de Emissões de MP (mg/Nm³) vs Limite Legal",
            xaxis=dict(tickmode='linear', tick0=2018, dtick=1),
            yaxis_title="mg/Nm³",
            hovermode='x unified',
            height=400
        )
        
        st.plotly_chart(fig_mp, use_container_width=True)
        
        # Alertas de excedentes
        if 'Resultados - Caldeira 1 (BIO IPÊ)' in df_mp.columns and 'CONAMA 382/06' in df_mp.columns:
            excedentes = df_mp[df_mp['Resultados - Caldeira 1 (BIO IPÊ)'] > df_mp['CONAMA 382/06']]
            if not excedentes.empty:
                st.warning("🔴 **Alertas de Excedentes (L04)**")
                for _, row in excedentes.iterrows():
                    st.markdown(f"- Caldeira 1 em {int(row['Anos'])}: {row['Resultados - Caldeira 1 (BIO IPÊ)']} mg/Nm³ > limite de 200 mg/Nm³")
    else:
        st.info("Dados de Material Particulado não encontrados")
else:
    st.info("Dados de emissões não disponíveis")

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# PESQUISA DE PERCEPÇÃO AMBIENTAL
# ──────────────────────────────────────────────────────────────────────────
st.markdown("### 👥 Pesquisa de Percepção Ambiental")

df_ent = dfs['entrevistados']
if not df_ent.empty and 'Nº Repostas' in df_ent.columns:
    col_ent1, col_ent2 = st.columns([1, 2])
    
    with col_ent1:
        total = df_ent['Nº Repostas'].sum()
        st.metric("Total de entrevistados", f"{int(total)}")
        st.info("📌 **Aceitação de 99% com baixa credibilidade**\n\nViés amostral: 92% zona urbana vs 10% rural esperado")
    
    with col_ent2:
        if 'Questão 2 - Município de residência do Entrevistado' in df_ent.columns:
            top10 = df_ent.sort_values('Nº Repostas', ascending=True).tail(10)
            fig_ent = px.bar(
                top10,
                x='Nº Repostas',
                y='Questão 2 - Município de residência do Entrevistado',
                orientation='h',
                title='Municípios com mais respondentes'
            )
            fig_ent.update_layout(height=350)
            st.plotly_chart(fig_ent, use_container_width=True)
else:
    st.warning("Dados da pesquisa não disponíveis")

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# MATRIZ DE GRAVIDADE POR TEMA
# ──────────────────────────────────────────────────────────────────────────
st.markdown("### 🔥 Matriz de Gravidade por Tema")

# Dados baseados no relatório completo de auditoria
dados_calor = {
    'Tema': ['Melissofauna', 'Qualidade do Ar', 'RH Subterrâneos', 'Programas', 
             'UCs (PEA/PERP)', 'Coerência Sistémica', 'Saúde', 'RH Superficiais', 
             'Saneamento', 'Infraestrutura Viária', 'Ictiofauna', 'Herpetofauna',
             'Percepção Ambiental', 'Flora', 'Mastofauna', 'Avifauna', 'Solos/Erosão'],
    'Críticas': [2, 2, 2, 3, 1, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    'Graves': [0, 1, 1, 1, 3, 3, 2, 3, 2, 2, 1, 1, 0, 0, 0, 0, 0],
    'Moderadas': [0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 1, 1, 2]
}

df_calor = pd.DataFrame(dados_calor)
df_calor['Score'] = (df_calor['Críticas'] * 3 + df_calor['Graves'] * 1 + df_calor['Moderadas'] * 0.3)
df_calor = df_calor.sort_values('Score', ascending=True)

fig_calor = go.Figure()

fig_calor.add_trace(go.Bar(
    y=df_calor['Tema'],
    x=df_calor['Críticas'],
    name='Críticas',
    orientation='h',
    marker_color='#D32F2F',
    text=df_calor['Críticas'],
    textposition='outside',
    textfont=dict(color='white', weight='bold')
))

fig_calor.add_trace(go.Bar(
    y=df_calor['Tema'],
    x=df_calor['Graves'],
    name='Graves',
    orientation='h',
    marker_color='#F57C00',
    text=df_calor['Graves'],
    textposition='inside'
))

fig_calor.add_trace(go.Bar(
    y=df_calor['Tema'],
    x=df_calor['Moderadas'],
    name='Moderadas',
    orientation='h',
    marker_color='#FBC02D',
    text=df_calor['Moderadas'],
    textposition='inside'
))

fig_calor.update_layout(
    barmode='stack',
    height=600,
    xaxis_title="Número de Lacunas",
    yaxis_title="",
    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
    margin=dict(l=20, r=20, t=30, b=20)
)

st.plotly_chart(fig_calor, use_container_width=True)
st.caption("Score = (Críticas × 3) + (Graves × 1) + (Moderadas × 0.3). Temas ordenados por gravidade crescente.")

st.markdown("---")

# ──────────────────────────────────────────────────────────────────────────
# RODAPÉ
# ──────────────────────────────────────────────────────────────────────────
st.caption("Fonte: EIA/RIMA Usina Ipê (Processo CETESB 021339/2023-87) | Auditoria de Consistência Técnica | Desenvolvido com Streamlit")
