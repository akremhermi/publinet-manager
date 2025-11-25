import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import os
from fpdf import FPDF
import altair as alt

# --- Helper Function: PDF Generation ---
def generate_pdf(dataframe, title, totals=None):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    # Title
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(200, 10, txt=title, ln=True, align='C')
    pdf.ln(10)
    
    # Totals (Optional)
    if totals:
        pdf.set_font("Arial", 'B', 12)
        for key, value in totals.items():
            pdf.cell(200, 10, txt=f"{key}: {value}", ln=True, align='L')
        pdf.ln(10)
    
    # Table Header
    pdf.set_font("Arial", 'B', 10)
    cols = dataframe.columns.tolist()
    col_width = 190 / len(cols)  # Distribute width evenly
    
    for col in cols:
        pdf.cell(col_width, 10, col, 1, 0, 'C')
    pdf.ln()
    
    # Table Rows
    pdf.set_font("Arial", size=10)
    for index, row in dataframe.iterrows():
        for col in cols:
            # Convert to string and handle encoding
            text = str(row[col]).encode('latin-1', 'replace').decode('latin-1')
            pdf.cell(col_width, 10, text, 1, 0, 'C')
        pdf.ln()
        
    return pdf.output(dest='S').encode('latin-1')

# --- Constants ---
CSV_FILE = "transactions.csv"
SERVICES_CSV = "services.csv"
EXPENSES_CSV = "expenses.csv"
STOCK_CSV = "stock.csv"
BALANCE_FILE = "balance.txt"
CARD_BALANCE_FILE = "card_balance.txt"

