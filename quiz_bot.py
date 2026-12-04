import os
import sys
import json
import random
import datetime
import requests

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_IDS = [c.strip() for c in os.environ.get("TELEGRAM_CHAT_ID", "@barcatimes1,@fcbarcelonachatgroup").split(",") if c.strip()]
GROQ_KEY = os.environ["GROQ_API_KEY"]
MODEL = "openai/gpt-oss-120b"

TOPICS = [
    "Lionel Messi at Barcelona", "Barcelona Champions League finals",
    "La Masia graduates", "El Clasico history", "Camp Nou and stadium history",
    "Barcelona legendary managers", "Johan Cruyff era and Dream Team",
    "Pep Guardiola's Barcelona (2008-2012)", "Xavi and Iniesta",
    "Barcelona all-time top scorers", "Barcelona transfer records",
    "Barcelona La Liga titles", "Copa del Rey history",
    "Barcelona goalkeepers", "Barcelona defenders through history",
    "Ronaldinho at Barcelona", "The 2009 sextuple season",
    "The 2015 treble season", "Luis Suarez, Messi and Neymar (MSN)",
    "Barcelona club founding and history", "Barcelona club presidents",
    "Barcelona women's team", "Barcelona in the Club World Cup",
    "Barcelona's famous comebacks", "Barcelona kit and club badge history",
    "Barcelona and the Spanish Super Cup", "Barcelona players who won the Ballon d'Or",
    "Barcelona current squad", "Barcelona youth stars like Lamine Yamal and Pedri",
    "Barcelona UEFA Super Cup and Cup Winners' Cup",
]
DIFFICULTY = ["easy", "medium", "hard"]


def generate_question(topic, difficulty, today):
    prompt = (
        f"Write ONE multiple-choice trivia question about FC Barcelona.\n"
        f"Topic: {topic}\nDifficulty: {difficulty}\nSeed date: {today}\n\n"
        "Rules:\n"
        "- Only use well-known facts you are very sure about.\n"
        "- Exactly 4 options, only one correct.\n"
        "- Question under 250 characters, each option under 90 characters.\n"
        "- Explanation under 180 characters.\n"
        'Reply ONLY with JSON: {"question": "...", "options": ["a","b","c","d"], '
        '"correct_index": 0, "explanation": "..."}'
    )
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_KEY}"},
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.9,
            "response_format": {"type": "json_object"},
        },
        timeout=60,
    )
    if not r.ok:
        print("Groq error:", r.status_code, r.text[:300])
    r.raise_for_status()
    data = json.loads(r.json()["choices"][0]["message"]["content"])
    opts = data["options"]
    ci = int(data["correct_index"])
    assert len(opts) == 4 and 0 <= ci < 4
    assert len(data["question"]) <= 300 and all(len(o) <= 100 for o in opts)
    return data["question"], opts, ci, data.get("explanation", "")[:200]


def main():
    today = datetime.date.today()
    n = today.toordinal()
    topic = TOPICS[n % len(TOPICS)]
    difficulty = DIFFICULTY[(n // len(TOPICS)) % 3]

    result = None
    for attempt in range(3):
        try:
            result = generate_question(topic, difficulty, today.isoformat())
            break
        except Exception as e:
            print(f"Attempt {attempt + 1} failed: {e}")
    if not result:
        sys.exit("Could not generate a question")

    question, options, ci, explanation = result
    correct_text = options[ci]
    random.shuffle(options)
    ci = options.index(correct_text)

    for chat_id in CHAT_IDS:
        resp = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendPoll",
            json={
                "chat_id": chat_id,
                "question": f"🔵🔴 Barca Quiz: {question}"[:300],
                "options": options,
                "type": "quiz",
                "correct_option_id": ci,
                "explanation": explanation,
                "is_anonymous": True,
            },
            timeout=30,
        )
        print(chat_id, resp.status_code, resp.text[:200])


if __name__ == "__main__":
    main()
