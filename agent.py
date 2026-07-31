from dotenv import load_dotenv
import os
import time
import uuid
from google import genai
from openai import OpenAI
import httpx

load_dotenv()

# Placeholder the LLM writes instead of a URL: code substitutes the real
# UTM link after generation, so the AI can never mangle it.
LINK_TOKEN = "{{LINK}}"

client = OpenAI(
base_url="https://openrouter.ai/api/v1",
api_key=os.environ.get("openrouter_api_key"),
)

def make_captions(platform : str, topic: str, previous_caption: str = None, revision_note: str = None) -> object:
    prompt = f" You are a social media copywriter for WSL (Worldwide Shipping & Logistics), a smart shipping platform offering instant quotes, live tracking, and online booking. Write a {platform} post about: {topic} Requirements: - Professional but engaging tone\n- 1-3 short paragraphs\n- End with a relevant call to action\n- No hashtags for LinkedIn, 3-5 hashtags for Facebook\n- Do NOT include any markdown formatting\n- End with a short call to action inviting them to learn more or get a quote, and include the placeholder {LINK_TOKEN} exactly once where the link belongs, as part of the call to action (for example: Get a quote today: {LINK_TOKEN}). Place it before the hashtags if there are any. Never write a real URL — only the literal {LINK_TOKEN} placeholder. "

    if previous_caption and revision_note:
        prompt += f"\n\nA previous caption was rejected by the marketing team. Previous caption:\n{previous_caption}\n\nRevision instruction: {revision_note}\nWrite an improved caption that follows the instruction."

    completion = client.chat.completions.create(
    model="nvidia/nemotron-3-ultra-550b-a55b:free", # You can change this to any model on OpenRouter
    messages=[
        {
        "role": "user",
        "content": prompt
    },
    ],
    )

    return completion



# print(make_captions("Linkedin","shipping").choices[0].message.content)


n8n_webhook_url = os.environ.get("n8n_webhook_url")

def post_to_n8n(job_id: str, platform: str, topic: str, caption: str, image_urls: list, campaign: str):
    payload = {
        "job_id": job_id,
        "platform": platform,
        "topic": topic,
        "caption": caption,
        "image_urls": image_urls,
        "campaign": campaign,
    }
    response = httpx.post(n8n_webhook_url, json = payload, timeout = 90.0)
    response.raise_for_status()
    return response.json()


fastapi_status_url = os.environ.get("FASTAPI_STATUS_URL")
status_api_key = os.environ.get("STATUS_API_KEY")

def poll_status(job_id: str, max_wait: float = 7500.0):
    """Poll FastAPI until a verdict lands. 404 = no row yet = still pending.

    max_wait must stay longer than the n8n approval deadline (2h), so the
    agent always outlives the workflow and sees the real terminal status.
    """
    waited = 0.0
    delay = 2.0
    while waited < max_wait:
        response = httpx.get(
            f"{fastapi_status_url}/status/{job_id}",
            headers={"X-API-Key": status_api_key},
            timeout=30.0,
        )
        if response.status_code != 404:
            response.raise_for_status()
            result = response.json()
            if result["status"] != "pending":
                return result
        print(f"still pending... next check in {delay:.0f}s")
        time.sleep(delay)
        waited += delay
        delay = min(delay * 2, 60.0)
    return {"job_id": job_id, "status": "timeout", "feedback": None}


def build_UTM(platform: str, campaign: str) -> str:
    base_url = "https://www.worldwideshippingandlogistics.com/"
    return f"{base_url}?utm_source={platform.lower()}&utm_medium=social&utm_campaign={campaign.lower()}"



MAX_ROUNDS = 3  # total approval attempts; a human starts every round, so this is a safety cap, not auto-retry


def read_multiline(prompt: str) -> str:
    """Captions span paragraphs, so read lines until an empty one."""
    print(f"{prompt} (finish with an empty line):")
    lines = []
    while True:
        line = input()
        if line == "" and lines:
            break
        if line == "":
            continue
        lines.append(line)
    return "\n".join(lines)


def main():
    campaign = "Testing_stage"
    platform = "Linkedin"
    topic = "shipping"
    image_urls = ["https://hvtemofoyvxccmnptimj.supabase.co/storage/v1/object/public/wsl_fileBucket/WSL_Advertisement_Image.jpeg"]

    caption_body = make_captions(platform, topic).choices[0].message.content

    for round_no in range(1, MAX_ROUNDS + 1):
        # New job_id every round: each attempt is its own approval job / DB row
        job_id = str(uuid.uuid4())
        # Validation: the model must place LINK_TOKEN exactly once; if it
        # omitted or duplicated it, strip strays and append one at the end.
        if caption_body.count(LINK_TOKEN) != 1:
            caption_body = caption_body.replace(LINK_TOKEN, "").rstrip() + f"\n\n{LINK_TOKEN}"
        caption = caption_body.replace(LINK_TOKEN, build_UTM(platform, campaign))
        post_to_n8n(job_id, platform, topic, caption, image_urls, campaign)
        print(f"[round {round_no}/{MAX_ROUNDS}] job {job_id} sent to n8n, polling for verdict...")

        verdict = poll_status(job_id)
        status = verdict["status"]

        if status in ("approved", "posted"):
            print(f"round {round_no}: {status}!")
            print(verdict)
            return
        if status != "rejected":
            # expired / failed / local timeout: nobody asked for a revision, so stop
            print(f"stopping: job ended with status '{status}'")
            print(verdict)
            return

        print(f"round {round_no}: rejected.")
        feedback = verdict.get("feedback")
        if feedback:
            print(f"feedback from approvers: {feedback}")
        if round_no == MAX_ROUNDS:
            print("max rounds reached, stopping.")
            return

        choice = ""
        while choice not in ("e", "p", "q"):
            choice = input("revise how? [e]dit caption manually / [p]rompt the LLM again / [q]uit: ").strip().lower()
        if choice == "q":
            print("stopped by user.")
            return
        if choice == "e":
            print("--- current caption ---")
            print(caption_body)
            print("-----------------------")
            caption_body = read_multiline(f"paste the edited caption (write {LINK_TOKEN} where the link goes, or it is appended automatically)")
        else:
            instruction = input("instruction for the LLM: ").strip()
            caption_body = make_captions(
                platform, topic,
                previous_caption=caption_body,
                revision_note=instruction or feedback or "The previous caption was rejected.",
            ).choices[0].message.content
            print("--- new caption ---")
            print(caption_body)
            print("-------------------")


if __name__ == "__main__":
    main()