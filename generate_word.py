# pyrefly: ignore [missing-import]
from docx import Document
# pyrefly: ignore [missing-import]
from docx.shared import Pt
# pyrefly: ignore [missing-import]
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_cahier_des_charges():
    doc = Document()

    # Title
    title = doc.add_heading('Cahier des Charges : Echo AI Agent', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Sections
    sections = [
        ("1. Présentation du Projet", 
         "Echo est un agent d'intelligence artificielle conçu pour servir d'assistant exécutif autonome pour la gestion des emails. Il permet de transformer une boîte de réception encombrée en un flux de travail structuré et intelligent."),
        
        ("2. Objectifs du Système", 
         "- Automatisation : Réduire le temps passé à lire et trier les emails manuellement.\n"
         "- Intelligence : Fournir des réponses pertinentes et contextuelles grâce à des modèles de langage de pointe.\n"
         "- Simplicité : Offrir une interface moderne, fluide et intuitive."),
        
        ("3. Spécifications Fonctionnelles", 
         "3.1. Intégration Gmail\n"
         "- Connexion sécurisée via OAuth 2.0.\n"
         "- Récupération en temps réel des emails de la Boîte de Réception Principale (Primary Inbox).\n"
         "- Affichage des métadonnées (Expéditeur, Objet, Date, Contenu).\n\n"
         "3.2. Triage Automatique\n"
         "- Analyse du contenu de chaque email dès la synchronisation.\n"
         "- Catégorisation automatique en labels : Action Required, Security, Personal, Informational.\n\n"
         "3.3. Génération de Brouillons (AI Drafting)\n"
         "- Utilisation du modèle Llama 3 (via Groq) pour générer des réponses.\n"
         "- Prise en compte du ton professionnel et du contexte de l'email reçu.\n\n"
         "3.4. Interface Utilisateur (Dashboard)\n"
         "- Design Glassmorphism (effets de transparence et flou).\n"
         "- Barre latérale de navigation (Inbox, AI Drafts, Priority).\n"
         "- Liste d'emails responsive."),
        
        ("4. Spécifications Techniques", 
         "4.1. Architecture logicielle\n"
         "- Frontend : Vite.js, Vanilla JS, CSS3.\n"
         "- Backend : FastAPI (Python 3.13), Uvicorn.\n"
         "- Intelligence Artificielle : Groq API (Modèle Llama-3.3-70b-versatile).\n"
         "- Base de données : En mémoire (Stateless) avec persistance via token.json."),
        
        ("5. Sécurité et Confidentialité", 
         "- Clés API : Stockées localement dans un fichier .env.\n"
         "- OAuth : Accès limité aux permissions nécessaires.\n"
         "- Données : Traitement éphémère via API sécurisée."),
        
        ("6. Évolutions Futures", 
         "- Envoi Direct depuis l'interface.\n"
         "- Multi-Agents spécialisés.\n"
         "- Mode Sombre/Clair dynamique.\n"
         "- Filtres Avancés.")
    ]

    for sec_title, sec_content in sections:
        doc.add_heading(sec_title, level=1)
        doc.add_paragraph(sec_content)

    doc.save('Cahier_des_Charges_Echo.docx')
    print("Fichier Word généré : Cahier_des_Charges_Echo.docx")

if __name__ == "__main__":
    create_cahier_des_charges()
