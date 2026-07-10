import urllib.request, json
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent":"Mozilla/5.0 (research)"}
def get(url, timeout=8):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except Exception:
        return None, b""

def probe(slug):
    # returns (ats, count) or None
    s,b = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
    if s==200:
        try: return ("greenhouse", len(json.loads(b).get("jobs",[])))
        except: pass
    s,b = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    if s==200:
        try: return ("ashby", len(json.loads(b).get("jobs",[])))
        except: pass
    s,b = get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    if s==200:
        try: return ("lever", len(json.loads(b)))
        except: pass
    return None

targets = [
    ("OpenAI",["openai"]),("Anthropic",["anthropic"]),("Scale AI",["scaleai","scale"]),
    ("Perplexity",["perplexityai","perplexity"]),("Cohere",["cohere"]),("Mistral",["mistral","mistralai"]),
    ("Hugging Face",["huggingface"]),("Databricks",["databricks"]),("Notion",["notion"]),
    ("Figma",["figma"]),("Stripe",["stripe"]),("Airbnb",["airbnb"]),("Coinbase",["coinbase"]),
    ("Reddit",["reddit"]),("Discord",["discord"]),("Ramp",["ramp"]),
    ("Cursor",["anysphere","cursor"]),("ElevenLabs",["elevenlabs"]),("Glean",["glean","gleanwork"]),
    ("Harvey",["harvey","harveyai"]),("Runway",["runwayml","runway"]),("Together AI",["togetherai","together"]),
    ("Character.AI",["characterai","character"]),
]

def work(item):
    name, slugs = item
    for slug in slugs:
        r = probe(slug)
        if r: return (name, slug, r[0], r[1])
    return (name, None, None, None)

print(f"{'Company':<15}{'ATS':<12}{'slug':<14}jobs")
print("-"*50)
with ThreadPoolExecutor(max_workers=12) as ex:
    for name, slug, ats, n in ex.map(work, targets):
        if ats: print(f"{name:<15}{ats:<12}{slug:<14}{n}")
        else:   print(f"{name:<15}{'—':<12}{'—':<14}(需手动)")
