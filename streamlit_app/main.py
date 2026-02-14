import streamlit as st
import pandas as pd
import re
from api_wrapper import APIClient

# --- Page Config ---
st.set_page_config(
    page_title="Resume-Job Aligner",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Session State Init ---
if 'user_id' not in st.session_state:
    st.session_state['user_id'] = 1
if 'resume_id' not in st.session_state:
    st.session_state['resume_id'] = None
if 'version_id' not in st.session_state:
    st.session_state['version_id'] = None
if 'job_id' not in st.session_state:
    st.session_state['job_id'] = None
if 'resume_text' not in st.session_state:
    st.session_state['resume_text'] = ""
if 'job_text' not in st.session_state:
    st.session_state['job_text'] = ""
if 'resume_skills' not in st.session_state:
    st.session_state['resume_skills'] = []
if 'job_skills' not in st.session_state:
    st.session_state['job_skills'] = []
if 'match_result' not in st.session_state:
    st.session_state['match_result'] = None
if 'strategic_insights' not in st.session_state:
    st.session_state['strategic_insights'] = None
if 'simulation_result' not in st.session_state:
    st.session_state['simulation_result'] = None

# --- Helper Functions ---
def get_missing_skills():
    if not st.session_state['job_skills']:
        return []
    
    r_skills = {s['canonical_name'] for s in st.session_state['resume_skills']}
    # Filter only required job skills that are missing
    missing = []
    for s in st.session_state['job_skills']:
        if s['required'] and s['canonical_name'] not in r_skills:
            missing.append(s['canonical_name'])
    return missing

def get_strict_bullets(text):
    """
    Deterministic bullet segmentation matching backend spec.
    """
    if not text:
        return []
    
    lines = text.split('\n')
    bullets = []
    # Regex: Starts with -, •, *, or digit+.
    pattern = re.compile(r'^\s*(?:[-•*]|\d+\.)\s*(.*)')
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        
        match = pattern.match(stripped)
        if match:
            content = match.group(1).strip()
            # Rule: Discard if <10 characters
            if len(content) >= 10:
                bullets.append(content)
    return bullets

def get_relevant_suggestions(bullet, missing_skills):
    """
    Suggest missing skills based on keyword overlap.
    """
    if not bullet or not missing_skills:
        return []
    
    bullet_tokens = set(re.findall(r'\w+', bullet.lower()))
    suggestions = []
    
    for skill in missing_skills:
        # Tokenize skill
        skill_tokens = set(re.findall(r'\w+', skill.lower()))
        # Check for intersection
        if bullet_tokens.intersection(skill_tokens):
            suggestions.append(skill)
            
    return suggestions

def skill_badge(name, type_):
    colors = {
        "required": "#ffcccc", # Red-ish
        "optional": "#ffffcc", # Yellow-ish
        "matched": "#ccffcc",   # Green-ish
        "terminology": "#ffe0b2", # Orange-ish
        "framework": "#fff9c4",   # Yellow-ish
        "true_gap": "#ffcdd2"     # Red-ish
    }
    c = colors.get(type_, "#eeeeee")
    return f'<span style="background-color: {c}; padding: 2px 6px; border-radius: 4px; border: 1px solid #ccc; margin-right: 4px; font-size: 0.8em;">{name}</span>'

# --- Sidebar ---
with st.sidebar:
    st.title("Configuration")
    st.session_state['user_id'] = st.number_input("User ID", min_value=1, value=1)
    st.divider()
    st.markdown("### Status")
    if st.session_state['resume_id']:
        st.success(f"Resume ID: {st.session_state['resume_id']}")
        st.caption(f"Ver: {st.session_state['version_id']}")
    else:
        st.warning("No Resume Uploaded")
    
    if st.session_state['job_id']:
        st.success(f"Job ID: {st.session_state['job_id']}")
    else:
        st.warning("No Job Submitted")

# --- Main Layout ---
st.title("Deterministic Resume-Job Alignment Engine")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Upload Resume", 
    "2. Submit Job", 
    "3. Match Analysis", 
    "4. Rewrite & Optimize",
    "5. Version History"
])

