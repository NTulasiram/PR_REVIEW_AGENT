import os
from github import Github
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

# 1. Load the keys from your .env file
load_dotenv()

# 2. Setup the Gemini Model
# We use the 'flash' model because it is fast and free for demos
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash", 
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0
)

def get_pr_details(repo_name, pr_number):
    """
    Connects to GitHub and fetches the code changes (diff).
    """
    try:
        # Connect using your personal token
        token = os.getenv("GITHUB_TOKEN")
        if not token:
            return "❌ Error: GITHUB_TOKEN not found in .env file."

        g = Github(token)
        repo = g.get_repo(repo_name)
        pr = repo.get_pull(int(pr_number))
        
        diffs = []
        # Loop through files in the PR
        for file in pr.get_files():
            # For this demo, let's only look at Python files to keep it clean
            if file.filename.endswith(".py"):
                diffs.append(f"--- File: {file.filename} ---\n{file.patch}")
        
        if not diffs:
            return "⚠️ No .py files found in this PR to analyze."
            
        return "\n".join(diffs)

    except Exception as e:
        return f"❌ Error fetching PR: {str(e)}"

def analyze_code(diff_text, context_reason):
    """
    Sends the code and the context to Gemini for a review.
    """
    if diff_text.startswith("Error") or "No .py" in diff_text:
        return "Cannot analyze due to fetch error."

    print("🧠 Sending code to Gemini...")
    
    prompt = f"""
    You are a Senior Tech Lead reviewing a Pull Request.

    CONTEXT (Why these changes were made):
    "{context_reason}"

    CODE CHANGES:
    {diff_text}

    YOUR TASK:
    1. Does the code align with the CONTEXT? (e.g., If they said 'Fix bug', did they?)
    2. Are there Security Risks? (Look for secrets, injections)
    3. Are there Logic Errors?

    RULES:
    1. **NO NITPICKING:** Do not complain about comments, variable names (unless confusing), or minor style choices.
    2. **CONTEXT IS LAW:** If the code does exactly what the CONTEXT says, it is correct. Do not suggest "better" ways if the current way works and matches the context.
    3. **ONLY REPORT:**
    - Security Vulnerabilities (Critical)
    - Logic Bugs (Critical)
    - Direct contradictions to the CONTEXT (Major)
    4. **CONSISTENCY:** If the code is bug-free and matches the context, you MUST respond with "APPROVED". Do not invent improvements.

    ### RESPONSE FORMAT
    Start your response with either "✅ APPROVED" or "❌ REQUEST CHANGES".
    If Approved, provide a 1-sentence summary of why.
    If Request Changes, list the specific blocking issues using bullet points.
        """
    print("DEBUG: Sending request to Gemini...") # <--- Add this
    response = llm.invoke(prompt)
    print("DEBUG: Received response from Gemini")
    return response.content

def post_comment_to_github(repo_name, pr_number, comment_body):
    """
    Posts the AI's review directly to the GitHub PR comments.
    """
    try:
        g = Github(os.getenv("GITHUB_TOKEN"))
        repo = g.get_repo(repo_name)
        pr = repo.get_pull(int(pr_number))
        
        # Create the comment
        pr.create_issue_comment(comment_body)
        return True
    except Exception as e:
        return f"Error posting comment: {str(e)}"
