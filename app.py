import streamlit as st
import agent_logic as agent

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Agentic Code Reviewer", page_icon="🤖")

st.title("🤖 AI Pull Request Sentinel")
st.markdown("Paste a GitHub PR link below. I will fetch the code, reason about it, and post a review.")

# --- SIDEBAR ---
with st.sidebar:
    st.info("Ensure your .env file has valid GOOGLE_API_KEY and GITHUB_TOKEN.")

# --- INPUTS ---
st.subheader("1. Pull Request Details")

# New: Single Input for URL
pr_url = st.text_input("GitHub PR Link", placeholder="https://github.com/owner/repo/pull/123")

context = st.text_area("2. Context (Why was this change made?)", 
                       placeholder="ex: I updated the database connection to fix a timeout bug.",
                       height=100)

# --- HELPER: URL PARSER ---
def parse_github_url(url):
    """Extracts repo_name and pr_number from a standard GitHub URL."""
    try:
        # Remove trailing slash if present
        if url.endswith("/"):
            url = url[:-1]
            
        parts = url.split("/")
        # Standard URL: https://github.com/owner/repo/pull/123
        # parts[-1] = 123 (number)
        # parts[-2] = pull (ignore)
        # parts[-3] = repo
        # parts[-4] = owner
        
        pr_number = parts[-1]
        repo_name = f"{parts[-4]}/{parts[-3]}"
        
        return repo_name, pr_number
    except Exception:
        return None, None

# --- EXECUTION ---
if st.button("🚀 Analyze Pull Request", type="primary"):
    if not pr_url:
        st.error("Please paste a PR Link.")
    else:
        # Parse the URL
        repo_name, pr_number = parse_github_url(pr_url)
        
        if not repo_name or not pr_number:
            st.error("Invalid GitHub URL format. Please check the link.")
        else:
            st.info(f"Detected: Repo **{repo_name}** | PR **#{pr_number}**")
            
            with st.spinner("Fetching code from GitHub and asking Gemini..."):
                # 1. Fetch the code
                diff_text = agent.get_pr_details(repo_name, pr_number)
                print("im here 1")
                if diff_text.startswith("Error") or "No .py" in diff_text:
                    print("DEBUG: Skipping LLM call due to error in diff.")
                    print("error found")
                    st.error(diff_text)
                else:
                    # 2. Analyze the code
                    print("sending to agent")
                    review_result = agent.analyze_code(diff_text, context)
                    print("came back from agent")
                    
                    # Save result to session
                    st.session_state['review_result'] = review_result
                    st.session_state['repo_name'] = repo_name
                    st.session_state['pr_number'] = pr_number
                    
                    st.success("Analysis Complete!")

# --- DISPLAY & PUBLISH ---
if 'review_result' in st.session_state:
    st.divider()
    st.subheader("3. AI Review Report")
    
    st.markdown(st.session_state['review_result'])
    
    st.divider()
    
    if st.button("📢 Publish Review to GitHub"):
        with st.spinner("Posting comment..."):
            success = agent.post_comment_to_github(
                st.session_state['repo_name'],
                st.session_state['pr_number'],
                f"**🤖 AI Review Sentinel:**\n\n{st.session_state['review_result']}"
            )
            
            if success == True:
                st.balloons()
                st.success("Comment posted to GitHub successfully!")
            else:
                st.error(f"Failed to post: {success}")
