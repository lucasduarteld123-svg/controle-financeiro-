import streamlit as st
import pandas as pd
import os
import uuid
from datetime import date
import plotly.express as px
import plotly.graph_objects as go

# --- CONFIGURAÇÕES INICIAIS ---
ARQUIVO_EXCEL = 'controle_financas_v2.xlsx'
st.set_page_config(page_title="Controle Financeiro Avançado", layout="wide", page_icon="📈")

# --- FUNÇÕES DE DADOS ---
def carregar_dados():
    """Carrega os dados do Excel ou cria um DataFrame vazio."""
    if os.path.exists(ARQUIVO_EXCEL):
        df = pd.read_excel(ARQUIVO_EXCEL)
        # Se for uma planilha antiga, garante que as novas colunas existam
        if 'ID' not in df.columns:
            df['ID'] = [str(uuid.uuid4()) for _ in range(len(df))]
        if 'Status' not in df.columns:
            df['Status'] = 'Pago'
        return df
    else:
        df = pd.DataFrame(columns=['ID', 'Data', 'Tipo', 'Categoria', 'Descrição', 'Valor', 'Status'])
        df.to_excel(ARQUIVO_EXCEL, index=False)
        return df

def salvar_dados(df):
    """Salva o DataFrame no Excel."""
    df.to_excel(ARQUIVO_EXCEL, index=False)

df = carregar_dados()

# --- INTERFACE DO USUÁRIO ---
st.title("📈 Controle Financeiro e Contábil")

# Criando as Abas de navegação
aba_lancamentos, aba_dashboard, aba_balanco = st.tabs(["📝 Lançamentos", "📊 Evolução e Gráficos", "⚖️ Balanço Contábil"])

# ==========================================
# ABA 1: LANÇAMENTOS (CADASTRAR E EXCLUIR)
# ==========================================
with aba_lancamentos:
    col_cadastrar, col_excluir = st.columns(2)
    
    # --- ÁREA DE CADASTRO ---
    with col_cadastrar:
        st.subheader("Nova Transação")
        with st.form("form_transacao", clear_on_submit=True):
            data_input = st.date_input("Data", date.today())
            tipo_input = st.selectbox("Tipo", ["Receita", "Despesa"])
            
            categorias = ["Salário", "Investimento", "Outros"] if tipo_input == "Receita" else ["Alimentação", "Transporte", "Moradia", "Lazer", "Contas", "Outros"]
            categoria_input = st.selectbox("Categoria", categorias)
            
            descricao_input = st.text_input("Descrição")
            valor_input = st.number_input("Valor (R$)", min_value=0.01, format="%0.2f", step=10.0)
            status_input = st.selectbox("Status", ["Pago", "Pendente"])
            
            submit_cadastro = st.form_submit_button("Cadastrar", use_container_width=True)

            if submit_cadastro:
                nova_linha = pd.DataFrame({
                    'ID': [str(uuid.uuid4())],
                    'Data': [pd.to_datetime(data_input)],
                    'Tipo': [tipo_input],
                    'Categoria': [categoria_input],
                    'Descrição': [descricao_input],
                    'Valor': [valor_input],
                    'Status': [status_input]
                })
                df = pd.concat([df, nova_linha], ignore_index=True)
                salvar_dados(df)
                st.success("Cadastrado com sucesso!")
                st.rerun()

    # --- ÁREA DE EXCLUSÃO ---
    with col_excluir:
        st.subheader("Excluir Transação")
        if not df.empty:
            # Cria uma lista formatada para o usuário escolher o que apagar
            df_temp = df.copy()
            df_temp['Data_Str'] = pd.to_datetime(df_temp['Data']).dt.strftime('%d/%m/%Y')
            df_temp['Rotulo'] = df_temp['Data_Str'] + " | " + df_temp['Tipo'] + " | " + df_temp['Descrição'] + " | R$ " + df_temp['Valor'].astype(str)
            
            opcoes_exclusao = dict(zip(df_temp['Rotulo'], df_temp['ID']))
            
            item_selecionado = st.selectbox("Selecione o registro para apagar:", list(opcoes_exclusao.keys()))
            
            if st.button("🗑️ Excluir Selecionado", type="primary", use_container_width=True):
                id_para_apagar = opcoes_exclusao[item_selecionado]
                df = df[df['ID'] != id_para_apagar] # Remove a linha com o ID escolhido
                salvar_dados(df)
                st.success("Registro apagado!")
                st.rerun()
        else:
            st.info("Nenhum dado disponível para exclusão.")

    # --- TABELA DE HISTÓRICO ---
    st.divider()
    st.subheader("Histórico Completo (Excel)")
    if not df.empty:
        df_exibicao = df.drop(columns=['ID']).copy() # Esconde o ID na hora de mostrar
        df_exibicao['Data'] = pd.to_datetime(df_exibicao['Data']).dt.strftime('%d/%m/%Y')
        st.dataframe(df_exibicao, use_container_width=True)

