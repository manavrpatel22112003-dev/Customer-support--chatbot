## Import Libraries
from flask import Flask, request, jsonify, send_from_directory
import joblib
import re
from db import init_db, create_ticket, get_all_tickets  # Postgres DB


# Initialize DB
init_db()

# Model paths
MODEL_PATH = "models/models.joblib"
VECT_PATH = "models/vectorizer.joblib"

# Load model and vectorizer
clf = joblib.load(MODEL_PATH)
vect = joblib.load(VECT_PATH)

##Flask app
app = Flask(__name__, static_folder="static", static_url_path="/static")

# --- Entity extraction ---
def extract_entities(utterance):
    entities = {}
    # Simple name extraction (improve as needed)
    if "name is" in utterance.lower():
        entities["name"] = utterance.split("name is")[-1].strip().split()[0]
    elif len(utterance.split()) == 1 and utterance.isalpha():
        # If user just types their name
        entities["name"] = utterance.strip()
    # Account number extraction (e.g., ACC12345 or just numbers)
    acc_match = re.search(r'(ACC\d+|\d{5,})', utterance, re.IGNORECASE)
    if acc_match:
        entities["account_number"] = acc_match.group(0)
    # Invoice number extraction (e.g., INV12345 or just numbers)
    inv_match = re.search(r'(INV\d+|\d{5,})', utterance, re.IGNORECASE)
    if inv_match:
        entities["invoice_number"] = inv_match.group(0)
    # Error code extraction (e.g., ERR123 or just numbers)
    err_match = re.search(r'(ERR\d+|\d{3,})', utterance, re.IGNORECASE)
    if err_match:
        entities["error_code"] = err_match.group(0)
    return entities


# --- Intent-specific responses with entity guidance ---
## Intial ans When user type problem it first reply this
INTENT_RESPONSES = {
    "account_issue": "I see you’re facing account issues. Could you share your account number?",
    "billing_issue": "I see a billing issue. Please provide your account number and invoice ID.",
    "technical_support": "Thanks for reporting this. Could you provide the error code or screenshot?",
    "service_outage": "We are investigating a possible outage. Can you confirm your account number?",
    "subscription_change": "Do you want to upgrade, downgrade, or cancel your plan? Please share your account number.",
    "refund_request": "I understand you want a refund. Please provide your invoice ID and account number.",
    "feedback": "Thanks for your feedback! Could you please tell me your name?",
    "complaint": "I'm really sorry for the trouble. Can you share your account number so I can escalate this?",
    "password_reset": "I can help reset your password. Could you share your registered email or account number?",
    "escalate_urgent": "This seems urgent. I will escalate this immediately. Please provide your account number."
}


# --- Chat API ---
# Add this global dictionary for session storage
user_sessions = {}

## this is flow of questons asked by bot
INTENT_FLOW = {
    "account_issue": ["name", "account_number"],
    "billing_issue": ["name", "account_number", "invoice_number"],
    "technical_issue": ["name", "account_number", "error_code"],
    "service_request": ["name"],
    "subscription_issue": ["name", "account_number", "invoice_number"],
    "refund_request": ["name", "account_number", "invoice_number"],
    "feedback": ["name"],
    "complaints": ["name", "account_number"],
    "password_reset": ["name", "account_number"],
    "urgent_issue": ["name", "account_number"]
}

## Questions that are asked by bot
QUESTION_TEXT = {
    "name": "Could you please tell me your name?",
    "account_number": "What is your account number?",
    "invoice_number": "Can you provide your invoice number?",
    "error_code": "Please provide the error code you received."
}

## final ans when user filled all questions
INTENT_RESPONSES = {
    "account_issue": "Thank you, {name}. Your account issue for account number {account_number} has been recorded. Our team will get back to you shortly.",
    "billing_issue": "Thanks, {name}. We have logged your billing query for account {account_number} and invoice {invoice_number}. Our billing team will contact you soon.",
    "technical_issue": "Hello {name}, we have received your technical issue for account {account_number} with error code {error_code}. Our technical team will resolve it as soon as possible.",
    "service_request": "Thank you, {name}. Your service request has been submitted. We’ll update you once it is processed.",
    "subscription_issue": "Hi {name}, your subscription query for account {account_number} and invoice {invoice_number} has been recorded. Our team will follow up with you shortly.",
    "refund_request": "Hello {name}, your refund request for account {account_number} and invoice {invoice_number} has been submitted. You will receive confirmation soon.",
    "feedback": "Thank you, {name}, for your feedback. We truly appreciate your input.",
    "complaints": "Hi {name}, your complaint for account {account_number} has been recorded. Our support team will investigate and get back to you.",
    "password_reset": "Thank you, {name}. A password reset request has been initiated for account {account_number}. Please check your registered email or phone for instructions.",
    "urgent_issue": "Hello {name}, your urgent request for account {account_number} has been received. Our team will prioritize it immediately."
}

