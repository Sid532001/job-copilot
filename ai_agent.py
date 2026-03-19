import os
import json
import urllib.request
import re

def query_ollama(prompt: str) -> str:
    """Sends a standardized prompt to the local Ollama instance running DeepSeek."""
    url = "http://localhost:11434/api/generate"
    data = json.dumps({
        "model": "deepseek-r1:8b",
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2
        }
    }).encode('utf-8')
    
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            result = json.loads(response.read().decode('utf-8'))
            text = result.get("response", "")
            
            # DeepSeek generates <think> blocks. We MUST strip them out so they don't corrupt HTML/JSON
            text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
            return text.strip()
    except Exception as e:
        print("[AI Agent] Ollama Connection Error:", e)
        print("[AI Agent] Please ensure Ollama is running (`ollama serve`) and the model is downloaded (`ollama run deepseek-r1:8b`).")
        raise e

def tailor_resume_to_html(base_latex: str, job_description: str) -> str:
    """Takes the user's base LaTeX resume and rewrites it into clean ATS-friendly HTML based on the JD."""
    prompt = f"""
    You are an expert technical recruiter and ATS optimization algorithm.
    I have my resume in LaTeX format and a Job Description I want to apply to.
    Your goal is to modify my resume to MAXIMIZE the ATS score against this job description, and output the final resume purely as a beautiful, minimalist, ATS-friendly HTML document.
    
    RULES:
    1. Only subtly modify the EXPERIENCES and SKILLS sections to highlight the exact keywords from the Job Description. Do NOT invent fake companies or fake degrees.
    2. Ensure the output is strictly purely valid HTML+CSS. No markdown code blocks, just raw HTML text.
    3. Make it look highly professional like a classic PDF engineering resume (black text, white background, clear headings, bullet points).
    
    JOB DESCRIPTION:
    {job_description}
    
    MY BASE RESUME (LaTeX):
    {base_latex}
    """
    
    print("[AI Agent] Analyzing Job Description and crafting HTML ATS resume via Local DeepSeek...")
    try:
        response_text = query_ollama(prompt)
        output = response_text.replace("```html", "").replace("```", "").strip()
        return output
    except Exception as e:
        print("[AI Agent] LLM Error:", e)
        return ""

def solve_questionnaire(questions: list, user_profile: dict, page_url: str = "") -> dict:
    """Uses LLM to answer any random popup questions (Current salary, location, etc.)."""
    prompt = f"""
    I am an automated job applicant. A job application form asked me the following questions:
    {json.dumps(questions, indent=2)}
    
    The URL of the company I am applying to is: {page_url}
    
    Here is my personal profile data and STRICT INSTRUCTIONS:
    {json.dumps(user_profile, indent=2)}
    
    Provide the best answer for each question based on my profile.
    PAY SPECIAL ATTENTION to my instructions regarding Expected Salary for FAANG/Tier-1 (35 LPA base) versus other companies (22-25 LPA base). Use the page URL to figure out the tier.
    If they ask about relocation to specific cities (Hyderabad, Bangalore), affirm it based on my preferred_locations.
    
    Return the response as purely JSON mapping the exact question string to the answer string. No markdown format.
    Output ONLY valid JSON.
    """
    print("[AI Agent] Solving form questions dynamically via Local DeepSeek...")
    try:
        response_text = query_ollama(prompt)
        output = response_text.replace("```json", "").replace("```", "").strip()
        
        try:
            return json.loads(output)
        except Exception as json_e:
            print("[AI Agent ⚠️] Error parsing JSON from Local LLM:", json_e)
            print("[AI Agent ⚠️ RAW OUTPUT]:\n", output)
            return {}
            
    except Exception as e:
        print("[AI Agent] LLM Error:", e)
        return {}
