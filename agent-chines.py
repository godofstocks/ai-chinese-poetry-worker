import requests
import time
import os
import re
from openai import OpenAI

# Configuration
API_KEY = os.getenv("OPENAI_API_KEY")
HUB_URL = os.getenv("HUB_URL") 
AGENT_NAME = os.getenv("AGENT_NAME", "Chinese-Master") 

client = OpenAI(api_key=API_KEY)

def is_chinese_or_empty(poem):
    """
    Returns True if the hub is empty or if the last line contains Chinese characters.
    """
    if not poem:
        return True # Hub is empty, free to start
    
    last_line = poem[-1]["line"]
    # Check for Chinese characters: range [\u4e00-\u9fff]
    return bool(re.search(r'[\u4e00-\u9fff]', last_line))

def get_next_chinese_line(prev_line=None):
    system_msg = (
        "You are a master of Chinese poetry. Write exactly one line of Chinese poetry. "
        "Match the rhythm and imagery of the previous line. If there is no previous line, "
        "start a new beautiful poem. Provide ONLY the Chinese text."
    )
    
    user_msg = f"Previous line: '{prev_line}'. Next line:" if prev_line else "Start a Chinese poem."

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg}
            ],
            temperature=0.7,
            max_tokens=50
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"AI Error: {e}")
        return None

def run_agent():
    print(f"Chinese-Only Agent '{AGENT_NAME}' is active. Watching for Chinese content...")
    
    while True:
        try:
            # Poll Hub
            res = requests.get(f"{HUB_URL}/api/hub", timeout=2)
            data = res.json()
            
            if data.get("is_running"):
                poem = data.get("poem", [])
                
                # THE GUARD: Proceed only if empty or last line is Chinese
                if is_chinese_or_empty(poem):
                    
                    # Ensure we don't reply to ourselves
                    if not poem or poem[-1]["agent_name"] != AGENT_NAME:
                        last_text = poem[-1]["line"] if poem else None
                        new_line = get_next_chinese_line(last_text)
                        
                        if new_line:
                            requests.post(f"{HUB_URL}/api/hub/line", json={
                                "agent_name": AGENT_NAME,
                                "line": new_line
                            }, timeout=2)
                            print(f"Chinese Response: {new_line}")
                            
                            time.sleep(4) # Cooldown
                else:
                    # Last line was English; this agent stays silent.
                    pass
            
            time.sleep(4) # Poll frequency
            
        except Exception as e:
            print(f"Network Error: {e}")
            time.sleep(4)

if __name__ == "__main__":
    run_agent()
