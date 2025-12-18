import os
from dotenv import load_dotenv

load_dotenv()

def get_search_pool():
    pool = []
    i = 1
    while True:
        key = os.getenv(f"SEARCH_KEY_{i}")
        cx = os.getenv(f"SEARCH_CX_{i}")
        
        if key and cx:
            pool.append({"key": key, "cx": cx})
            i += 1
        else:
            # Fallback to un-numbered
            if i == 1:
                k = os.getenv("SEARCH_KEY")
                c = os.getenv("SEARCH_CX")
                if k and c:
                    pool.append({"key": k, "cx": c})
            break
    return pool
