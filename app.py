import streamlit as st
from google import genai
from google.genai import types
from docx import Document
import io

st.set_page_config(page_title="Audit Quality Intelligence System", page_icon="⚖️", layout="wide")

# 2. AUTHENTICATION
def check_password():
    def password_entered():
        auth = st.secrets.get("auth", {})
        if st.session_state.get("username") == auth.get("username") and st.session_state.get("password") == auth.get("password"):
            st.session_state["password_correct"] = True
            st.session_state.pop("password", None)
        else:
            st.session_state["password_correct"] = False
    if st.session_state.get("password_correct", False):
        return True
    st.title("🔒 Auditor Portal Login")
    st.text_input("Username", key="username")
    st.text_input("Password", type="password", key="password")
    st.button("Login", on_click=password_entered)
    if st.session_state.get("password_correct") is False:
        st.error("Invalid username or password.")
    return False

if not check_password():
    st.stop()

# 3. GEMINI - FIXED MODEL
MODEL_NAME = "gemini-3.5-flash"  # CORRECT MODEL. Do not use gemini-3.8-flash

try:
    api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        st.error("GEMINI_API_KEY missing in Secrets.")
        st.stop()
    client = genai.Client(api_key=api_key)
except Exception as e:
    st.error(f"AI initialization error: {e}")
    st.stop()

# 4. FUNCTIONS
def extract_document(uploaded_file):
    if uploaded_file is None:
        return ""
    file_name = uploaded_file.name.lower()
    if file_name.endswith(".txt"):
        return uploaded_file.getvalue().decode("utf-8-sig", errors="replace")
    elif file_name.endswith(".docx"):
        doc = Document(io.BytesIO(uploaded_file.getvalue()))
        content = []
        for p in doc.paragraphs:
            if p.text.strip():
                content.append(p.text)
        for i, table in enumerate(doc.tables, 1):
            content.append(f"\nTABLE {i}")
            for row in table.rows:
                content.append(" | ".join([c.text.strip() for c in row.cells]))
        return "\n".join(content)
    else:
        raise ValueError("Only .docx and .txt supported.")

def generate_review(prompt):
    """Streaming version - shows output live, no buffering freeze"""
    full_text = ""
    placeholder = st.empty()
    placeholder.info("⏳ Generating live... Please wait, do not refresh.")
    stream = client.models.generate_content_stream(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2, max_output_tokens=8192)
    )
    for chunk in stream:
        if chunk.text:
            full_text += chunk.text
            placeholder.markdown(full_text)
    placeholder.empty()
    if not full_text.strip():
        raise ValueError("AI returned empty response. Try with shorter text.")
    return full_text

def display_result(result, tab_names):
    sections = result.split("### SECTION ")
    if len(sections) == len(tab_names) + 1:
        tabs = st.tabs(tab_names)
        for i, tab in enumerate(tabs):
            with tab:
                st.markdown("### " + sections[i+1].strip())
    else:
        st.markdown(result)

def download_result(result, filename):
    st.download_button("⬇️ Download Complete Review", result, file_name=filename, mime="text/markdown", use_container_width=True)

def run_analysis(prompt, session_key, filename, tab_names):
    st.info("Senior audit review in progress... Live output below")
    try:
        result = generate_review(prompt)
        st.session_state[session_key] = result
    except Exception as e:
        st.error(f"Review failed: {e}")
        st.warning("Check: 1) Model is gemini-2.5-flash 2) API key is valid 3) Try a small paragraph first")
        return
    st.success("Review completed.")
    display_result(st.session_state[session_key], tab_names)
    download_result(st.session_state[session_key], filename)

# 5. HEADER & SIDEBAR
st.title("⚖️ AUDIT QUALITY & INTELLIGENCE SYSTEM")
st.caption("Professional Audit Documentation | Nepal | IFRS / NFRS | ISA / IIA")
st.divider()
st.sidebar.title("⚙️ Quality Control Panel")
dialect = st.sidebar.selectbox("English Language", ["British English", "American English"])
entity_type = st.sidebar.selectbox("Entity Type", ["Private Limited Company","Public Limited Company","Bank and Financial Institution","Insurance Company","Hydropower Company","Manufacturing Company","Trading Company","Cooperative","NGO / INGO","Other"])
financial_year = st.sidebar.text_input("Financial Year", value="2082/83")
st.sidebar.divider()
st.sidebar.caption("AI review does not replace auditor's professional judgement.")

