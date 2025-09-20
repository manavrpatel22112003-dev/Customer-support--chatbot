# Customer Care Chatbot

A multi-intent customer support chatbot with step-by-step entity collection, ticket creation, and analytics dashboard.

## Features

- **Intent Detection:** Automatically classifies user queries (account, billing, technical, service, subscription, refund, feedback, complaints, password reset, urgent).
- **Entity Extraction:** Collects required info (name, account number, invoice, error code, etc.) per intent.
- **Multi-turn Conversation:** Asks only for missing info, one question at a time.
- **Ticket Creation:** Stores support tickets in a database.

## 📁 File Structure

```text
customer_care_chatbot/
│
├── .env
├── db.py
├── app.py
├── requirements.txt
├── train/
    ├── data/
        ├── train.csv
        ├── test.csv
    ├── model.py
    ├── train.py
├── static/
    ├── index.html
└── README.md
```


## Setup

## 1. Clone the Repository

```bash
git clone https://github.com/manavpatelin/Customer-support--chatbot.git
cd customer_care_chatbot
```


## 2. Set Up the Python Environment

```bash
python -m venv venv
venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```

## 3. Set Up the Database

add db config in .env file

## 4. Run the Application

```bash
python app.py
```