import asyncio
import os
import json
from playwright.async_api import async_playwright
from dotenv import load_dotenv

from ai_agent import tailor_resume_to_html, solve_questionnaire
from external_apply import parse_and_fill_unknown_form

load_dotenv()

# Load User Data once
try:
    with open("user_profile.json", "r") as f:
        USER_PROFILE = json.load(f)
    with open("sidhant-suman.tex", "r") as f:
        BASE_LATEX = f.read()
except Exception as e:
    print(f"Warning: Missing required files for AI (sidhant-suman.tex or user_profile.json): {e}")
    USER_PROFILE, BASE_LATEX = {}, ""

load_dotenv()

async def login_naukri(page):
    email = os.getenv("NAUKRI_EMAIL")
    password = os.getenv("NAUKRI_PASSWORD")

    print("[Naukri Bot] Navigating to Naukri login page...")
    await page.goto("https://www.naukri.com/nlogin/login")

    # If already logged in
    try:
        await page.wait_for_selector(".view-profile-wrapper", timeout=5000)
        print("[Naukri Bot] Already logged in from previous session!")
        return
    except:
        pass

    print("[Naukri Bot] Clicking 'Sign in with Google'...")
    # Wait for the popup to open when clicking the Google button
    async with page.expect_popup() as popup_info:
        await page.get_by_text("Sign in with Google").click()
    google_popup = await popup_info.value

    print("[Naukri Bot] Handling Google Sign-in Popup...")
    await google_popup.wait_for_selector('input[type="email"]')
    # Fill email
    await google_popup.fill('input[type="email"]', email)
    await google_popup.click('#identifierNext')

    print("[Naukri Bot] Waiting for Google password field...")
    try:
        # Wait for the password field. Google often has a transition animation here.
        await google_popup.wait_for_selector('input[type="password"]', state="visible", timeout=10000)
        await asyncio.sleep(2) # Give it an extra moment to become interactive
        
        # Fill password
        await google_popup.fill('input[type="password"]', password)
        await google_popup.click('#passwordNext')
    except Exception as e:
        import sys
        print("\n[Naukri Bot] ⚠️ Google has blocked the automated password entry!")
        print("[Naukri Bot] Please complete the sign-in MANUALLY in the Chrome window right now.")
        print("[Naukri Bot] Once you are successfully logged in and see the Naukri dashboard...")
        
        # Windows environments sometimes pause inputs asynchronously, so we wait manually:
        # We don't want to block the event loop, so we wait for the element to appear unconditionally.
        pass

    print("[Naukri Bot] Waiting for successful login back on Naukri (or complete manually on screen)...")
    # The popup should auto-close normally, and Naukri will navigate to the dashboard
    # Wait up to 5 minutes so you have plenty of time to solve any captchas/2FA manually.
    await page.wait_for_selector(".view-profile-wrapper", timeout=300000) 
    print("[Naukri Bot] Logged in successfully!")

async def search_jobs(page, keyword: str):
    print(f"[Naukri Bot] Searching for jobs: {keyword}")
    # Naukri has different search URLs based on query structure, but we can construct the direct URL:
    formatted_keyword = keyword.replace(" ", "-")
    search_url = f"https://www.naukri.com/{formatted_keyword}-jobs"
    await page.goto(search_url)

    # Let the page load, and wait up to 30 mins (1800000ms) for elements due to possible CAPTCHAs during search
    try:
        # Check either the new layout (.srp-jobtuple-wrapper) or old layout (.list)
        await page.wait_for_selector(".srp-jobtuple-wrapper, .list, article.jobTuple", timeout=1800000)
    except:
        pass
    print(f"[Naukri Bot] Job list loaded for '{keyword}'.")