node1, node2, node3 = st.tabs(["📝 ML & IAR MAKER", "📚 NTA REVIEW", "🔍 ML / IAR REVIEWER"])

# NODE 1: ML & IAR MAKER - IAR = Internal Audit Report
with node1:
    st.header("📝 Management Letter & Internal Audit Report (IAR) Maker")
    st.write("Generate audit observations and Internal Audit Reports. **IAR here means Internal Audit Report.**")
    maker_type = st.radio("Select document type", ["Management Letter Observation", "Internal Audit Report (IAR)"], horizontal=True)
    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        client_name = st.text_input("Client / Company Name")
        industry = st.text_input("Industry / Business Activity", value=entity_type)
    with col2:
        audit_period = st.text_input("Audit Period", value=financial_year)
        risk_level = st.selectbox("Risk Level", ["Let AI assess the risk","High","Medium","Low"])
    observation_input = st.text_area("Enter Audit Finding / Issue / Relevant Facts", height=230, placeholder="Example: During physical verification, differences were identified...")
    supporting_facts = st.text_area("Additional Facts / Supporting Evidence (Optional)", height=120)
    st.info("Provide actual facts. AI will not invent amounts, evidence or legal sections.")
    generate_ml = st.button("🚀 Generate Audit Documentation", type="primary", use_container_width=True)

    if generate_ml:
        if not observation_input.strip():
            st.warning("Please enter an audit finding.")
        else:
            if maker_type == "Management Letter Observation":
                prompt = f"""
You are a Nepal-based Chartered Accountant senior audit partner. Prepare a professional Management Letter observation.
CONTEXT: Client: {client_name}, Entity: {entity_type}, Industry: {industry}, Year: {audit_period}, Language: {dialect}, Risk: {risk_level}
FACTS: {observation_input}
ADDITIONAL EVIDENCE: {supporting_facts}
INSTRUCTIONS: Apply relevant Nepal laws (Companies Act, Income Tax Act, VAT Act, NRB/SEBON if relevant), NFRS/IFRS, NSA/ISA, ICAN. Do not invent sections. If unsure write "Reference requires verification". Use objective language. Recommendation must be actionable.
OUTPUT:
### SECTION 1 - APPROPRIATE TOPIC
### SECTION 2 - OBSERVATION
Describe Condition with facts/amounts/dates given.
### SECTION 3 - DETAILED REFERENCE
Applicable Act/Standard, section if known, why applicable.
### SECTION 4 - RELATED RISK
Explain risk and assign rating with justification.
### SECTION 5 - RECOMMENDATION
Action, responsible person/department, timeline.
### SECTION 6 - MANAGEMENT RESPONSE
Blank template only: Management Response: Responsible Person: Target Date:
"""
                run_analysis(prompt, "ml_maker_result", "ML_Result.md", ["Topic","Observation","Detailed Reference","Related Risk","Recommendation","Management Response"])
            else:
                prompt = f"""
You are a Nepal-based Chartered Accountant senior internal audit partner. Prepare an Internal Audit Report (IAR).
IMPORTANT: IAR means Internal Audit Report, NOT Independent Auditor's Report. Do NOT give ISA 700 audit opinion, do NOT write Basis for Opinion. Internal audit reports to management/Board Audit Committee with findings and recommendations.
CONTEXT: Client: {client_name}, Entity: {entity_type}, Industry: {industry}, Period: {audit_period}, Language: {dialect}, Risk: {risk_level}
FACTS: {observation_input}
ADDITIONAL EVIDENCE: {supporting_facts}
INSTRUCTIONS: Apply IIA IPPF, Companies Act 2063 internal audit provisions, sector directives, NFRS/ISA where relevant. Do not invent sections. If unsure write "Reference requires verification". Use 5Cs: Condition, Criteria, Cause, Effect.
OUTPUT:
### SECTION 1 - REPORT HEADING AND INTRODUCTION
Title: Internal Audit Report, To/From/Date placeholders, entity and period.
### SECTION 2 - EXECUTIVE SUMMARY
### SECTION 3 - BACKGROUND, SCOPE AND OBJECTIVES
### SECTION 4 - DETAILED FINDING
Condition, Criteria, Cause, Effect with facts provided.
### SECTION 5 - RISK RATING AND RECOMMENDATION
Risk High/Medium/Low with justification, Recommendation, Owner, Timeline.
### SECTION 6 - MANAGEMENT RESPONSE AND CONCLUSION
Blank template: Management Response: Responsible Person: Target Date: + Overall conclusion.
"""
                run_analysis(prompt, "iar_maker_result", "Internal_Audit_Report_Result.md", ["Heading","Executive Summary","Scope & Objectives","Detailed Finding","Risk & Recommendation","Management Response"])

