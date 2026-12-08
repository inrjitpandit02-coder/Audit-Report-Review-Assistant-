import streamlit as st
from google import genai
import re

st.set_page_config(
    page_title="Audit Report QA Assistant",
    page_icon="⚖️",
    layout="wide"
)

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

if not check_password():
    st.stop()

# Initialize AI
client = None
try:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if api_key:
        client = genai.Client(api_key=api_key)
    else:
        st.error("GEMINI_API_KEY not found in Secrets.")
except Exception as e:
    st.error(f"API Error: {e}")

# Sidebar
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
    if client is None:
        st.error("Cannot proceed: API Key is invalid.")
    elif not draft_input.strip():
        st.warning("Please paste some text first!")
    else:
        with st.spinner("Reviewing draft report content... Please wait 10-20 seconds"):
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

            IMPORTANT: Format your reply exactly with these 3 headings only:
            ## 1. SCORE & SUMMARY
            Provide a score from 0-100% and a brief summary.

            ## 2. CRITICAL FLAWS FOUND
            Detail all violations of the 7 criteria point by point.

            ## 3. RECTIFIED AUDIT-READY TEXT
            Rewrite the text cleanly to professional partner levels in {dialect}. This must be a complete polished version ready to copy into your report.
            """
            try:
                response = client.models.generate_content(
                    model='gemini-3.5-flash-lite',
                    contents=prompt,
                )
                result_text = response.text
                if result_text:
                    st.session_state['result_text'] = result_text
                else:
                    st.error("Model returned empty response. Please try again.")
            except Exception as e:
                st.error(f"Error communicating with AI: {e}")

# SHOW RESULT HERE - This part was broken before
if 'result_text' in st.session_state:
    st.divider()
    st.subheader("✅ Your Review Result is Ready")
    
    full_text = st.session_state['result_text']
    
    # Split by ## 1. ## 2. ## 3.
    sections = re.split(r'##\s*\d+\.\s*', full_text)
    
    if len(sections) >= 4:
        tab1, tab2, tab3 = st.tabs([
            "📊 Score & Summary",
            "⚠️ Issues Flagged",
            "✅ Rectified Audit-Ready Text"
        ])
        with tab1:
            st.markdown(sections[1].strip())
        with tab2:
            st.markdown(sections[2].strip())
        with tab3:
            st.success("Polished audit-ready version:")
            st.markdown(sections[3].strip())
    else:
        st.markdown(full_text)
    
    st.download_button(
        label="⬇️ Download Full Result",
        data=full_text,
        file_name="audit_review_result.txt"
    )