# --- Tab 1: Upload Resume ---
with tab1:
    st.header("Upload Resume")
    resume_input = st.text_area(
        "Paste Resume Text", 
        height=300, 
        value=st.session_state['resume_text'],
        placeholder="Paste full resume content here..."
    )
    
    if st.button("Upload Resume", type="primary"):
        if len(resume_input) < 50:
            st.error("Text too short (min 50 chars)")
        else:
            with st.spinner("Processing..."):
                try:
                    resp = APIClient.upload_resume(st.session_state['user_id'], resume_input)
                    data = resp['data']
                    
                    st.session_state['resume_id'] = data['id']
                    st.session_state['version_id'] = data['version_id']
                    st.session_state['resume_skills'] = data['skills']
                    st.session_state['resume_text'] = resume_input # Store locally for UI logic
                    
                    st.success(f"Resume uploaded! ID: {data['id']}")
                    st.json(data['skills'], expanded=False)
                except Exception as e:
                    st.error(f"Error: {e}")

# --- Tab 2: Submit Job ---
with tab2:
    st.header("Submit Job Description")
    job_input = st.text_area(
        "Paste JD Text", 
        height=300,
        value=st.session_state['job_text'],
        placeholder="Paste job description here..."
    )
    
    if st.button("Submit Job", type="primary"):
        if len(job_input) < 50:
            st.error("Text too short (min 50 chars)")
        else:
            with st.spinner("Analyzing..."):
                try:
                    resp = APIClient.submit_job(st.session_state['user_id'], job_input)
                    data = resp['data']
                    
                    st.session_state['job_id'] = data['id']
                    st.session_state['job_skills'] = data['skills']
                    st.session_state['job_text'] = job_input
                    
                    st.success(f"Job processed! ID: {data['id']}")
                    st.json(data['skills'], expanded=False)
                except Exception as e:
                    st.error(f"Error: {e}")

# --- Tab 3: Match Analysis ---
with tab3:
    st.header("Match Analysis")
    
    can_match = st.session_state['resume_id'] and st.session_state['job_id']
    
    if st.button("Calculate Match", disabled=not can_match, type="primary"):
        with st.spinner("Matching..."):
            try:
                # 1. Deterministic Match
                resp = APIClient.match(st.session_state['resume_id'], st.session_state['job_id'])
                st.session_state['match_result'] = resp['data']
                
                # 2. Strategic Insight
                si_resp = APIClient.get_strategic_insight(st.session_state['resume_id'], st.session_state['job_id'])
                st.session_state['strategic_insights'] = si_resp['data']
                
            except Exception as e:
                st.error(f"Error: {e}")

    if st.session_state['match_result']:
        res = st.session_state['match_result']
        match = res["match_result"]
        
        # Top Row: Deterministic Stats
        st.subheader("Deterministic Scores")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Final Score", f"{match['final_score']}%")
        col2.metric("Eligibility", "PASS" if match['eligibility_pass'] else "FAIL")
        col3.metric("Required Match", f"{match['required_match_pct']}%")
        col4.metric("Exp. Alignment", f"{match['experience_alignment_pct']}%")
        
        st.divider()
        
        # Middle Row: Semantic Layer (Existing)
        if res.get('semantic_alignment_pct') is not None:
            st.subheader("Semantic Insight Layer")
            
            s_col1, s_col2 = st.columns([1, 3])
            with s_col1:
                 st.metric("Semantic Match", f"{res['semantic_alignment_pct']}%", delta=f"{float(res['semantic_alignment_pct']) - float(res['required_match_pct']):.2f}% vs Deterministic")
            
            with s_col2:
                gaps = res.get('gap_breakdown', {})
                if gaps:
                    # Flatten for display
                    gap_data = []
                    for g in gaps.get('true_gaps', []):
                        gap_data.append({"Skill": g, "Type": "True Gap"})
                    for g in gaps.get('terminology_gaps', []):
                        gap_data.append({"Skill": g, "Type": "Terminology Gap"})
                    for g in gaps.get('framework_gaps', []):
                        gap_data.append({"Skill": g, "Type": "Framework Gap"})
                    
                    if gap_data:
                         st.dataframe(pd.DataFrame(gap_data), use_container_width=True, hide_index=True)
                    else:
                         st.success("No semantic gaps detected!")
        
        st.divider()

        # --- Strategic Gap Resolution (New) ---
        if st.session_state.get('strategic_insights'):
            st.subheader("Strategic Gap Resolution")
            si = st.session_state['strategic_insights']
            if si.get('strategic_gaps'):
                si_data = []
                for sg in si['strategic_gaps']:
                    si_data.append({
                        "Skill": sg['skill'],
                        "Gap Type": sg['gap_type'].replace("_", " ").title(),
                        "Risk": sg['risk_level'].upper(),
                        "Confidence": sg['confidence'],
                        "Action": sg['recommended_action'],
                        "Section": sg['suggested_section'].title()
                    })
                
                # Apply color styling based on risk
                def highlight_risk(val):
                    color = ''
                    if val == 'HIGH':
                        color = 'color: #d32f2f; font-weight: bold;'
                    elif val == 'MEDIUM':
                        color = 'color: #f57c00;'
                    elif val == 'LOW':
                        color = 'color: #388e3c;'
                    return color

                df_si = pd.DataFrame(si_data)
                st.dataframe(df_si.style.map(highlight_risk, subset=['Risk']), use_container_width=True, hide_index=True)
            else:
                st.info("No strategic gaps to resolve (perfect match or no required skills).")
            st.divider()

        st.subheader("Missing Required Skills (Deterministic View)")
        missing = get_missing_skills()
        if missing:
            for skill in missing:
                st.markdown(skill_badge(skill, "required"), unsafe_allow_html=True)
        else:
            st.success("All required skills found!")