## app route
@app.route("/support_chat", methods=["POST"])
def support_chat():
    data = request.json  ## get data from frontend
    user_id = data.get("user_id", "default") ##Create a unique user session id
    utterance = data.get("utterance", "").strip() ## get user problem
    session = user_sessions.setdefault(user_id, {"answers": {}, "intent": None, "current_flow": None}) ##use for know there are user convertion start or not

    # Greeting detection
    greetings = ["hi", "hello", "hey", "good morning", "good afternoon", "good evening"]
    if utterance.lower() in greetings:
        reply = "Hello 👋! How can I help you today?"
        return jsonify({
            "reply": reply,
            "intent": "greeting",
            "entities": {}
        })

    # Detect intent and extract entities on first message
    if not session["intent"]:
        ''' Predict a intent from user problem '''
        X = vect.transform([utterance])
        intent = clf.predict(X)[0]
        session["intent"] = intent
        session["current_flow"] = INTENT_FLOW.get(intent, []) ## after intent find that are fetch which flow that bot use 
        session["answers"] = {} ##for wvery new session reset answers

    # Extract entities from current message
    entities = extract_entities(utterance)
    session["answers"].update(entities)

    # Find which required fields are still missing
    missing_fields = [field for field in session["current_flow"] if field not in session["answers"] or not session["answers"][field]]

    if missing_fields:
        # Ask for the next missing field only (step-by-step)
        next_field = missing_fields[0]
        reply = QUESTION_TEXT[next_field]
    else:
        # All info collected, send final response
        reply = INTENT_RESPONSES.get(session["intent"], "Thank you! Your request has been received and will be processed.").format(**session["answers"])
        # Optionally, clear session for new conversation
        user_sessions[user_id] = {"answers": {}, "intent": None, "current_flow": None}

    return jsonify({
        "reply": reply,
        "intent": session["intent"],
        "entities": session["answers"]
    })
    session_id = data.get("session_id", "default")  # Use a session_id from frontend, or "default"
    utterance = data.get("utterance", "").strip()

    # Initialize session if new
    if session_id not in user_sessions:
        user_sessions[session_id] = {"stage": "problem", "answers": {}}

    session = user_sessions[session_id]
    stage = session["stage"]
    answers = session["answers"]

    # STAGE 1: Predict intent from the user's problem description
    if stage == "problem":
        X = vect.transform([utterance])
        intent = clf.predict(X)[0]
        proba = max(clf.predict_proba(X)[0])
        entities = extract_entities(utterance)

        answers["intent"] = intent
        answers["utterance"] = utterance
        answers["entities"] = entities
        answers["problem"] = utterance

        # Decide the conversation flow based on the intent
        current_flow = INTENT_FLOW.get(intent, ["name"])
        answers["current_flow"] = current_flow
        session["stage"] = current_flow[0]

        reply_template = INTENT_RESPONSES.get(intent, "Thanks — we'll look into this.")
        first_question = QUESTION_TEXT.get(session["stage"], "")

        return jsonify({
            "reply": f"{reply_template} {first_question}",
            "intent": intent,
            "confidence": float(proba),
            "entities": entities
        })

    # SUBSEQUENT STAGES: Collect data based on the defined flow
    current_flow = answers.get("current_flow", [])
    if stage in current_flow:
        # Save the user's answer for this stage
        answers[stage] = utterance.strip() or "Not provided"

        # Check if there's a next stage
        current_index = current_flow.index(stage)
        next_index = current_index + 1

        if next_index < len(current_flow):
            # Move to the next stage and ask the next question
            next_stage = current_flow[next_index]
            session["stage"] = next_stage

            # If already answered, skip to next unanswered
            while next_stage in answers and next_index < len(current_flow) - 1:
                next_index += 1
                next_stage = current_flow[next_index]
                session["stage"] = next_stage

            # If still unanswered, ask
            if next_stage not in answers:
                next_question = QUESTION_TEXT.get(next_stage, "")
                return jsonify({
                    "reply": next_question,
                    "entities": answers
                })
            else:
                # All answered, move to done
                session["stage"] = "done"

        if session["stage"] == "done":
            ticket_number = create_ticket(
                name=answers.get("name", "Unknown"),
                intent=answers.get("intent"),
                utterance=answers.get("utterance"),
                problem=answers.get("problem"),
                entities=answers.get("entities"),
                urgent=(answers.get("intent") in ["complaint", "escalate_urgent", "service_outage"])
            )
            return jsonify({
                "reply": f"Thank you! All details received. Your ticket number is: {ticket_number}",
                "entities": answers,
                "ticket_number": ticket_number
            })

    # If session is done, just acknowledge
    if stage == "done":
        return jsonify({
            "reply": "Your request has already been submitted. If you have another issue, please start a new chat.",
            "entities": answers
        })


# --- List tickets ---
@app.route("/tickets", methods=["GET"])
def list_tickets():
    tickets = get_all_tickets()
    return jsonify(tickets)


# --- Serve static index page ---
@app.route("/", methods=["GET"])
def index():
    return send_from_directory("static", "index.html")


if __name__ == "__main__":
    app.run(debug=True)

