from dotenv import load_dotenv
from openai import OpenAI
from schemas import TriageResult

load_dotenv()
client = OpenAI()

SYSTEM_PROMPT = """You are an IT helpdesk triage assistant.
Classify the incoming support ticket into exactly one category and priority.
Use the 'confidence' field honestly: lower it when the ticket is ambiguous,
mentions multiple unrelated issues, or lacks enough detail.
'critical' priority is reserved for issues like data loss, security
incidents, or full outages affecting many users."""

def triage_ticket(ticket: str) -> TriageResult:
    response = client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": ticket},
        ],
        response_format=TriageResult,
    )
    return response.choices[0].message.parsed