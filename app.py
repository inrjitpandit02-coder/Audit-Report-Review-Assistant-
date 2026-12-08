import streamlit as st
import google.generativeai as genai

# Page Setup
st.set_page_config(
    page_title="Audit Report QA Assistant",
    page_icon="⚖️",
    layout="wide"
)

# Secure Password Handler
def check_password():
    def password_entered():
        if (st.session_state["username"] == st.secrets["auth"]["username"] and
            st.session_state["password"] == st.secrets["auth"]["password"]):
            st.session_state["password_correct"] = True
            del st.session_state["password"]  
            del st.session_state["username"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        st.subheader("🔒 Auditor Portal Login")
        st.text_input("Username", key="username")
        st.text_input("Password", type="password", key="password")
        st.button("Login", on_click=password_entered)
        return False
    elif not st.session_state["password_correct"]:
        st.subheader("🔒 Auditor Portal Login")
        st.text_input("Username", key="username")
        st.text_input("Password", type="password", key="password")
        st.button("Login", on_click=password_entered)
        st.error("❌ Invalid Username or Password.")
        return False
    return True

# If login fails, stop loading the webpage
if not check_password():
    st.stop()

# Initialize AI Service
api_key_configured = False
try:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if api_key and "PASTE" not in api_key:
        genai.configure(api_key=api_key)
        # We use gemini-1.5-flash as it is the most modern, stable model
        model = genai.GenerativeModel('gemini-1.5-flash')
        api_key_configured = True
    else:
        st.error("⚠️ GEMINI_API_KEY is not configured or still contains the placeholder text! Please check your Streamlit Advanced Secrets.")
except Exception as e:
    st.error(f"Error initializing API: {e}")

# Layout of the Application
st.sidebar.title("⚙️ Quality Control Panel")
dialect = st.sidebar.selectbox(
    "Select Target Spelling Dialect",
    ["British English (UK) - (Standard for ISA)", "American English (US)"]
)

custom_dictionary = st.sidebar.text_area(
    "Custom Dictionary (Skip checks for these terms)",
    value="NPR, Rs, IFRS, NFRS, IAS, ISA, audit, misstatement",
    height=100
)

st.title("🛡️ ISA Report Reviewer & Auto-Correction Panel")
st.write("Ensure draft audit observations meet the highest standards of international reports.")

draft_input = st.text_area(
    "Paste Draft Audit Observation or Finding below:",
    height=320,
    placeholder="Paste text here to run checks..."
)

execute_btn = st.button("🚀 Analyze & Generate Correction", type="primary")

if execute_btn:
    if not api_key_configured:
        st.error("Cannot proceed: API Key is invalid or not found in Secrets.")
    elif not draft_input.strip():
        st.warning("Please paste some text first!")
    else:
        with st.spinner("Reviewing draft report content..."):
            
            prompt = f"""
            You are a highly experienced Senior Audit Quality Reviewer specializing in ISA standards.
            Analyze the following text against these 7 dimensions:

            1. SPELLING: Check for spelling using {dialect}. Flag mixed usage. Ignore words in this list: [{custom_dictionary}].
            2. GRAMMAR & PUNCTUATION: Flag double spaces, missing full stops, wrong capitalisation, missing spaces, mismatched brackets.
            3. TONE: Flag slang, contractions, first person ('I', 'we'), accusatory terms, vague words ('some', 'very'), or absolute words ('always', 'never').
            4. STRUCTURE: Flag sentences over 30 words, long paragraphs, and passive voice.
            5. CONSISTENCY: Ensure dates, currency (Rs, NPR) and abbreviation formats are consistent.
            6. AUDIT QUALITY (The 5 Cs): Identify if Condition, Criteria, Cause, Effect, and Recommendation (with owner/deadline/risk rating) are present. Highlight what is missing.
            7. NUMBERS: Check that numbers written in words match figures, and verify that basic math totals match.

            Text to evaluate:
            \"\"\"
            {draft_input}
            \"\"\"

            Format your reply exactly with these sections:
            ---1. SCORE & SUMMARY---
            Provide a score from 0-100% and a brief summary of flaws.
            
            ---2. CRITICAL FLAWS FOUND---
            Detail all violations of the 7 criteria.
            
            ---3. RECTIFIED AUDIT-READY TEXT---
            Rewrite the text cleanly to professional partner levels in {dialect}.
            """

            try:
                response = model.generate_content(prompt)
                parts = response.text.split("---")
                score_sec, flaws_sec, rectified_sec = "", "", ""

                for part in parts:
                    if "1. SCORE" in part:
                        score_sec = part.replace("1. SCORE & SUMMARY---", "").strip()
                    elif "2. CRITICAL" in part:
                        flaws_sec = part.replace("2. CRITICAL FLAWS FOUND---", "").strip()
                    elif "3. RECTIFIED" in part:
                        rectified_sec = part.replace("3. RECTIFIED AUDIT-READY TEXT---", "").strip()

                if not score_sec and not flaws_sec:
                    st.markdown(response.text)
                else:
                    tab1, tab2, tab3 = st.tabs([
                        "📊 Score & Summary",
                        "⚠️ Issues Flagged",
                        "✅ Rectified Audit-Ready Text"
                    ])
                    with tab1:
                        st.markdown(score_sec)
                    with tab2:
                        st.markdown(flaws_sec)
                    with tab3:
                        st.success("Polished audit-ready version:")
                        st.markdown(rectified_sec)
            except Exception as e:
                st.error(f"Error communicating with AI: {e}")