# NODE 2: NTA REVIEWER
with node2:
    st.header("📚 Notes to Accounts - Technical Reviewer")
    st.write("Upload financial statement notes in Word or TXT for strict IFRS/NFRS review. Review in small sections for speed.")
    framework = st.selectbox("Applicable Reporting Framework", ["Full NFRS (Nepal)","NFRS for SMEs (Nepal)","Full IFRS","IFRS for SMEs","Other / Specify"])
    if framework == "Other / Specify":
        framework = st.text_input("Specify Reporting Framework")
    reporting_year = st.text_input("Financial Reporting Period", value=financial_year, key="nta_year")
    nta_file = st.file_uploader("📎 Upload Notes to Accounts (DOCX / TXT)", type=["docx","txt"], key="nta_upload")
    nta_text = st.text_area("Or paste Notes to Accounts here", height=200, key="nta_paste")
    st.warning("Technical review, not just grammar. Keep document under 50,000 characters per review for fast result.")
    review_nta = st.button("🔎 Perform Strict IFRS / NFRS Review", type="primary", use_container_width=True)
    if review_nta:
        try:
            source_text = extract_document(nta_file) or nta_text
            if not source_text.strip():
                st.warning("Please upload or paste notes.")
            elif len(source_text) > 100000:
                st.error("Too long. Divide into smaller sections.")
            else:
                prompt = f"""
You are a strict IFRS/NFRS technical reviewer, Nepal statutory audit. Entity: {entity_type}, Year: {reporting_year}, Framework: {framework}, Language: {dialect}
Review recognition, measurement, presentation, policies, PPE, Intangibles, Inventory, Revenue, Leases, Financial Instruments, Receivables, Related Party, Tax, Provisions, Going Concern, Events after reporting period, Commitments, Share Capital, Cash Flow, Comparatives, Segments.
Do not invent paragraph numbers. Classify: Confirmed error / Potential non-compliance / Missing disclosure / Presentation / Editorial / Needs information.
OUTPUT:
### SECTION 1 - EXECUTIVE TECHNICAL SUMMARY
Score 0-100, counts of Critical/Major/Moderate/Minor, conclusion.
### SECTION 2 - RED FLAGS AND CRITICAL FINDINGS
For each: Note ref, original wording, issue, standard, explanation, correction, severity.
### SECTION 3 - DISCLOSURE GAP ANALYSIS
Missing disclosures with standard and why required. Do not flag irrelevant standards.
### SECTION 4 - PRESENTATION AND LANGUAGE REVIEW
Grammar, terminology, numbers, currency, dates, tables, cross-refs.
### SECTION 5 - RECOMMENDATIONS AND CORRECTIVE ACTIONS
Mandatory corrections, mandatory disclosures, presentation, information needed.
### SECTION 6 - CORRECTED NOTES TO ACCOUNTS
Rewrite affected notes professionally. Preserve amounts/facts. Use [TO BE CONFIRMED] placeholders.
### SECTION 7 - FINAL SENIOR PARTNER CONCLUSION
Ready / Minor amendments / Significant corrections / Not ready. Justify.
SOURCE DOCUMENT:
{source_text}
"""
                run_analysis(prompt, "nta_review_result", "NTA_Technical_Review.md", ["Executive Summary","Red Flags","Disclosure Gaps","Presentation & Language","Recommendations","Corrected Notes","Partner Conclusion"])
        except Exception as e:
            st.error(f"Document processing error: {e}")

