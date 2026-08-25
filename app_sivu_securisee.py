import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime, date, timedelta
import json
import re
import hashlib

# Configuration
st.set_page_config(
    page_title="SIVU - Accès Sécurisé§§",
    page_icon="🔐",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# MOT DE PASSE (à§§ changer !)
MOT_DE_PASSE = "SIVU2026!"  # Changez ce mot de passe

# Configuration des villages
VILLAGES_CONFIG = {
    "Sé§§vignacq (2 parts)": 2,
    "Village 2 (2 parts)": 2,
    "Village 3 (1 part)": 1,
    "Village 4 (1 part)": 1,
    "Village 5 (1 part)": 1
}
TOTAL_PARTS = sum(VILLAGES_CONFIG.values())

AGENTS = ["Agent 1", "Agent 2"]

MATERIEL_SYNONYMES = {
    "Souffleur": ["souffleur", "souffle", "aspi"],
    "Rotofil": ["rotofil", "coupe-bordure", "fil"],
    "Taille-haies électrique": ["taille-haies électrique", "taille haies elec"],
    "Taille-haies thermique": ["taille-haies thermique", "taille haies therm"],
    "Tronç§§onneuse 50 cm": ["tronç§§onneuse 50", "tronconneuse 50", "50 cm"],
    "Tronç§§onneuse 30 cm": ["tronç§§onneuse 30", "tronconneuse 30", "30 cm"],
    "Poste désherbage": ["dé§§sherbeur", "desherbeur", "poster"],
    "Tondeuse": ["tondeuse", "tonte"],
    "É§€barbeuse": ["é§§barbeuse", "meuleuse"],
    "Perç§§ceuse": ["perç§§ceuse", "perceuse", "visseuse"],
    "Scie circulaire": ["scie circulaire", "scie"],
    "Nettoyeur haute pression": ["nettoyeur", "karcher", "pression"]
}

TYPES_INTERVENTION = [
    "Maintenance électrique", "Plomberie", "Entretien espaces verts",
    "Entretien piscine", "Dé§§pannage", "Travaux neufs",
    "Administration/Formation", "Dé§§placement", "Autre"
]
PRIORITES = ["Urgente", "Haute", "Moyenne", "Basse"]
STATUTS = ["Terminé§§", "En cours", "Reporté§§", "Annulé§§"]
STATUTS_PLANNING = ["Pré§§sent", "Congé§§ annuel (CA)", "Arrê§§t maladie", "Vacances", "Formation"]

# CSS
st.markdown("""
<style>
    .stApp { max-width: 100%; padding: 10px; }
    .stButton > button { width: 100%; height: 60px; font-size: 18px; border-radius: 12px; margin: 5px 0; }
    .login-box {
        background: white;
        padding: 30px;
        border-radius: 15px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        max-width: 400px;
        margin: 50px auto;
    }
    .success-box {
        background: #d4edda;
        color: #155724;
        padding: 15px;
        border-radius: 12px;
        border-left: 5px solid #28a745;
        margin: 10px 0;
    }
    .info-box {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 15px;
        border-radius: 12px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialisation base de données
def init_db():
    conn = sqlite3.connect('sivu_securisee.db')
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS interventions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, agent TEXT, village TEXT, type_intervention TEXT,
        description TEXT, duree REAL, qualification TEXT, materiel TEXT,
        budget REAL, priorite TEXT, statut TEXT, materiel_heures TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS planning (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, agent TEXT, statut TEXT, commentaires TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS materiel (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT, categorie TEXT, village TEXT, date_achat TEXT,
        prix_achat REAL, etat TEXT, localisation TEXT,
        periodicite_entretien INTEGER, dernier_entretien_date TEXT,
        dernier_entretien_type TEXT, prochain_entretien_date TEXT,
        notes TEXT, heures_totales REAL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    conn.commit()
    conn.close()

# Authentification
def check_password():
    """Vé§§rifie le mot de passe"""
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    
    if not st.session_state.logged_in:
        st.markdown("""
        <div style='text-align: center; padding: 20px;'>
            <h1>🔐 SIVU - Accès Sécurisé§§</h1>
            <p>Application ré€servé§§e aux agents du SIVU</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        
        username = st.text_input("👤 Identifiant", placeholder="sivu")
        password = st.text_input("🔑 Mot de passe", type="password")
        
        if st.button("🔓 Se connecter", type="primary"):
            if username == "sivu" and password == MOT_DE_PASSE:
                st.session_state.logged_in = True
                st.success("✅ Connexion ré€ussie !")
                st.rerun()
            else:
                st.error("❌ Identifiant ou mot de passe incorrect")
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.info("ℹ️ Application ré€servé§§e aux agents du SIVU des 5 villages")
        st.stop()

# Fonctions utilitaires
def extract_intervention_from_text(text):
    result = {
        'date': str(date.today()),
        'agent': None,
        'village': None,
        'type_intervention': None,
        'description': text,
        'duree': None,
        'materiel': [],
        'budget': 0,
        'priorite': 'Moyenne',
        'statut': 'Terminé§§'
    }
    
    text_lower = text.lower()
    
    if 'agent 1' in text_lower:
        result['agent'] = 'Agent 1'
    elif 'agent 2' in text_lower:
        result['agent'] = 'Agent 2'
    
    for village in VILLAGES_CONFIG.keys():
        if village.lower().split()[0] in text_lower:
            result['village'] = village
            break
    
    for type_int in TYPES_INTERVENTION:
        if type_int.lower() in text_lower:
            result['type_intervention'] = type_int
            break
    
    duree_patterns = [r'(\d+)[\s\-]?heures?', r'(\d+)[\s\-]?h\b', r'(\d+)h(\d+)']
    for pattern in duree_patterns:
        match = re.search(pattern, text_lower)
        if match:
            if match.group(2):
                result['duree'] = float(match.group(1)) + float(match.group(2))/60
            else:
                result['duree'] = float(match.group(1))
            break
    
    detected_materiel = {}
    for materiel_nom, synonymes in MATERIEL_SYNONYMES.items():
        for synonyme in synonymes:
            if synonyme in text_lower:
                detected_materiel[materiel_nom] = 1.0
                break
    
    if detected_materiel:
        result['materiel'] = detected_materiel
    
    if 'urgent' in text_lower:
        result['priorite'] = 'Urgente'
    
    if 'en cours' in text_lower:
        result['statut'] = 'En cours'
    
    return result

def save_intervention(data):
    conn = sqlite3.connect('sivu_securisee.db')
    c = conn.cursor()
    c.execute('''INSERT INTO interventions 
        (date, agent, village, type_intervention, description, duree, qualification, materiel, 
         budget, priorite, statut, materiel_heures)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (data['date'], data['agent'], data['village'], data['type'], data['description'],
         data['duree'], data['qualification'], json.dumps(data['materiel']), data['budget'], 
         data['priorite'], data['statut'], json.dumps(data['materiel_heures'] or {})))
    conn.commit()
    conn.close()

def save_planning(data):
    conn = sqlite3.connect('sivu_securisee.db')
    c = conn.cursor()
    c.execute('SELECT id FROM planning WHERE date = ? AND agent = ?', (data['date'], data['agent']))
    existing = c.fetchone()
    if existing:
        c.execute('UPDATE planning SET statut = ?, commentaires = ? WHERE date = ? AND agent = ?',
                 (data['statut'], data['commentaires'], data['date'], data['agent']))
    else:
        c.execute('INSERT INTO planning (date, agent, statut, commentaires) VALUES (?, ?, ?, ?)',
                 (data['date'], data['agent'], data['statut'], data['commentaires']))
    conn.commit()
    conn.close()

def get_quarter_data(quarter, year):
    conn = sqlite3.connect('sivu_securisee.db')
    months = [(quarter-1)*3+1, (quarter-1)*3+2, (quarter-1)*3+3]
    query = '''SELECT * FROM interventions WHERE 
        (strftime('%m', date) IN ({})) AND (strftime('%Y', date) = '{}')'''.format(
        ','.join([f"'{str(m).zfill(2)}'" for m in months]), year)
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def calculate_village_shares(df):
    village_hours = df.groupby('village')['duree'].sum().reset_index()
    village_hours.columns = ['Village', 'Heures']
    village_hours['Parts'] = village_hours['Village'].apply(lambda x: VILLAGES_CONFIG.get(x, 1))
    total_hours = village_hours['Heures'].sum()
    village_hours['Heures_thé§§oriques'] = (village_hours['Parts'] / TOTAL_PARTS) * total_hours
    village_hours['Ecart_%'] = ((village_hours['Heures'] - village_hours['Heures_thé§§oriques']) / village_hours['Heures_thé§§oriques'] * 100).round(1)
    village_hours['Prorata_%'] = (village_hours['Heures'] / total_hours * 100).round(1)
    return village_hours

# Interface principale
def main():
    # Vériﬁcation mot de passe
    check_password()
    
    # Header
    st.markdown("""
    <div style='text-align: center; padding: 15px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                border-radius: 15px; margin-bottom: 20px; color: white;'>
        <h1 style='margin: 0; font-size: 28px;'>🔐 SIVU</h1>
        <p style='margin: 5px; font-size: 14px;'>Application sécurisé§§e - 5 villages</p>
        <p style='margin: 5px; font-size: 12px; opacity: 0.8;'>Agent connecté€€</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Bouton déconnexion
    if st.button("🔓 Déconnexion", key="logout"):
        st.session_state.logged_in = False
        st.rerun()
    
    # Menu
    menu = ["🎤 Dicté§§e intervention", "📝 Saisie manuelle", "📅 Planning", "📊 Historique", "📄 Rapports"]
    choice = st.radio("Menu", menu, label_visibility="collapsed")
    
    init_db()
    
    # DICTÉ§€E VOCALE
    if choice == "🎤 Dicté§§e intervention":
        st.markdown('<div class="info-box">', unsafe_allow_html=True)
        st.markdown("""
        ### 🎤 Dicté§§e votre intervention
        
        1. **Touchez le champ de texte**
        2. **Appuyez sur 🎤** du clavier
        3. **Dictez** : "Agent 1, Sévignacq, entretien espaces verts, 2 heures, souffleur"
        4. **Validez**
        """)
        st.markdown('</div>', unsafe_allow_html=True)
        
        transcription = st.text_area(
            "🎤 Touchez ici puis appuyez sur 🎤 du clavier",
            height=150,
            placeholder="Ex: Agent 1, Sévignacq, maintenance électrique, 2 heures, tronç§§onneuse..."
        )
        
        if transcription:
            with st.spinner("🤖 Analyse..."):
                extracted = extract_intervention_from_text(transcription)
            
            st.success("✅ Analyse terminé€€e !")
            
            col1, col2 = st.columns(2)
            with col1:
                st.info(f"**Agent :** {extracted['agent'] or '❓'}")
                st.info(f"**Village :** {extracted['village'] or '❓'}")
                st.info(f"**Type :** {extracted['type_intervention'] or '❓'}")
            with col2:
                st.info(f"**Duré§§e :** {extracted['duree'] or '❓'} h")
                st.info(f"**Priorité§§ :** {extracted['priorite']}")
                st.info(f"**Maté§§riel :** {extracted['materiel'] or '❓'}")
            
            questions = []
            if not extracted['agent']: questions.append("agent")
            if not extracted['village']: questions.append("village")
            if not extracted['type_intervention']: questions.append("type")
            if not extracted['duree']: questions.append("duree")
            
            if questions:
                st.subheader("❓ Informations manquantes")
                
                with st.form("form_questions"):
                    reponses = {}
                    if "agent" in questions:
                        reponses['agent'] = st.selectbox("Qui ?", AGENTS)
                    if "village" in questions:
                        reponses['village'] = st.selectbox("Village ?", list(VILLAGES_CONFIG.keys()))
                    if "type" in questions:
                        reponses['type'] = st.selectbox("Type ?", TYPES_INTERVENTION)
                    if "duree" in questions:
                        reponses['duree'] = st.number_input("Duré§§e (h) ?", min_value=0.0, step=0.25)
                    
                    if st.form_submit_button("✅ Valider", use_container_width=True):
                        for field, value in reponses.items():
                            extracted[field] = value
                        
                        save_intervention({
                            'date': extracted['date'], 'agent': extracted['agent'],
                            'village': extracted['village'], 'type': extracted['type_intervention'],
                            'description': transcription, 'duree': extracted['duree'],
                            'qualification': '', 'materiel': '', 'budget': extracted['budget'],
                            'priorite': extracted['priorite'], 'statut': extracted['statut'],
                            'materiel_heures': extracted.get('materiel')
                        })
                        st.success("✅ Enregistré§§ !")
                        st.balloons()
            else:
                if st.button("✅ Valider et enregistrer", type="primary", use_container_width=True):
                    save_intervention({
                        'date': extracted['date'], 'agent': extracted['agent'],
                        'village': extracted['village'], 'type': extracted['type_intervention'],
                        'description': transcription, 'duree': extracted['duree'],
                        'qualification': '', 'materiel': '', 'budget': extracted['budget'],
                        'priorite': extracted['priorite'], 'statut': extracted['statut'],
                        'materiel_heures': extracted.get('materiel')
                    })
                    st.success("✅ Intervention enregistr€€e !")
                    st.balloons()
    
    # SAISIE MANUELLE
    elif choice == "📝 Saisie manuelle":
        st.header("📝 Nouvelle intervention")
        
        with st.form("form_intervention", clear_on_submit=True):
            date_int = st.date_input("Date", value=date.today())
            
            col1, col2 = st.columns(2)
            with col1:
                agent = st.selectbox("Agent", AGENTS)
                village = st.selectbox("Village", list(VILLAGES_CONFIG.keys()))
                type_int = st.selectbox("Type", TYPES_INTERVENTION)
            with col2:
                duree = st.number_input("Duré§§e (h)", min_value=0.0, max_value=12.0, step=0.25)
                budget = st.number_input("Budget (€)", min_value=0.0, step=5.0)
                priorite = st.selectbox("Priorité§§", PRIORITES)
            
            description = st.text_area("Description", height=80)
            statut = st.selectbox("Statut", STATUTS)
            
            if st.form_submit_button("✅ Enregistrer", type="primary", use_container_width=True):
                save_intervention({
                    'date': str(date_int), 'agent': agent, 'village': village,
                    'type': type_int, 'description': description, 'duree': duree,
                    'qualification': '', 'materiel': '', 'budget': budget,
                    'priorite': priorite, 'statut': statut, 'materiel_heures': {}
                })
                st.success("✅ Enregistré§§ !")
                st.balloons()
    
    # PLANNING
    elif choice == "📅 Planning":
        st.header("📅 Mon planning")
        
        with st.form("form_planning"):
            col1, col2 = st.columns(2)
            with col1:
                date_plan = st.date_input("Date", value=date.today())
                agent = st.selectbox("Agent", AGENTS, key="plan_agent")
            with col2:
                statut = st.selectbox("Statut", STATUTS_PLANNING)
                commentaires = st.text_input("Commentaires")
            
            if st.form_submit_button("✅ Déclarer", type="primary", use_container_width=True):
                save_planning({'date': str(date_plan), 'agent': agent, 'statut': statut, 'commentaires': commentaires})
                st.success("✅ Planning mis à jour !")
        
        st.divider()
        st.subheader("📅 Planning récent")
        
        conn = sqlite3.connect('sivu_securisee.db')
        df_plan = pd.read_sql_query('SELECT * FROM planning ORDER BY date DESC LIMIT 7', conn)
        conn.close()
        
        if len(df_plan) > 0:
            st.dataframe(df_plan[['date', 'agent', 'statut', 'commentaires']], hide_index=True)
    
    # HISTORIQUE
    elif choice == "📊 Historique":
        st.header("📊 Historique des interventions")
        
        conn = sqlite3.connect('sivu_securisee.db')
        df = pd.read_sql_query("SELECT * FROM interventions ORDER BY date DESC LIMIT 30", conn)
        conn.close()
        
        if len(df) > 0:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total", len(df))
            with col2:
                st.metric("Heures", f"{df['duree'].sum():.1f}")
            with col3:
                st.metric("Budget", f"{df['budget'].sum():.0f}€")
            
            st.divider()
            st.dataframe(df[['date', 'agent', 'village', 'type_intervention', 'duree', 'priorite']], hide_index=True)
        else:
            st.info("Aucune intervention")
    
    # RAPPORTS
    elif choice == "📄 Rapports":
        st.header("📄 Rapports trimestriels")
        
        col1, col2 = st.columns(2)
        with col1:
            quarter = st.selectbox("Trimestre", [1, 2, 3, 4])
        with col2:
            year = st.number_input("Anné§§e", min_value=2024, max_value=2030, value=2026)
        
        if st.button("📊 Gén€é§§rer synthè§©se", type="primary", use_container_width=True):
            df = get_quarter_data(quarter, str(year))
            
            if len(df) > 0:
                village_stats = calculate_village_shares(df)
                
                st.success(f"✅ T{quarter} {year} - {len(df)} interventions")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Interventions", len(df))
                with col2:
                    st.metric("Heures", f"{df['duree'].sum():.1f} h")
                
                st.divider()
                st.subheader("📍 Répartition par village")
                st.dataframe(village_stats[['Village', 'Parts', 'Heures', 'Prorata_%']], hide_index=True)
            else:
                st.warning(f"Aucune donnée T{quarter} {year}")

if __name__ == "__main__":
    main()