# ==========================================
# ABA 2: DASHBOARD & EVOLUÇÃO FINANCEIRA
# ==========================================
with aba_dashboard:
    st.subheader("Evolução Financeira")
    
    if not df.empty:
        df_graficos = df.copy()
        df_graficos['Data'] = pd.to_datetime(df_graficos['Data'])
        df_graficos = df_graficos.sort_values('Data')

        # Cria uma coluna com o valor real matemático (Receita = positivo, Despesa = negativo)
        df_graficos['Valor_Real'] = df_graficos.apply(lambda x: x['Valor'] if x['Tipo'] == 'Receita' else -x['Valor'], axis=1)
        # Calcula o saldo acumulado ao longo do tempo
        df_graficos['Saldo_Acumulado'] = df_graficos['Valor_Real'].cumsum()

        # 1. Gráfico de Linha: Evolução do Saldo
        fig_saldo = px.line(df_graficos, x='Data', y='Saldo_Acumulado', markers=True, 
                            title="Curva de Evolução do Saldo Acumulado",
                            labels={'Saldo_Acumulado': 'Saldo (R$)', 'Data': 'Data'})
        # Pinta a linha de verde se o saldo final for positivo, vermelho se negativo
        cor_linha = 'green' if df_graficos['Saldo_Acumulado'].iloc[-1] >= 0 else 'red'
        fig_saldo.update_traces(line_color=cor_linha)
        st.plotly_chart(fig_saldo, use_container_width=True)

        col_graf1, col_graf2 = st.columns(2)
        
        # 2. Gráfico de Barras: Entradas vs Saídas
        with col_graf1:
            entradas_saidas = df_graficos.groupby('Tipo')['Valor'].sum().reset_index()
            fig_barras = px.bar(entradas_saidas, x='Tipo', y='Valor', color='Tipo',
                                title="Total Receitas vs Total Despesas",
                                color_discrete_map={'Receita': 'green', 'Despesa': 'red'})
            st.plotly_chart(fig_barras, use_container_width=True)

        # 3. Gráfico de Pizza: Composição das Despesas
        with col_graf2:
            despesas_df = df_graficos[df_graficos['Tipo'] == 'Despesa']
            if not despesas_df.empty:
                fig_pizza = px.pie(despesas_df, values='Valor', names='Categoria', 
                                title="Distribuição de Despesas por Categoria", hole=0.4)
                st.plotly_chart(fig_pizza, use_container_width=True)
            else:
                st.info("Nenhuma despesa registrada para gerar o gráfico.")
    else:
        st.warning("Adicione lançamentos para visualizar os gráficos.")

# ==========================================
# ABA 3: BALANÇO CONTÁBIL
# ==========================================
with aba_balanco:
    st.subheader("Balanço Contábil e Fluxo de Caixa")
    
    if not df.empty:
        # Cálculos de Realizados (Pagos)
        receitas_pagas = df[(df['Tipo'] == 'Receita') & (df['Status'] == 'Pago')]['Valor'].sum()
        despesas_pagas = df[(df['Tipo'] == 'Despesa') & (df['Status'] == 'Pago')]['Valor'].sum()
        saldo_realizado = receitas_pagas - despesas_pagas

        # Cálculos de Pendentes (A Pagar / A Receber)
        receitas_pendentes = df[(df['Tipo'] == 'Receita') & (df['Status'] == 'Pendente')]['Valor'].sum()
        despesas_pendentes = df[(df['Tipo'] == 'Despesa') & (df['Status'] == 'Pendente')]['Valor'].sum()
        
        # Saldo Projetado (O que tem hoje + O que vai entrar - O que vai sair)
        saldo_projetado = saldo_realizado + receitas_pendentes - despesas_pendentes

        # --- Exibição em Cartões (Métricas) ---
        st.markdown("### 🏦 Situação Atual (Caixa Real)")
        col1, col2, col3 = st.columns(3)
        col1.metric("Receitas Realizadas", f"R$ {receitas_pagas:,.2f}")
        col2.metric("Despesas Pagas", f"R$ {despesas_pagas:,.2f}")
        col3.metric("Saldo Líquido Atual", f"R$ {saldo_realizado:,.2f}", 
                    delta=f"{saldo_realizado:,.2f}", delta_color="normal")
        st.divider()
        st.markdown("### 🔮 Projeção Futura (Contas a Pagar/Receber)")
        col4, col5, col6 = st.columns(3)
        col4.metric("A Receber (Pendentes)", f"R$ {receitas_pendentes:,.2f}")
        col5.metric("A Pagar (Pendentes)", f"R$ {-despesas_pendentes:,.2f}")
        col6.metric("Saldo Projetado Final", f"R$ {saldo_projetado:,.2f}", 
                    delta=f"{(saldo_projetado - saldo_realizado):,.2f}", delta_color="normal")
        st.divider()
        st.markdown("### 📑 Demonstrativo de Resultados Simplificado (DRE)")
        dre_data = {
            "Descrição da Conta": ["(+) Receitas Totais (Pagas + Pendentes)", 
                                "(-) Despesas Totais (Pagas + Pendentes)", 
                                "(=) Resultado do Exercício (Lucro/Prejuízo)"],
            "Valor Total (R$)": [f"R$ {(receitas_pagas + receitas_pendentes):,.2f}", 
                                f"R$ {(despesas_pagas + despesas_pendentes):,.2f}", 
                                f"R$ {saldo_projetado:,.2f}"]
        }
        st.table(pd.DataFrame(dre_data))
    else:
        st.warning("Sem dados suficientes para gerar o balanço.")