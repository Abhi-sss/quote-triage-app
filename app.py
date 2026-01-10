from flask import Flask, render_template, request, jsonify
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
import json
import os

load_dotenv()

app = Flask(__name__)
client = OpenAI()

TICKETS = []
NEXT_ID = 1

REQUIRED_FIELDS = [
    "customer_name",
    "customer_email",
    "product",
    "quantity",
    "delivery_location",
    "delivery_timeline",
    "budget",
]

TICKET_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "customer_name": {"type": "string"},
        "customer_email": {"type": "string"},
        "product": {"type": "string"},
        "quantity": {"type": "string"},
        "delivery_location": {"type": "string"},
        "delivery_timeline": {"type": "string"},
        "budget": {"type": "string"},
    },
    "required": REQUIRED_FIELDS,
}


def extract_with_openai(raw_email: str) -> dict:
    prompt = f"""
Extract quote-related details from the email below.

Return ONLY valid JSON with keys:
customer_name, customer_email, product, quantity, delivery_location, delivery_timeline, budget

Rules:
- If a value is not present, return an empty string "".
- Do NOT hallucinate. Only extract what is explicitly stated.
- Put laptop model + important specs into "product".
- Quantity should be numeric as string.
- Preserve currency in budget.
- delivery_location may be multi-line but returned as one string.

Email:
---
{raw_email}
---
""".strip()

    response = client.responses.create(
        model="gpt-4o-mini",
        input=prompt,
        temperature=0,
        text={
            "format": {
                "type": "json_schema",
                "name": "quote_request_ticket",
                "schema": TICKET_SCHEMA,
                "strict": True,
            }
        },
    )

    return json.loads(response.output_text)


def compute_missing_list(fields: dict) -> list[str]:
    return [f for f in REQUIRED_FIELDS if not str(fields.get(f, "")).strip()]


def generate_followup_message(extracted: dict, missing_fields: list[str]) -> str:
    prompt = f"""
Write a short, polite follow-up email to the customer asking ONLY for the missing details listed below.
Do NOT ask for anything else.
Do NOT repeat any details we already have.

Known details (do not repeat):
- customer_name: {extracted.get("customer_name","")}
- customer_email: {extracted.get("customer_email","")}
- product: {extracted.get("product","")}
- quantity: {extracted.get("quantity","")}
- delivery_location: {extracted.get("delivery_location","")}
- delivery_timeline: {extracted.get("delivery_timeline","")}
- budget: {extracted.get("budget","")}

Missing details to ask for:
{missing_fields}

Output format:
- Subject line on first line starting with "Subject:"
- Blank line
- Email body
- End with: "Regards, Procurement Team"
""".strip()

    resp = client.responses.create(
        model="gpt-4o-mini",
        input=prompt,
        temperature=0.2,
    )

    return resp.output_text.strip()


def merge_fields(existing: dict, new_fields: dict) -> None:
    # fill blanks only, never overwrite existing filled values
    for f in REQUIRED_FIELDS:
        if not str(existing.get(f, "")).strip() and str(new_fields.get(f, "")).strip():
            existing[f] = new_fields[f]


def find_ticket_by_customer_email(email: str):
    email = (email or "").strip().lower()
    if not email:
        return None
    for t in TICKETS:
        if str(t.get("customer_email", "")).strip().lower() == email:
            return t
    return None


def refresh_ticket_state(ticket: dict) -> None:
    missing_list = compute_missing_list(ticket)
    ticket["missing"] = ", ".join(missing_list)

    # status logic
    ticket["status"] = "ready" if not missing_list else "waiting_on_customer"

    if missing_list:
        ticket["follow_up_message"] = generate_followup_message(ticket, missing_list)
    else:
        ticket["follow_up_message"] = ""


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/tickets")
def list_tickets():
    # optional server-side filter: /api/tickets?status=ready
    status = (request.args.get("status") or "").strip().lower()
    items = list(reversed(TICKETS))

    if status and status != "all":
        items = [t for t in items if str(t.get("status", "")).lower() == status]

    return jsonify(items)


@app.post("/api/tickets")
def create_ticket():
    global NEXT_ID

    data = request.get_json(silent=True) or {}
    raw_email = (data.get("raw_email") or "").strip()
    if not raw_email:
        return jsonify({"error": "raw_email is required"}), 400

    try:
        extracted = extract_with_openai(raw_email)
    except Exception as e:
        return jsonify({"error": f"OpenAI extraction failed: {str(e)}"}), 500

    missing_list = compute_missing_list(extracted)

    # Start as "new" always, then move to waiting/ready based on completeness
    status = "new"

    follow_up_message = ""
    if missing_list:
        status = "waiting_on_customer"
        try:
            follow_up_message = generate_followup_message(extracted, missing_list)
        except Exception as e:
            follow_up_message = f"(Follow-up generation failed: {str(e)})"
    else:
        status = "ready"

    ticket = {
        "id": NEXT_ID,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": status,
        "missing": ", ".join(missing_list),
        "follow_up_message": follow_up_message,
        **extracted,
    }

    NEXT_ID += 1
    TICKETS.append(ticket)
    return jsonify(ticket), 201


@app.post("/api/tickets/reply")
def handle_reply():
    data = request.get_json(silent=True) or {}
    raw_email = (data.get("raw_email") or "").strip()
    if not raw_email:
        return jsonify({"error": "raw_email is required"}), 400

    try:
        extracted_reply = extract_with_openai(raw_email)
    except Exception as e:
        return jsonify({"error": f"OpenAI extraction failed: {str(e)}"}), 500

    ticket = find_ticket_by_customer_email(extracted_reply.get("customer_email", ""))
    if not ticket:
        return jsonify({"error": "No matching ticket found for this customer_email"}), 404

    merge_fields(ticket, extracted_reply)
    refresh_ticket_state(ticket)

    return jsonify(ticket), 200


if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY not found (check .env)")
    app.run(debug=True)
