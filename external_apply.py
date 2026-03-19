from playwright.async_api import Page
import asyncio
import os
import re

async def parse_and_fill_unknown_form(page: Page, user_profile: dict, solve_questionnaire_func, depth=0):
    """An agentic function that extracts all form inputs, sends them to Gemini for context, and fills them."""
    if depth > 1: return # Prevent infinite loop
    
    print(f"\n[Agentic Bot 🔬] DIAGNOSTIC: Processing unknown external career page")
    print(f"[Agentic Bot 🔬] URL: {page.url}")
    print(f"[Agentic Bot 🔬] Waiting for DOM to settle...")
    await page.wait_for_load_state("domcontentloaded")
    await asyncio.sleep(4)
    
    # 1. Agentic Discovery: Many external pages (Lever/Greenhouse) hide the form behind an initial "Apply" button
    print("[Agentic Bot 🔬] Scanning for introductory 'Apply' routing buttons...")
    try:
        # Avoid strict mode violation and Javascript RegExp `(?i)` errors by using a compiled Python pattern dynamically!
        pattern = re.compile(r'^(apply for this job|apply now|apply)$', re.IGNORECASE)
        initial_apply_btns = await page.get_by_text(pattern, exact=True).all()
        
        for btn in initial_apply_btns:
            if await btn.is_visible():
                print(f"[Agentic Bot 🔬] Found an intro 'Apply' button! HTML: {await btn.evaluate('el => el.outerHTML[:100]')}...")
                await btn.click(force=True)
                print("[Agentic Bot 🔬] Clicked it! Waiting 4s for form to expand/render...")
                await asyncio.sleep(4)
                break
    except Exception as e:
        print(f"[Agentic Bot ⚠️] Error scanning or clicking generic Apply buttons: {e}")

    # 2. Upload ATS Resume automatically if there's a file input
    print("[Agentic Bot 🔬] Scanning for File Upload DOM inputs (input[type='file'])...")
    file_inputs = await page.locator("input[type='file']").all()
    if file_inputs:
        print(f"[Agentic Bot 🔬] Found {len(file_inputs)} file inputs.")
        if os.path.exists("tailored_resume.pdf"):
            for f_input in file_inputs:
                try:
                    await f_input.set_input_files("tailored_resume.pdf")
                    print("[Agentic Bot 🔬] ✅ Successfully injected 'tailored_resume.pdf' into file input!")
                except Exception as e:
                    print(f"[Agentic Bot ⚠️] Failed to inject file: {e}")
        else:
            print("[Agentic Bot ⚠️] tailored_resume.pdf does not exist on disk!")
    else:
        print("[Agentic Bot 🔬] No file inputs found on this screen.")

    # 3. Extract visible inputs (finding elements like text inputs, textareas, selects)
    print("[Agentic Bot 🔬] Scanning for text inputs, textareas, and select dropdowns...")
    visible_inputs = await page.locator("input:visible, textarea:visible, select:visible").all()
    if not visible_inputs:
        print("[Agentic Bot ⚠️] DIAGNOSTIC FAULT: No visible text forms found to fill. The form might be inside an iframe, requires explicit manual login (Workday), or was not triggered correctly.")
        await asyncio.sleep(10) # Wait for human intervention if Workday requires account creation
        return

    # Extracting their associated labels or placeholders
    field_metadata = []
    element_map = {}
    
    for i, elem in enumerate(visible_inputs):
        tag_name = await elem.evaluate("el => el.tagName.toLowerCase()")
        input_type = await elem.get_attribute("type") or tag_name
        
        # We skip hidden, submit, checkbox for now (checkboxes need custom radio logic)
        if input_type in ['hidden', 'submit', 'button', 'radio', 'checkbox', 'file']:
            continue
            
        label = await elem.evaluate("""el => {
            const id = el.id;
            if (id) {
                const labelElem = document.querySelector(`label[for='${id}']`);
                if (labelElem) return labelElem.innerText;
            }
            return el.placeholder || el.name || 'Unknown Field';
        }""")
        
        field_id = f"field_{i}"
        field_metadata.append(f"{field_id}: {label.strip()} (Type: {input_type})")
        element_map[field_id] = elem

    # 4. Ask Gemini to map fields
    print(f"\n[Agentic Bot 🧠] Extracted {len(field_metadata)} form fields.")
    print(f"[Agentic Bot 🧠] FIELD PAYLOAD TO GEMINI:")
    for fm in field_metadata:
        print(f"   -> {fm}")
        
    print(f"[Agentic Bot 🧠] Executing LLM request...")
    answers = solve_questionnaire_func(field_metadata, user_profile, page.url)
    print(f"[Agentic Bot 🧠] RAW JSON RESPONSE FROM GEMINI:")
    print(answers)
    
    # 5. Fill them dynamically
    print("\n[Agentic Bot 🔬] Starting DOM Injection...")
    for field_id, elem in element_map.items():
        if field_id in answers:
            # Type the answer like a human
            try:
                answer = str(answers[field_id])
                print(f"[Agentic Bot 🔬] Injecting [{field_id}] -> {answer[:50]}...")
                
                tag_name = await elem.evaluate("el => el.tagName.toLowerCase()")
                if tag_name == "select":
                    # For generic select, typing into it heavily relies on fuzzy matching native to the browser
                    await elem.type(answer, delay=100)
                    await elem.press("Enter")
                else:
                    await elem.fill(answer)
                print(f"   ✅ DOM Fill Success")
            except Exception as e:
                print(f"   ❌ DOM Fill Failed for {field_id}: {e}")
        else:
            print(f"[Agentic Bot 🔬] ⚠️ Gemini omitted mapping for {field_id}")
                
    print("\n[Agentic Bot 🔬] All LLM mappings completed.")
    
    # 6. Ultimate Submission Phase: Search for the final "Submit Application" button
    print("[Agentic Bot 🔬] Scanning for final Submit Button...")
    try:
        submit_pattern = re.compile(r'^(submit application|submit)$', re.IGNORECASE)
        submit_btn = page.get_by_text(submit_pattern, exact=True).first
        
        if await submit_btn.is_visible():
            print("[Agentic Bot 🔬] ✅ Found Submit button! Auto-Clicking... 🚀")
            await submit_btn.click(force=True)
            await asyncio.sleep(5) # Allow network to complete
        else:
            print("[Agentic Bot ⚠️] No valid 'Submit Application' button was visibly found on the DOM.")
    except Exception as e:
        print(f"[Agentic Bot ⚠️] Error trying to click Submit: {e}")

    print("[Agentic Bot 🔬] Execution loop ended. Review the final state gracefully. Closing tab in 10s...")
    await asyncio.sleep(10)