# NODE 3: ML / IAR REVIEWER - IAR = Internal Audit Report
with node3:
    st.header("🔍 Management Letter / Internal Audit Report Reviewer")
    st.write("Strict senior partner review. **IAR = Internal Audit Report.**")
    review_document_type = st.selectbox("Select Document Type", ["Management Letter","Internal Audit Report (IAR)","Both ML and IAR"])
    review_framework = st.selectbox("Applicable Framework", ["Nepal Standards on Auditing (NSA) / ISA","IIA IPPF for Internal Audit","Other / Specify"])
    review_file = st.file_uploader("📎 Upload Draft ML / IAR (DOCX / TXT)", type=["docx","txt"], key="ml_iar_upload")
    review_pasted_text = st.text_area("Or paste complete draft here", height=220, key="ml_iar_paste")
    review_strictness = st.select_slider("Review Strictness", options=["Strict","Very Strict","Extremely Strict - Senior Partner Review"], value="Extremely Strict - Senior Partner Review")
    st.info("Reviewer challenges evidence and conclusions, not just English.")
    execute_review = st.button("🛡️ Execute Senior Partner Review", type="primary", use_container_width=True)
    if execute_review:
        try:
            review_source = extract_document(review_file) or review_pasted_text
            if not review_source.strip():
                st.warning("Please upload or paste document.")
            elif len(review_source) > 100000:
                st.error("Too long. Review in sections.")
            else:
                prompt = f"""
You are senior audit partner, 20+ years, Nepal. Extremely strict independent review.
Document: {review_document_type} (IAR = Internal Audit Report), Entity: {entity_type}, Year: {financial_year}, Framework: {review_framework}, Strictness: {review_strictness}, Language: {dialect}
Check: Technical accuracy, Evidence, Professional scepticism, Observation quality (Condition-Criteria-Cause-Effect-Recommendation-Owner-Timeline-Risk), For IAR: Scope, objectives, methodology, independence, reporting line, follow-up - NOT audit opinion. Consistency, Language, Legal refs (do not invent).
OUTPUT:
### SECTION 1 - SENIOR PARTNER REVIEW SCORE
Overall 0-100 and separate scores: Technical, Evidence, ISA/IIA compliance, Language, Completeness, Presentation. Explain deductions.
### SECTION 2 - CRITICAL AND MAJOR DEFICIENCIES
For each: Location, Original wording, Weakness, Why unacceptable, Standard, Risk, Correction, Severity.
### SECTION 3 - DETAILED TECHNICAL REVIEW
Missing procedures, weak refs, errors vs needs information.
### SECTION 4 - LANGUAGE AND PROFESSIONAL PRESENTATION
Specific corrections.
### SECTION 5 - RECTIFIED AUDIT-READY DOCUMENT
Rewrite complete document (ML or Internal Audit Report) professionally. Preserve facts. Mark unknowns [TO BE CONFIRMED].
### SECTION 6 - FINAL PARTNER VERDICT
Choose: APPROVED FOR FURTHER FINALISATION / APPROVED SUBJECT TO MINOR CORRECTIONS / REQUIRES MAJOR REVISION / REJECTED. Justify + checklist before issue.
SOURCE:
{review_source}
"""
                run_analysis(prompt, "ml_iar_review_result", "Senior_Partner_ML_IAR_Review.md", ["Partner Score","Critical Deficiencies","Technical Review","Language Review","Rectified Document","Final Partner Verdict"])
        except Exception as e:
            st.error(f"Document processing error: {e}")

st.divider()
st.caption("AUDIT QUALITY & INTELLIGENCE SYSTEM | Nepal | IFRS/NFRS | NSA/ISA | IIA")
st.caption("AI output must be independently verified before issuance.")
