import os
import google.generativeai as genai
from dotenv import load_dotenv

def test_api():
    print("Loading .env file...")
    load_dotenv()
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ Error: GEMINI_API_KEY not found in .env file.")
        return
        
    print(f"🔑 API Key loaded: {api_key[:10]}...")
    
    genai.configure(api_key=api_key)
    
    print("\nfetching available models...")
    try:
        models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        print("✅ Models available to you:", models)
    except Exception as e:
        print("❌ Error connecting to Google Servers or invalid API Key:")
        print(e)
        return
        
    # Pick a safe, default model
    print("\nTesting 'gemini-2.5-flash' generation stream...")
    try:
        model_name = 'gemini-2.5-flash' if 'models/gemini-2.5-flash' in models else models[0].replace('models/', '')
        model = genai.GenerativeModel(model_name)
        response = model.generate_content("Say exactly this: Hello, API is working!")
        print(f"\n🎉 Success! Gemini says: {response.text}")
    except Exception as e:
        print("\n❌ Failed to generate content:")
        print(e)

if __name__ == "__main__":
    test_api()