# --- Tab 4: Rewrite & Optimize ---
with tab4:
    st.header("Rewrite & Optimize")
    
    if not st.session_state['resume_text']:
        st.info("Please upload a resume first.")
    elif not st.session_state['job_id']:
        st.info("Please submit a job description first.")
    else:
        # --- Governance Dashboard ---
        st.subheader("Governance Dashboard")
        
        # 1. Dashboard Metrics
        si_data = []
        if st.session_state.get('strategic_insights'):
            si = st.session_state['strategic_insights']
            if si.get('strategic_gaps'):
                for sg in si['strategic_gaps']:
                    si_data.append(sg)
        
        # Count risk levels
        risk_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for item in si_data:
            r = item['risk_level'].upper()
            if r in risk_counts:
                risk_counts[r] += 1
        
        g_col1, g_col2, g_col3 = st.columns(3)
        g_col1.metric("Blocked (High Risk)", risk_counts['HIGH'], delta_color="inverse")
        g_col2.metric("Conditional (Med Risk)", risk_counts['MEDIUM'], delta_color="off")
        g_col3.metric("Safe (Low Risk)", risk_counts['LOW'], delta_color="normal")
        
        # 2. Risk Filter
        risk_filter = st.radio("Risk Filter:", ["Show All", "Safe Only (Low)", "Conditional (Medium)", "Blocked (High)"], horizontal=True)
        
        filtered_skills = []
        if risk_filter == "Show All":
            filtered_skills = [s['skill'] for s in si_data]
        elif risk_filter == "Safe Only (Low)":
            filtered_skills = [s['skill'] for s in si_data if s['risk_level'] == 'low']
        elif risk_filter == "Conditional (Medium)":
            filtered_skills = [s['skill'] for s in si_data if s['risk_level'] == 'medium']
        elif risk_filter == "Blocked (High)":
            filtered_skills = [s['skill'] for s in si_data if s['risk_level'] == 'high']

        st.divider()

        # --- Rewrite Controls ---
        st.subheader("Bullet Optimizer")
        
        # 1. Deterministic Segmentation
        bullets = get_strict_bullets(st.session_state['resume_text'])
        
        if not bullets:
            st.warning("No rewriteable bullets detected.")
        else:
            selected_bullet = st.selectbox("Select Bullet to Rewrite", bullets)
            
            # Guard: Bullet length
            rewrite_disabled = len(selected_bullet) < 20
            if rewrite_disabled:
                st.warning("Bullet too short to rewrite effectively (min 20 chars).")

            # 2. Intelligent Skill Injection
            # Map skills to risk for UI logic
            skill_to_risk = {s['skill']: s['risk_level'] for s in si_data}
            
            # Show available skills based on filter
            if not filtered_skills:
                st.info("No missing skills match the current risk filter.")
                
            selected_to_inject = st.multiselect(
                "Select Skills to Inject", 
                filtered_skills,
                max_selections=2,
                disabled=rewrite_disabled
            )
            
            # 3. Governance Checks
            governance_pass = True
            if selected_to_inject:
                high_risks = [s for s in selected_to_inject if skill_to_risk.get(s) == 'high']
                med_risks = [s for s in selected_to_inject if skill_to_risk.get(s) == 'medium']
                
                if high_risks:
                    st.error(f"⛔ **High Risk Detected**: {', '.join(high_risks)}")
                    st.markdown("True gaps cannot be auto-injected without explicit confirmation of experience.")
                    confirm_high = st.checkbox(f"I confirm I possess genuine experience in {', '.join(high_risks)} and assume full responsibility.", key="chk_high")
                    if not confirm_high:
                        governance_pass = False
                
                if med_risks:
                    st.warning(f"⚠ **Conditional Risk**: {', '.join(med_risks)}")
                    st.markdown("Ensure you are familiar with these specific frameworks.")
                    confirm_med = st.checkbox("I confirm I have used these frameworks.", key="chk_med")
                    if not confirm_med:
                        governance_pass = False

            # 4. Generate Draft
            if st.button("Generate Rewrite Draft", disabled=rewrite_disabled or not selected_to_inject or not governance_pass):
                 with st.spinner("Consulting LLM..."):
                    try:
                        resp = APIClient.rewrite(
                            st.session_state['resume_id'],
                            st.session_state['version_id'],
                            selected_bullet,
                            selected_to_inject
                        )
                        st.session_state['draft_response'] = resp['data']
                        
                        # Trigger Simulation immediately after draft gen
                        sim_resp = APIClient.simulate_rewrite(
                            st.session_state['resume_id'], 
                            st.session_state['job_id'], 
                            selected_to_inject
                        )
                        st.session_state['simulation_result'] = sim_resp['data']
                        
                    except Exception as e:
                        st.error(f"Error: {e}")

            # --- Preview & Simulation Panel ---
            if 'draft_response' in st.session_state:
                draft = st.session_state['draft_response']
                sim = st.session_state.get('simulation_result')
                
                st.markdown("---")
                st.markdown("### Optimization Impact")
                
                if sim:
                    # Simulation Metrics
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Final Score Delta", f"{sim['score_delta']:.2f}", f"{sim['original_score']} → {sim['simulated_score']}")
                    m2.metric("Req Match Delta", f"{sim['req_match_delta']:.2f}%", f"{sim['original_req_match']}% → {sim['simulated_req_match']}%")
                    m3.caption("Simulation assumes successful skill injection.")
                
                st.markdown("### Rewrite Preview")
                c_left, c_right = st.columns(2)
                
                with c_left:
                    st.markdown("**Original Bullet**")
                    st.info(draft['original_bullet'])
                    st.markdown(f"**Target Skills:** {', '.join(selected_to_inject)}")
                
                with c_right:
                    st.markdown("**Rewritten Bullet**")
                    st.success(draft['rewritten_bullet'])
                    st.caption("Review for tone and accuracy.")
                
                b_col1, b_col2 = st.columns([1, 4])
                with b_col1:
                    if st.button("Discard Draft"):
                        del st.session_state['draft_response']
                        if 'simulation_result' in st.session_state:
                            del st.session_state['simulation_result']
                        st.rerun()
                
                with b_col2:
                    if st.button("Approve Version", type="primary"):
                        with st.spinner("Approving & Refetching..."):
                            try:
                                # 1. Backend Approve
                                app_resp = APIClient.approve(
                                    st.session_state['resume_id'],
                                    draft['draft_version_id']
                                )
                                
                                # 2. Update Local State (Deterministic Sync)
                                new_version_id = app_resp['data']['version_id']
                                st.session_state['version_id'] = new_version_id
                                
                                # Simulating "Refetch"
                                st.session_state['resume_text'] = st.session_state['resume_text'].replace(
                                    draft['original_bullet'],
                                    draft['rewritten_bullet'],
                                    1
                                )
                                
                                st.success(f"Version {new_version_id} activated! Resume updated.")
                                del st.session_state['draft_response']
                                if 'simulation_result' in st.session_state:
                                    del st.session_state['simulation_result']
                                st.rerun()
                                
                            except Exception as e:
                                st.error(f"Error: {e}")

# --- Tab 5: History ---
with tab5:
    st.header("Version History")
    if st.session_state['resume_id']:
        if st.button("Refresh History"):
            try:
                resp = APIClient.get_history(st.session_state['resume_id'])
                st.session_state['history_data'] = resp['data']
            except Exception as e:
                st.error(f"Error: {e}")
        
        if 'history_data' in st.session_state:
            df = pd.DataFrame(st.session_state['history_data'])
            st.dataframe(df)
    else:
        st.info("No resume loaded.")