# --- Page Configuration ---
st.set_page_config(
    page_title="Publinet Manager",
    page_icon="🖨️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS for Modern UI ---
st.markdown("""
    <style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

    /* Global Styles */
    .stApp {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        font-family: 'Inter', sans-serif;
    }
    
    .main {
        background-color: transparent;
    }

    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: rgba(255, 255, 255, 0.95);
        border-right: 1px solid rgba(0,0,0,0.05);
        backdrop-filter: blur(10px);
    }
    
    /* Headings */
    h1, h2, h3 {
        color: #1a202c;
        font-family: 'Inter', sans-serif;
        font-weight: 700;
        letter-spacing: -0.02em;
    }
    
    /* Cards/Containers */
    .css-1r6slb0, .stContainer {
        background-color: white;
        padding: 2rem;
        border-radius: 16px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1);
        border: 1px solid rgba(255,255,255,0.5);
        transition: transform 0.2s ease;
    }
    
    /* Buttons */
    .stButton>button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        letter-spacing: 0.5px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        width: 100%;
        box-shadow: 0 4px 6px -1px rgba(118, 75, 162, 0.3);
        text-transform: uppercase;
        font-size: 0.9rem;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px) scale(1.02);
        box-shadow: 0 10px 15px -3px rgba(118, 75, 162, 0.4);
        background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
    }
    
    .stButton>button:active {
        transform: translateY(0);
    }
    
    /* Inputs */
    .stSelectbox > div > div, .stNumberInput > div > div, .stTextInput > div > div {
        background-color: white;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        transition: all 0.2s;
    }
    
    .stSelectbox > div > div:focus-within, .stNumberInput > div > div:focus-within, .stTextInput > div > div:focus-within {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }
    
    /* Metrics */
    [data-testid="stMetricValue"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3rem;
        font-weight: 800;
    }
    
    /* Success/Error Messages */
    .success-box {
        padding: 1.5rem;
        background: linear-gradient(to right, #d4edda, #c3e6cb);
        color: #155724;
        border-radius: 12px;
        border: none;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        margin-top: 1rem;
        animation: slideIn 0.5s ease;
    }
    
    .error-box {
        padding: 1.5rem;
        background: linear-gradient(to right, #f8d7da, #f5c6cb);
        color: #721c24;
        border-radius: 12px;
        border: none;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        margin-top: 1rem;
        animation: slideIn 0.5s ease;
    }
    
    @keyframes slideIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    /* DataFrame Styling */
    [data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    </style>
""", unsafe_allow_html=True)

# --- Helper Functions ---
def load_transactions():
    if os.path.exists(CSV_FILE):
        try:
            df = pd.read_csv(CSV_FILE)
            # Migration: Add Date column if missing
            if "Date" not in df.columns:
                df["Date"] = datetime.now().strftime("%Y-%m-%d")
                df.to_csv(CSV_FILE, index=False)
            # Migration: Add Card Cost column if missing
            if "Coût Carte" not in df.columns:
                df["Coût Carte"] = 0.0
                df.to_csv(CSV_FILE, index=False)
            return df.to_dict('records')
        except Exception as e:
            st.error(f"Erreur lors du chargement des données: {e}")
            return []
    return []

def save_transactions():
    if st.session_state['transactions']:
        df = pd.DataFrame(st.session_state['transactions'])
        df.to_csv(CSV_FILE, index=False)
    else:
        if os.path.exists(CSV_FILE):
             os.remove(CSV_FILE)

def load_card_balance():
    if os.path.exists(CARD_BALANCE_FILE):
        try:
            with open(CARD_BALANCE_FILE, "r") as f:
                return float(f.read().strip())
        except:
            return 0.0
    return 0.0

def save_card_balance(amount):
    with open(CARD_BALANCE_FILE, "w") as f:
        f.write(str(amount))

def load_services():
    if os.path.exists(SERVICES_CSV):
        try:
            df = pd.read_csv(SERVICES_CSV)
            # Migration: Add Ordre column if missing
            if "Ordre" not in df.columns:
                df["Ordre"] = range(1, len(df) + 1)
                df.to_csv(SERVICES_CSV, index=False)
            
            # Sort by Ordre
            df = df.sort_values(by="Ordre")
            return df
        except Exception:
            return pd.DataFrame(columns=["Service", "Prix Unitaire", "Ordre"])
    else:
        # Default services
        data = {
            "Service": [
                "Photocopie N/B", "Photocopie Couleur", "Impression", "Scanner", 
                "Inscription Concours", "Vente Fournitures", "Photocopie CIN",
                "Stylo Bleu", "Stylo Rouge", "Stylo Vert", "Gomme",
                "Tirage Noir Blanc", "Tirage Couleur"
            ],
            "Prix Unitaire": [
                0.200, 1.000, 0.300, 0.500, 
                5.000, 1.000, 0.400,
                0.500, 0.500, 0.500, 1.000,
                0.200, 1.000
            ]
        }
        df = pd.DataFrame(data)
        df["Ordre"] = range(1, len(df) + 1)
        df.to_csv(SERVICES_CSV, index=False)
        return df

def save_services(df):
    # Re-sort and re-number before saving
    df = df.sort_values(by="Ordre")
    df["Ordre"] = range(1, len(df) + 1)
    df.to_csv(SERVICES_CSV, index=False)
    st.session_state['services'] = df

def load_stock():
    if os.path.exists(STOCK_CSV):
        try:
            return pd.read_csv(STOCK_CSV)
        except Exception:
            return pd.DataFrame(columns=["Item", "Quantity", "Threshold", "Unit"])
    else:
        # Default Stock
        data = {
            "Item": ["Papier A4 (Feuilles)", "Stylo Bleu", "Stylo Rouge", "Encre Noire (ml)", "Encre Couleur (ml)"],
            "Quantity": [2500, 50, 50, 100, 100],
            "Threshold": [500, 5, 5, 20, 20],
            "Unit": ["Feuilles", "Pièces", "Pièces", "ml", "ml"]
        }
        df = pd.DataFrame(data)
        df.to_csv(STOCK_CSV, index=False)
        return df

def save_stock(df):
    df.to_csv(STOCK_CSV, index=False)
    st.session_state['stock'] = df



def load_expenses():
    if os.path.exists(EXPENSES_CSV):
        try:
            df = pd.read_csv(EXPENSES_CSV)
            # Migration: Add Date column if missing
            if "Date" not in df.columns:
                df["Date"] = datetime.now().strftime("%Y-%m-%d")
                df.to_csv(EXPENSES_CSV, index=False)
            return df.to_dict('records')
        except Exception as e:
            st.error(f"Erreur lors du chargement des dépenses: {e}")
            return []
    return []

def save_expenses():
    if st.session_state['expenses']:
        df = pd.DataFrame(st.session_state['expenses'])
        df.to_csv(EXPENSES_CSV, index=False)
    else:
        if os.path.exists(EXPENSES_CSV):
             os.remove(EXPENSES_CSV)

def load_balance():
    if os.path.exists(BALANCE_FILE):
        try:
            with open(BALANCE_FILE, "r") as f:
                content = f.read().strip()
                if "," in content:
                    # New format: YYYY-MM,amount
                    _, amount = content.split(",")
                    return float(amount)
                else:
                    # Legacy format: amount
                    return float(content)
        except:
            return 0.0
    return 0.0

def is_balance_locked():
    if os.path.exists(BALANCE_FILE):
        try:
            with open(BALANCE_FILE, "r") as f:
                content = f.read().strip()
                if "," in content:
                    saved_month, _ = content.split(",")
                    current_month = datetime.now().strftime("%Y-%m")
                    return saved_month == current_month
        except:
            return False
    return False

def save_balance(amount):
    current_month = datetime.now().strftime("%Y-%m")
    with open(BALANCE_FILE, "w") as f:
        f.write(f"{current_month},{amount}")

def add_transaction(service, quantity, price, card_cost=0.0):
    total = quantity * price
    timestamp = datetime.now().strftime("%H:%M:%S")
    date_str = datetime.now().strftime("%Y-%m-%d")
    st.session_state['transactions'].append({
        "Date": date_str,
        "Heure": timestamp,
        "Service": service,
        "Quantité": quantity,
        "Prix Unitaire": price,
        "Total": total,
        "Coût Carte": card_cost
    })
    save_transactions()
    
    # --- Card Balance Update ---
    if card_cost > 0:
        if 'card_balance' in st.session_state:
            st.session_state['card_balance'] -= card_cost
            save_card_balance(st.session_state['card_balance'])
    
    # --- Stock Decrement Logic ---
    stock_df = st.session_state['stock'].copy()
    stock_updated = False
    
    # 1. Direct Match (e.g. "Stylo Bleu")
    if service in stock_df['Item'].values:
        idx = stock_df[stock_df['Item'] == service].index[0]
        stock_df.at[idx, 'Quantity'] -= quantity
        stock_updated = True
        
    # 2. Paper Consumption (Photocopies, Impressions)
    # Keywords to trigger paper decrement
    paper_keywords = ["Photocopie", "Impression", "Tirage"]
    if any(keyword in service for keyword in paper_keywords):
        # Find "Papier A4 (Feuilles)"
        if "Papier A4 (Feuilles)" in stock_df['Item'].values:
            idx = stock_df[stock_df['Item'] == "Papier A4 (Feuilles)"].index[0]
            stock_df.at[idx, 'Quantity'] -= quantity
            stock_updated = True
            
    if stock_updated:
        save_stock(stock_df)
        # Check for low stock
        low_stock = stock_df[stock_df['Quantity'] <= stock_df['Threshold']]
        if not low_stock.empty:
            for _, row in low_stock.iterrows():
                st.toast(f"⚠️ Attention: Stock bas pour {row['Item']} ({row['Quantity']} {row['Unit']})", icon="⚠️")
    # Toast handled in UI after rerun

def add_expense(description, amount):
    timestamp = datetime.now().strftime("%H:%M:%S")
    date_str = datetime.now().strftime("%Y-%m-%d")
    st.session_state['expenses'].append({
        "Date": date_str,
        "Heure": timestamp,
        "Description": description,
        "Montant": amount
    })
    save_expenses()
    st.toast("Dépense ajoutée avec succès!", icon="💸")

# --- Session State Initialization ---
if 'transactions' not in st.session_state:
    st.session_state['transactions'] = load_transactions()

if 'services' not in st.session_state:
    st.session_state['services'] = load_services()

if 'stock' not in st.session_state:
    st.session_state['stock'] = load_stock()

if 'expenses' not in st.session_state:
    st.session_state['expenses'] = load_expenses()

if 'opening_balance' not in st.session_state:
    st.session_state['opening_balance'] = load_balance()

if 'card_balance' not in st.session_state:
    st.session_state['card_balance'] = load_card_balance()

def get_total_revenue():
    if not st.session_state['transactions']:
        return 0.0
    df = pd.DataFrame(st.session_state['transactions'])
    # Filter for today only for the daily total
    today = datetime.now().strftime("%Y-%m-%d")
    if "Date" in df.columns:
        df_today = df[df["Date"] == today]
        return df_today['Total'].sum()
    return df['Total'].sum()

def get_total_expenses():
    if not st.session_state['expenses']:
        return 0.0
    df = pd.DataFrame(st.session_state['expenses'])
    # Filter for today only for the daily total
    today = datetime.now().strftime("%Y-%m-%d")
    if "Date" in df.columns:
        df_today = df[df["Date"] == today]
        return df_today['Montant'].sum()
    return df['Montant'].sum()

# --- Sidebar Navigation ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/2921/2921226.png", width=80)
    st.title("Publinet Manager")
    
    # Opening Balance Input
    st.markdown("### 💰 Montant Initial (Fixe)")
    
    is_locked = is_balance_locked()
    disable_input = is_locked
    
    if is_locked:
        st.info("🔒 Montant verrouillé pour ce mois.")
        if st.checkbox("🔓 Modifier (Correction)"):
            disable_input = False
            
    new_balance = st.number_input(
        "Montant début de mois (TND)",
        min_value=0.0,
        value=st.session_state['opening_balance'],
        step=1.0,
        format="%.3f",
        key="balance_input",
        help="Ce montant ne change pas. C'est le fond de caisse au début de la période.",
        disabled=disable_input
    )
    
    if new_balance != st.session_state['opening_balance']:
        st.session_state['opening_balance'] = new_balance
        save_balance(new_balance)
        st.toast("Montant initial mis à jour!")
        st.rerun()

    # Real-Time Cash Display
    # Calculate cumulative cash: Initial + All Revenue - All Expenses
    # Note: get_total_revenue/expenses now return TODAY's total.
    # We need GLOBAL totals for the current cash calculation.
    
    global_rev = 0.0
    if st.session_state['transactions']:
        global_rev = pd.DataFrame(st.session_state['transactions'])['Total'].sum()
        
    global_exp = 0.0
    if st.session_state['expenses']:
        global_exp = pd.DataFrame(st.session_state['expenses'])['Montant'].sum()
        
    current_cash = st.session_state['opening_balance'] + global_rev - global_exp
    
    st.markdown("### 💵 Montant Actuel (Caisse)")
    st.markdown(
        f"""
        <div style="background-color: #e6fffa; padding: 10px; border-radius: 10px; border: 1px solid #b2f5ea; text-align: center;">
            <h2 style="color: #2c7a7b; margin: 0;">{current_cash:.3f} TND</h2>
            <p style="color: #285e61; margin: 0; font-size: 0.8rem;">En temps réel</p>
        </div>
        """, 
        unsafe_allow_html=True
    )
    
    # --- Card Balance Display ---
    st.markdown("### 💳 Solde e-Dinar")
    st.markdown(
        f"""
        <div style="background-color: #fff5f5; padding: 10px; border-radius: 10px; border: 1px solid #fed7d7; text-align: center;">
            <h2 style="color: #c53030; margin: 0;">{st.session_state['card_balance']:.3f} TND</h2>
            <p style="color: #9b2c2c; margin: 0; font-size: 0.8rem;">Virtuel</p>
        </div>
        """, 
        unsafe_allow_html=True
    )
    
    with st.expander("➕ Recharger Carte"):
        recharge_amount = st.number_input("Montant à ajouter", min_value=0.0, step=10.0, format="%.3f")
        if st.button("Recharger"):
            st.session_state['card_balance'] += recharge_amount
            save_card_balance(st.session_state['card_balance'])
            st.success("Carte rechargée !")
            st.rerun()
    
    st.markdown("---")
    st.markdown("🟢 **Base de données connectée**")
    st.caption("Données sauvegardées automatiquement.")
    st.caption("© 2025 Publinet System")

# --- Top Navigation ---
page = st.radio(
    "Navigation",
    ["Tableau de Bord", "Saisie des opérations", "Journal du Jour", "Archives & Journaux", "Gestion des Dépenses", "Gestion de Stock", "Clôture de Caisse", "Gestion des Services"],
    index=0,
    horizontal=True,
    label_visibility="collapsed"
)
st.markdown("---")

# --- Page 0: Tableau de Bord ---
if page == "Tableau de Bord":
    st.title("📊 Tableau de Bord")
    st.markdown("Aperçu de votre activité.")
    
    # --- KPIs ---
    total_rev_month = 0.0
    total_tx_month = 0
    avg_basket = 0.0
    
    if st.session_state['transactions']:
        df = pd.DataFrame(st.session_state['transactions'])
        if "Date" in df.columns:
            # Filter for current month
            current_month = datetime.now().strftime("%Y-%m")
            df['Month'] = pd.to_datetime(df['Date']).dt.strftime("%Y-%m")
            df_month = df[df['Month'] == current_month]
            
            total_rev_month = df_month['Total'].sum()
            total_tx_month = len(df_month)
            if total_tx_month > 0:
                avg_basket = total_rev_month / total_tx_month

    col1, col2, col3 = st.columns(3)
    col1.metric("Recettes du Mois", f"{total_rev_month:.3f} TND")
    col2.metric("Transactions (Mois)", f"{total_tx_month}")
    col3.metric("Panier Moyen", f"{avg_basket:.3f} TND")
    
    st.markdown("---")
    
    if st.session_state['transactions']:
        df = pd.DataFrame(st.session_state['transactions'])
        df['Date'] = pd.to_datetime(df['Date'])
        
        # --- 1. Revenue Trend (Last 7 Days) ---
        st.subheader("📈 Évolution des Recettes (7 derniers jours)")
        last_7_days = datetime.now() - timedelta(days=7)
        df_7 = df[df['Date'] >= last_7_days]
        
        if not df_7.empty:
            daily_rev = df_7.groupby('Date')['Total'].sum().reset_index()
            
            chart_trend = alt.Chart(daily_rev).mark_line(point=True).encode(
                x=alt.X('Date', axis=alt.Axis(format='%d/%m')),
                y=alt.Y('Total', title='Recettes (TND)'),
                tooltip=['Date', 'Total']
            ).properties(height=300)
            
            st.altair_chart(chart_trend, use_container_width=True)
        else:
            st.info("Pas assez de données pour les 7 derniers jours.")
            
        col_charts_1, col_charts_2 = st.columns(2)
        
        # --- 2. Top Services ---
        with col_charts_1:
            st.subheader("🏆 Top Services")
            service_dist = df.groupby('Service')['Total'].sum().reset_index()
            
            chart_pie = alt.Chart(service_dist).mark_arc(innerRadius=50).encode(
                theta=alt.Theta(field="Total", type="quantitative"),
                color=alt.Color(field="Service", type="nominal"),
                tooltip=['Service', 'Total']
            ).properties(height=300)
            
            st.altair_chart(chart_pie, use_container_width=True)
            
        # --- 3. Peak Hours ---
        with col_charts_2:
            st.subheader("⏰ Heures de Pointe")
            if "Heure" in df.columns:
                df['Hour'] = pd.to_datetime(df['Heure'], format='%H:%M:%S').dt.hour
                hourly_counts = df.groupby('Hour').size().reset_index(name='Transactions')
                
                chart_bar = alt.Chart(hourly_counts).mark_bar().encode(
                    x=alt.X('Hour', title='Heure (0-23)'),
                    y=alt.Y('Transactions', title='Nombre de clients'),
                    tooltip=['Hour', 'Transactions']
                ).properties(height=300)
                
                st.altair_chart(chart_bar, use_container_width=True)
    else:
        st.info("Aucune donnée disponible pour les graphiques.")

# --- Page 1: Saisie des opérations ---
elif page == "Saisie des opérations":
    st.title("📝 Nouvelle Opération")
    st.markdown("Remplissez le formulaire ci-dessous pour ajouter une transaction.")
    
    with st.container():
        col1, col2 = st.columns([1, 1])
        
        with col1:
            service_list = st.session_state['services']['Service'].tolist()
            service = st.selectbox("Service", service_list)
            
            # Get default price for selected service
            default_price = 0.0
            if not st.session_state['services'].empty:
                 price_row = st.session_state['services'].loc[
                    st.session_state['services']['Service'] == service, 
                    'Prix Unitaire'
                ]
                 if not price_row.empty:
                     default_price = price_row.values[0]

            quantity = st.number_input("Quantité", min_value=1, value=1, step=1)
            
        with col2:
            price = st.number_input("Prix Unitaire (TND)", min_value=0.0, value=float(default_price), step=0.1, format="%.3f")
            st.markdown(f"### Total Estimé: **{quantity * price:.3f} TND**")
            
        # --- Card Payment Option ---
        st.markdown("---")
        use_card = st.checkbox("💳 Paiement via Carte e-Dinar ?")
        card_cost = 0.0
        if use_card:
            card_cost = st.number_input("Montant débité de la carte (TND)", min_value=0.0, step=0.1, format="%.3f")
            
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Ajouter l'opération", use_container_width=True):
            add_transaction(service, quantity, price, card_cost)
            st.session_state['show_success_toast'] = True
            st.rerun()

    if st.session_state.get('show_success_toast', False):
        st.toast("Opération ajoutée avec succès! 🎉", icon="✅")
        st.session_state['show_success_toast'] = False

    # --- Recent History (Last 3 Items) ---
    st.markdown("---")
    st.markdown("#### 🕒 Dernières Opérations Ajoutées")
    
    if st.session_state['transactions']:
        # Get last 3 transactions
        recent_tx = st.session_state['transactions'][-3:]
        # Reverse to show newest first
        recent_tx.reverse()
        
        df_recent = pd.DataFrame(recent_tx)
        # Select relevant columns
        cols_to_show = ["Heure", "Service", "Quantité", "Prix Unitaire", "Total"]
        # Check if columns exist (migration safety)
        existing_cols = [c for c in cols_to_show if c in df_recent.columns]
        
        if existing_cols:
            st.dataframe(
                df_recent[existing_cols].style.format({
                    "Prix Unitaire": "{:.3f}",
                    "Total": "{:.3f}"
                }),
                use_container_width=True,
                height=150
            )
    else:
        st.caption("Aucune opération récente.")

# --- Page 2: Journal du Jour ---
elif page == "Journal du Jour":
    today_fr = datetime.now().strftime("%d/%m/%Y")
    st.title(f"📅 Journal du Jour ({today_fr})")
    
    if st.session_state['transactions']:
        df = pd.DataFrame(st.session_state['transactions'])
        today = datetime.now().strftime("%Y-%m-%d")
        
        if "Date" in df.columns:
            df = df[df["Date"] == today]
            
        if not df.empty:
            total_jour = df['Total'].sum()
            st.metric("Recettes du Jour", f"{total_jour:.3f} TND")
            st.dataframe(df[["Heure", "Service", "Quantité", "Prix Unitaire", "Total"]], use_container_width=True)
            
            col_pdf, col_del = st.columns([1, 1])
            with col_pdf:
                pdf_data = generate_pdf(df[["Heure", "Service", "Quantité", "Prix Unitaire", "Total"]], f"Journal du {today_fr}", {"Total Recettes": f"{total_jour:.3f} TND"})
                st.download_button(
                    label="📄 Télécharger PDF",
                    data=pdf_data,
                    file_name=f"Journal_{today}.pdf",
                    mime="application/pdf",
                )
            
            with col_del:
                if st.button("🗑️ Supprimer la dernière entrée"):
                    if st.session_state['transactions']:
                        st.session_state['transactions'].pop()
                        save_transactions()
                        st.toast("Dernière opération supprimée !", icon="🗑️")
                        st.rerun()
        else:
            st.info("Aucune opération aujourd'hui.")
    else:
        st.info("Aucune opération enregistrée.")

# --- Page 3: Archives & Journaux ---
elif page == "Archives & Journaux":
    st.title("🗄️ Archives & Journaux")
    
    # --- Exact Date Filter ---
    st.markdown("### 📅 Recherche par Date")
    st.markdown("Sélectionnez une date précise pour voir toutes les opérations.")
    
    search_date = st.date_input("Choisir une date", datetime.now(), format="DD/MM/YYYY")
    search_date_str = search_date.strftime("%Y-%m-%d")
    search_date_fr = search_date.strftime("%d/%m/%Y")
    
    st.markdown(f"#### Opérations du {search_date_fr}")
    
    if st.session_state['transactions']:
        df_t = pd.DataFrame(st.session_state['transactions'])
        if "Date" in df_t.columns:
            day_ops = df_t[df_t['Date'] == search_date_str]
            if not day_ops.empty:
                # Calculate totals for this specific day
                total_rev = day_ops['Total'].sum()
                st.metric("Recettes Totales", f"{total_rev:.3f} TND")
                
                pdf_data_day = generate_pdf(day_ops[["Heure", "Service", "Quantité", "Prix Unitaire", "Total"]], f"Journal du {search_date_fr}", {"Total Recettes": f"{total_rev:.3f} TND"})
                st.download_button(
                    label="📄 Télécharger PDF",
                    data=pdf_data_day,
                    file_name=f"Journal_{search_date_str}.pdf",
                    mime="application/pdf",
                )
                
                st.dataframe(
                    day_ops[["Heure", "Service", "Quantité", "Prix Unitaire", "Total"]], 
                    use_container_width=True
                )
            else:
                st.info(f"Aucune opération trouvée pour le {search_date_fr}.")
    else:
        st.info("Aucune transaction enregistrée.")

    st.markdown("---")
    st.markdown("### 📊 Vue Mensuelle (Résumé)")
    
    # Month Selection
    current_year = datetime.now().year
    current_month = datetime.now().month
    months = list(range(1, 13))
    month_names = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", 
                   "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
    
    col1, col2 = st.columns(2)
    with col1:
        selected_month_index = st.selectbox("Mois", range(len(months)), index=current_month-1, format_func=lambda x: month_names[x])
        selected_month = months[selected_month_index]
    with col2:
        selected_year = st.number_input("Année", min_value=2024, max_value=2030, value=current_year)
        
    # Filter Data
    start_date = f"{selected_year}-{selected_month:02d}-01"
    # Logic to get end of month
    if selected_month == 12:
        end_date = f"{selected_year+1}-01-01"
    else:
        end_date = f"{selected_year}-{selected_month+1:02d}-01"
        
    daily_summary = pd.DataFrame()
    
    # Process Transactions
    if st.session_state['transactions']:
        df_t = pd.DataFrame(st.session_state['transactions'])
        if "Date" in df_t.columns:
            mask = (pd.to_datetime(df_t['Date']) >= pd.to_datetime(start_date)) & (pd.to_datetime(df_t['Date']) < pd.to_datetime(end_date))
            df_t_month = df_t[mask]
            if not df_t_month.empty:
                rev_daily = df_t_month.groupby('Date')['Total'].sum()
                daily_summary = pd.DataFrame(rev_daily).rename(columns={'Total': 'Recettes'})
    
    # Process Expenses
    if st.session_state['expenses']:
        df_e = pd.DataFrame(st.session_state['expenses'])
        if "Date" in df_e.columns:
            mask = (pd.to_datetime(df_e['Date']) >= pd.to_datetime(start_date)) & (pd.to_datetime(df_e['Date']) < pd.to_datetime(end_date))
            df_e_month = df_e[mask]
            if not df_e_month.empty:
                exp_daily = df_e_month.groupby('Date')['Montant'].sum()
                if daily_summary.empty:
                    daily_summary = pd.DataFrame(exp_daily).rename(columns={'Montant': 'Dépenses'})
                else:
                    daily_summary['Dépenses'] = exp_daily
    
    # Finalize Summary
    if not daily_summary.empty:
        if 'Recettes' not in daily_summary.columns: daily_summary['Recettes'] = 0.0
        if 'Dépenses' not in daily_summary.columns: daily_summary['Dépenses'] = 0.0
        daily_summary = daily_summary.fillna(0.0)
        daily_summary['Net (Caisse)'] = daily_summary['Recettes'] - daily_summary['Dépenses']
        
        # Display Summary
        st.markdown(f"#### Résumé - {month_names[selected_month_index]} {selected_year}")
        
        # Calculate monthly totals
        total_rev_month = daily_summary['Recettes'].sum()
        total_exp_month = daily_summary['Dépenses'].sum()
        total_net_month = daily_summary['Net (Caisse)'].sum()
        
        pdf_data_month = generate_pdf(
            daily_summary.reset_index(), 
            f"Résumé Mensuel - {month_names[selected_month_index]} {selected_year}", 
            {
                "Total Recettes": f"{total_rev_month:.3f} TND",
                "Total Dépenses": f"{total_exp_month:.3f} TND",
                "Net (Caisse)": f"{total_net_month:.3f} TND"
            }
        )
        
        st.download_button(
            label="📄 Télécharger Résumé PDF",
            data=pdf_data_month,
            file_name=f"Resume_{selected_month}_{selected_year}.pdf",
            mime="application/pdf",
        )
        
        # Format dates in summary table
        if not daily_summary.empty:
            # Convert index (Date) to DD/MM/YYYY for display
            daily_summary.index = pd.to_datetime(daily_summary.index).strftime("%d/%m/%Y")
            st.dataframe(daily_summary, use_container_width=True)
    else:
        st.info("Aucune donnée pour ce mois.")

# --- Page 4: Gestion des Dépenses ---
elif page == "Gestion des Dépenses":
    st.title("📉 Gestion des Dépenses")
    st.markdown("Enregistrez les sorties d'argent (achat papier, encre, prélèvements...).")
    
    with st.container():
        col1, col2 = st.columns([2, 1])
        with col1:
            desc = st.text_input("Description (ex: Achat Papier, Prélèvement Personnel)")
        with col2:
            montant = st.number_input("Montant (TND)", min_value=0.0, step=0.1, format="%.3f")
            
        if st.button("Ajouter Dépense", use_container_width=True):
            if desc and montant > 0:
                add_expense(desc, montant)
                st.rerun()
            else:
                st.warning("Veuillez remplir la description et le montant.")
    
    st.markdown("---")
    st.subheader("Historique des Dépenses")
    
    if st.session_state['expenses']:
        df_exp = pd.DataFrame(st.session_state['expenses'])
        st.dataframe(
            df_exp.style.format({"Montant": "{:.3f} TND"}),
            use_container_width=True
        )
        
        if st.button("🗑️ Supprimer la dernière dépense"):
            st.session_state['expenses'].pop()
            save_expenses()
            st.rerun()
    else:
        st.info("Aucune dépense enregistrée.")

# --- Page 5: Gestion de Stock ---
elif page == "Gestion de Stock":
    st.title("📦 Gestion de Stock")
    st.markdown("Suivez vos consommables et articles en vente.")
    
    # Visual Alert for Low Stock
    stock_df = st.session_state['stock']
    low_stock = stock_df[stock_df['Quantity'] <= stock_df['Threshold']]
    
    if not low_stock.empty:
        st.error(f"⚠️ Attention: {len(low_stock)} articles sont en stock bas !")
        for _, row in low_stock.iterrows():
            st.warning(f"**{row['Item']}**: {row['Quantity']} {row['Unit']} restants (Seuil: {row['Threshold']})")
    
    st.markdown("### 📋 État du Stock")
    
    edited_stock = st.data_editor(
        st.session_state['stock'],
        num_rows="dynamic",
        use_container_width=True,
        key="stock_editor",
        column_config={
            "Item": st.column_config.TextColumn("Article", required=True),
            "Quantity": st.column_config.NumberColumn("Quantité", min_value=0, step=1, required=True),
            "Threshold": st.column_config.NumberColumn("Seuil d'alerte", min_value=0, step=1, required=True),
            "Unit": st.column_config.SelectboxColumn(
                "Unité",
                options=["Feuilles", "Pièces", "ml", "Paquets", "Cartouches"],
                required=True
            )
        }
    )
    
    if st.button("💾 Enregistrer le Stock", use_container_width=True):
        save_stock(edited_stock)
        st.success("Stock mis à jour avec succès!")
        st.rerun()

# --- Page 6: Clôture de Caisse ---
elif page == "Clôture de Caisse":
    st.title("🔒 Clôture de Caisse")
    
    fond_caisse = st.session_state['opening_balance']
    total_recettes = get_total_revenue()
    total_depenses = get_total_expenses()
    total_theorique = (fond_caisse + total_recettes) - total_depenses
    
    st.markdown("### 1. Calcul du Total Attendu")
    st.markdown("Voici ce que le système attend dans la caisse :")
    
    # Equation display
    col1, col2, col3, col4, col5 = st.columns([1, 0.2, 1, 0.2, 1])
    with col1:
        st.metric("💰 Fond Initial", f"{fond_caisse:.3f}")
    with col2:
        st.markdown("<h2 style='text-align: center;'>+</h2>", unsafe_allow_html=True)
    with col3:
        st.metric("➕ Recettes", f"{total_recettes:.3f}")
    with col4:
        st.markdown("<h2 style='text-align: center;'>-</h2>", unsafe_allow_html=True)
    with col5:
        st.metric("➖ Dépenses", f"{total_depenses:.3f}")
        
    st.markdown("---")
    st.markdown(f"<h2 style='text-align: center; color: #4b6cb7;'>= Total Théorique : {total_theorique:.3f} TND</h2>", unsafe_allow_html=True)
    st.markdown("---")
    
    st.markdown("### 2. Vérification")
    st.markdown("Comptez l'argent dans votre caisse et entrez le montant ci-dessous.")
    
    montant_reel = st.number_input("💵 Montant Réel (Ce que vous avez compté)", min_value=0.0, step=0.1, format="%.3f")
    
    if montant_reel > 0:
        difference = montant_reel - total_theorique
        
        st.markdown("### 3. Résultat")
        
        if abs(difference) < 0.001:
            st.markdown("""
                <div class="success-box">
                    <h3>✅ Caisse Exacte !</h3>
                    <p>Le montant compté correspond parfaitement au calcul théorique.</p>
                </div>
            """, unsafe_allow_html=True)
            st.balloons()
        elif difference > 0:
            st.markdown(f"""
                <div class="success-box">
                    <h3>📈 Excédent de Caisse (Gain)</h3>
                    <p>Vous avez <strong>+{difference:.3f} TND</strong> de plus que prévu.</p>
                    <p>Attendu : {total_theorique:.3f} | Compté : {montant_reel:.3f}</p>
                </div>
            """, unsafe_allow_html=True)
            st.balloons()
        else:
            st.markdown(f"""
                <div class="error-box">
                    <h3>📉 Manque en Caisse (Perte)</h3>
                    <p>Il manque <strong>{difference:.3f} TND</strong> dans la caisse.</p>
                    <p>Attendu : {total_theorique:.3f} | Compté : {montant_reel:.3f}</p>
                </div>
            """, unsafe_allow_html=True)

# --- Page 6: Gestion des Services ---
elif page == "Gestion des Services":
    st.title("⚙️ Gestion des Services")
    st.markdown("Modifiez les prix, changez l'ordre ou ajoutez de nouveaux services.")
    
    with st.container():
        st.info("💡 Astuce: Modifiez la colonne 'Ordre' pour changer la position (ex: mettez '1' pour le premier).")
        
        edited_df = st.data_editor(
            st.session_state['services'],
            num_rows="dynamic",
            use_container_width=True,
            key="service_editor",
            column_config={
                "Ordre": st.column_config.NumberColumn(
                    "Ordre d'affichage",
                    help="Plus le chiffre est petit, plus le service apparaît en haut.",
                    min_value=1,
                    step=1,
                    format="%d"
                ),
                "Prix Unitaire": st.column_config.NumberColumn(
                    "Prix Unitaire (TND)",
                    min_value=0,
                    step=0.050,
                    format="%.3f TND"
                )
            }
        )
        
        if st.button("💾 Enregistrer les modifications", use_container_width=True):
            save_services(edited_df)
            st.success("Services mis à jour et réorganisés avec succès!")
            st.rerun()

