# Job Copilot: Agentic AI Auto-Applicator 🚀

An advanced, fully autonomous Job Application Bot that doesn't just click buttons—it mathematically reasons its way through complex application forms using a localized DeepSeek AI to tailor your resume and answer recruiter chatbots on the fly. 

## ✨ True Agentic Features

1. **Ollama DeepSeek Local Reasoning:** Instead of relying on expensive, rate-limited cloud LLMs, the brain runs entirely locally via `deepseek-r1:8b`. It actively strips its internal `<think>` blocks out to cleanly manipulate DOM JSON mappings without formatting errors.
2. **On-the-Fly ATS Resume Forging:** Don't have `pdflatex` installed? No problem. The internal agent pulls your raw `sidhant-suman.tex` file, analyzes the specific Job Description via DeepSeek, and transpiles it into an ATS-scorching HTML layout which Playwright instantly mints into a native PDF.
3. **Naukri Chatbot Navigator:** If a native application throws up a dynamic Chat Questionnaire asking for "Current Salary" or "Notice Period", the AI cross-references your JSON constraints and types the optimal answer mathematically.
4. **The Universal External Form Agent:** When a platform kicks you to Lever, Greenhouse, or Workday, Playwright jumps the boundary, hunts for the "Apply Now" buttons, injects the tailored PDF into the `<input type="file">`, dynamically fills every visible textbox based on your `user_profile.json`, and clicks the final `Submit Application` button automatically.
5. **Persistent Anti-Detection Session:** Fully evades Google's bot-detection algorithms on the login page by storing your cookies in a hidden `./chrome_user_data` profile. 

---

## 🛠️ Prerequisites

* **Python 3.9+**
* [Ollama](https://ollama.com/) (Running locally)

## 📦 Setup Instructions

1. **Clone the Repository:**
```bash
git clone https://github.com/Sid532001/job-copilot.git
cd job-copilot
```

2. **Install the Python Architecture:**
```bash
pip install -r requirements.txt
python -m playwright install chromium
```

3. **Spin up your Local AI Brain:**
Open a separate terminal window and load the model directly into RAM. Leave this running in the background!
```bash
ollama run deepseek-r1:8b
```

4. **Add Your Private Credentials:**
Create a `.env` file in the root folder. (Don't worry, `.gitignore` protects it from being pushed to GitHub).
```env
NAUKRI_EMAIL=your_email@gmail.com
NAUKRI_PASSWORD=your_secure_password
```

5. **Provide your Context Map:**
Open `user_profile.json` and adjust the explicit instructions (like mapping 35+ LPA for FAANG companies, and your actual links/experience) to reflect your actual profile. Modify `sidhant-suman.tex` to inject your base resume experience.

## 🚀 Execution

Fire up the Copilot:
```bash
python main.py
```
> **First Run Note:** If the Google OAuth Login screen blocks Playwright internally, simply click on the window, manually type your password securely, and let the 2FA pass. Playwright will snapshot your login cookies into `chrome_user_data` and you will **never** have to log in again!

Watch the CLI terminal—it will output Matrix-style Diagnostic Logs showing exactly what DeepSeek is deciding and what DOM elements Playwright is currently injecting. Sit back and watch it apply to 20+ jobs in a single loop!