async def apply_to_jobs(page):
    print("[Naukri Bot] Extracting job listings on the current page...")
    await asyncio.sleep(5)  # Let dynamic React content render
    
    # Naukri frequently redesigns. We check multiple possible class names.
    locators = [".srp-jobtuple-wrapper", "article.jobTuple", ".jobTuple"]
    job_cards = None
    target_selector = ""
    for selector in locators:
        cards = await page.locator(selector).all()
        if cards:
            job_cards = cards
            target_selector = selector
            break
            
    if not job_cards:
        print("[Naukri Bot] No job cards found on this page. Search might have failed or zero results.")
        return

    # We will try applying to the first 5 jobs on the page
    for i, card in enumerate(job_cards[:5]):
        try:
            # We must open the job in a new tab to handle applying safely
            title_element = card.locator("a.title")
            job_title = await title_element.inner_text()
            print(f"\n[{i+1}/{len(job_cards[:5])}] Checking Job: {job_title}")

            # Clicking the title creates a new tab in Naukri
            try:
                async with page.context.expect_page(timeout=10000) as new_page_info:
                    await title_element.click()
                job_page = await new_page_info.value
            except Exception:
                print("    Failed to open job page tab.")
                continue

            await job_page.wait_for_load_state("domcontentloaded")
            await asyncio.sleep(2)
            
            # Extract JD for AI context safely
            jd_text = ""
            try:
                jd_elem = job_page.locator("section.job-desc, .srp-jobtuple-wrapper")
                if await jd_elem.first.is_visible():
                    jd_text = await jd_elem.first.inner_text()
            except:
                pass
            
            # Check which type of Apply Button it is
            apply_company_btn = job_page.locator("button", has_text="Apply on Company Site").first
            
            # Use exact match for Native Apply to prevent substring shadowing
            apply_button = job_page.locator("button:text-is('Apply'), button#apply-button").first
            
            if await apply_company_btn.is_visible():
                print("    ⏩ Job requires 'Apply on Company Site'...")
                if BASE_LATEX and USER_PROFILE:
                    print("    🧠 Booting AI to craft 100% matched ATS Resume...")
                    html_resume = tailor_resume_to_html(BASE_LATEX, jd_text[:3000])
                    
                    if html_resume:
                        resume_pdf_path = "tailored_resume.pdf"
                        # Generate the PDF blindly in a dummy tab
                        dummy_page = await page.context.new_page()
                        await dummy_page.set_content(html_resume)
                        await dummy_page.pdf(path=resume_pdf_path, format="A4", print_background=True)
                        await dummy_page.close()
                        print(f"    ✅ Successfully minted ATS matched PDF: {resume_pdf_path}")
                        
                        try:
                            # Let's open the external Workday/Greenhouse/Lever link!
                            async with page.context.expect_page(timeout=15000) as ext_page_info:
                                await apply_company_btn.click()
                            ext_page = await ext_page_info.value
                            
                            # Give control to the Universal Form Agent
                            await parse_and_fill_unknown_form(ext_page, USER_PROFILE, solve_questionnaire)
                            
                            await ext_page.close()
                        except Exception as ex:
                            print(f"    ❌ Failed to process external redirect: {ex}")
                    else:
                        print("    ❌ Failed to form HTML ATS resume.")
                else:
                    print("    ⏩ External Apply skipped: Missing LaTeX or Profile data.")
                    
            elif await apply_button.is_visible():
                await apply_button.click()
                print("    ✅ Clicked 'Apply' natively on Naukri!")
                # Wait right after clicking apply to let the confirmation modal appear
                await asyncio.sleep(4)
                
                # Handling Naukri Chat Questionnaire Popups natively
                form_fields = await job_page.locator(".chat-drawer input[type='text'], .chat-drawer select").all()
                if form_fields:
                    print("    ⚠️ Naukri Questionnaire Pop-up detected! Gemini handling it...")
                    await parse_and_fill_unknown_form(job_page, USER_PROFILE, solve_questionnaire)
                    
            else:
                print("    ℹ️ Already applied, or 'Apply' button not found.")
                
            # Close the new tab and move to the next card
            await job_page.close()
            # Adding a safe sleep to emulate human speed between jobs
            await asyncio.sleep(3)

        except Exception as e:
            print(f"Error processing job card {i+1}: {e}")
            try:
                await job_page.close()
            except:
                pass

async def run_naukri_flow():
    # Keywords provided by the user
    target_roles = [
        "senior software engineer",
        "backend engineer",
        "java full stack",
        "SDE-2"
    ]

    async with async_playwright() as p:
        # Launching persistently with stealth
        context = await p.chromium.launch_persistent_context(
            user_data_dir="./chrome_user_data",
            headless=False,
            # Playwright stealth tries to mask that this is an automated browser
            args=["--disable-blink-features=AutomationControlled"],
            slow_mo=500,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        # Use the first page created by persistent context
        page = context.pages[0] if context.pages else await context.new_page()

        try:
            await login_naukri(page)
            
            # For demonstration, we'll run the search for the first target role.
            # You can loop over all `target_roles` here.
            for role in target_roles:
                await search_jobs(page, role)
                await apply_to_jobs(page)
                # Adding a safe sleep between searches
                await asyncio.sleep(3)

        except Exception as e:
            print(f"[Naukri Bot] Error during automation: {e}")
        finally:
            print("\n[Naukri Bot] Automation finished this loop.")
            print("[Naukri Bot] I will now keep the browser open for 30 minutes as requested.")
            print("[Naukri Bot] You can manually inspect the results or close the terminal if you're done.")
            await asyncio.sleep(1800) # 30 minutes sleep
            await context.close()

if __name__ == "__main__":
    asyncio.run(run_naukri_flow())
