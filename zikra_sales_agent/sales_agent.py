import uuid
import os
import csv
import logging
import threading
import time
from queue import Queue
from datetime import datetime, timedelta
from typing import Dict
from google.cloud import dialogflow_v2 as dialogflow
import requests

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Google Cloud setup
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "credentials.json"
PROJECT_ID = "zikra-sales-agent"

# File setup
CSV_FILE = "leads.csv"
CSV_HEADERS = ["lead_id", "name", "age", "country", "interest", "status", "last_interaction"]

# Follow-up settings (10 seconds for simulation)
FOLLOW_UP_SECONDS = 10

def init_csv():
    """Initialize CSV file."""
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADERS)
        logger.info(f"Created CSV file at: {CSV_FILE}")

class LeadData:
    def __init__(self, lead_id, name):
        self.lead_id = lead_id
        self.name = name
        self.age = None
        self.country = None
        self.interest = None
        self.status = "initiated"
        self.current_question = "consent"
        self.last_interaction = datetime.now()
        self.follow_up_sent = False

    def save_to_csv(self):
        """Save lead data to CSV file."""
        try:
            rows = []
            if os.path.exists(CSV_FILE):
                with open(CSV_FILE, 'r', newline='') as f:
                    reader = csv.reader(f)
                    rows = list(reader)
            
            new_row = [
                self.lead_id, self.name, self.age, self.country,
                self.interest, self.status, self.last_interaction.isoformat()
            ]
            
            found = False
            for i, row in enumerate(rows):
                if row and row[0] == self.lead_id:
                    rows[i] = new_row
                    found = True
                    break
            if not found:
                rows.append(new_row)
            
            with open(CSV_FILE, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerows(rows)
            
            logger.info(f"Saved lead data for {self.name}")
        except Exception as e:
            logger.error(f"Error saving to CSV: {str(e)}")

class SalesAgent:
    def __init__(self):
        self.leads: Dict[str, LeadData] = {}
        self.lead_locks: Dict[str, threading.Lock] = {}
        self.follow_up_queue = Queue()
        self.follow_up_thread = threading.Thread(target=self._follow_up_worker, daemon=True)
        self.follow_up_thread.start()
        self.session_client = dialogflow.SessionsClient()
        init_csv()
        self.setup_dialogflow_intents()

    def setup_dialogflow_intents(self):
        """Set up Dialogflow intents."""
        intents_client = dialogflow.IntentsClient()
        parent = dialogflow.AgentsClient.agent_path(PROJECT_ID)
        intents = [
            {
                "display_name": "consent_yes",
                "training_phrases": ["yes", "okay", "sure", "y", "ok"],
                "message_texts": ["What is your age?"]
            },
            {
                "display_name": "consent_no",
                "training_phrases": ["no", "not interested", "n"],
                "message_texts": ["Alright, no problem. Have a great day!"]
            },
            {
                "display_name": "provide_age",
                "training_phrases": ["I'm {age}", "My age is {age}", "{age}"],
                "message_texts": ["Which country are you from?"]
            },
            {
                "display_name": "provide_country",
                "training_phrases": ["I'm from {country}", "Country is {country}", "{country}"],
                "message_texts": ["What product or service are you interested in?"]
            },
            {
                "display_name": "provide_interest",
                "training_phrases": ["Interested in {interest}", "{interest}"],
                "message_texts": ["Thank you for providing the information! We'll be in touch soon."]
            }
        ]
        for intent in intents:
            try:
                training_phrases_parts = [
                    dialogflow.Intent.TrainingPhrase(parts=[
                        dialogflow.Intent.TrainingPhrase.Part(text=phrase)
                    ]) for phrase in intent["training_phrases"]
                ]
                message = dialogflow.Intent.Message(
                    text=dialogflow.Intent.Message.Text(text=intent["message_texts"])
                )
                intent_obj = dialogflow.Intent(
                    display_name=intent["display_name"],
                    training_phrases=training_phrases_parts,
                    messages=[message]
                )
                intents_client.create_intent(parent=parent, intent=intent_obj)
                logger.info(f"Created intent: {intent['display_name']}")
            except Exception as e:
                logger.warning(f"Intent {intent['display_name']} already exists or error: {str(e)}")

    def detect_intent(self, session_id, text):
        """Detect intent from user text using Dialogflow."""
        session = self.session_client.session_path(PROJECT_ID, session_id)
        text_input = dialogflow.TextInput(text=text, language_code="en")
        query_input = dialogflow.QueryInput(text=text_input)
        try:
            response = self.session_client.detect_intent(
                request={"session": session, "query_input": query_input}
            )
            return response.query_result
        except Exception as e:
            logger.error(f"Dialogflow error: {str(e)}")
            return None

    def _follow_up_worker(self):
        """Background thread to handle follow-ups."""
        while True:
            lead_id = self.follow_up_queue.get()
            if lead_id is None:
                break
            
            lead = self.leads.get(lead_id)
            if lead and not lead.follow_up_sent:
                time_since_last = datetime.now() - lead.last_interaction
                if time_since_last > timedelta(seconds=FOLLOW_UP_SECONDS):
                    logger.info(f"Following up with lead {lead.name}")
                    print(f"\n[FOLLOW-UP] Hey {lead.name}, just checking in to see if you're still interested. Let me know when you're ready to continue.")
                    lead.follow_up_sent = True
                    lead.status = "no_response"
                    lead.save_to_csv()
                else:
                    self.follow_up_queue.put(lead_id)
                    time.sleep(1)
            self.follow_up_queue.task_done()

    def start_conversation(self, lead_name):
        """Start a new conversation with a lead."""
        lead_id = str(uuid.uuid4())
        lead = LeadData(lead_id, lead_name)
        self.leads[lead_id] = lead
        self.lead_locks[lead_id] = threading.Lock()
        lead.save_to_csv()
        self.follow_up_queue.put(lead_id)
        message = f"Hey {lead_name}, thank you for filling out the form. I'd like to gather some information from you. Is that okay?"
        print(f"\n{message}")
        return lead_id

    def handle_response(self, lead_id: str, response: str) -> dict:
        """Handle lead responses and update state."""
        lead = self.leads.get(lead_id)
        if not lead:
            return {"status": "error", "message": "Lead not found"}

        with self.lead_locks[lead_id]:
            lead.last_interaction = datetime.now()
            lead.follow_up_sent = False

            df_response = self.detect_intent(lead_id, response)
            if not df_response:
                return {"status": "error", "message": "Failed to process response"}

            intent = df_response.intent.display_name
            fulfillment_text = df_response.fulfillment_text

            if intent == "consent_yes":
                lead.current_question = "age"
                lead.save_to_csv()
                return {"status": "success", "message": fulfillment_text}
            elif intent == "consent_no":
                lead.status = "no_response"
                lead.save_to_csv()
                return {"status": "success", "message": fulfillment_text}
            elif intent == "provide_age":
                try:
                    age = int(response)
                    if age < 0 or age > 120:
                        return {"status": "success", "message": "Please enter a valid age between 0 and 120."}
                    lead.age = str(age)
                    lead.current_question = "country"
                    lead.save_to_csv()
                    return {"status": "success", "message": fulfillment_text}
                except ValueError:
                    return {"status": "success", "message": "Please enter a valid number for your age."}
            elif intent == "provide_country":
                lead.country = response
                lead.current_question = "interest"
                lead.save_to_csv()
                return {"status": "success", "message": fulfillment_text}
            elif intent == "provide_interest":
                lead.interest = response
                lead.status = "secured"
                lead.save_to_csv()
                return {"status": "success", "message": fulfillment_text}
            return {"status": "error", "message": "Invalid response"}

    def cleanup(self):
        """Cleanup resources before shutdown."""
        self.follow_up_queue.put(None)
        self.follow_up_thread.join(timeout=1)

def trigger_lead_via_api(name):
    """Trigger lead via Flask API."""
    response = requests.post("http://localhost:5000/lead", json={"name": name})
    print(response.json())
    return response.json().get("lead_id")

def simulate_lead(agent, name, responses, delay=0):
    """Simulate a lead conversation with optional delay."""
    time.sleep(delay)
    lead_id = agent.start_conversation(name)
    print(f"\nStarted conversation with {name} (Lead ID: {lead_id})")
    
    for response in responses:
        time.sleep(1)
        result = agent.handle_response(lead_id, response)
        print(f"\n{name}'s response: {response}")
        print(f"Agent: {result['message']}")
    
    return lead_id

def main():
    """Run simulation with multiple leads."""
    agent = SalesAgent()
    
    try:
        # Simulate via direct agent
        lead1_id = simulate_lead(
            agent, "John", ["yes", "25", "USA", "Software"]
        )
        
        lead2_id = simulate_lead(
            agent, "Sarah", ["yes", "30"], delay=2
        )
        
        lead3_id = simulate_lead(
            agent, "Mike", ["yes"], delay=4
        )
        
        # Simulate via API
        lead4_id = trigger_lead_via_api("Alice")
        
        print("\nSimulation running. Waiting for follow-ups...")
        time.sleep(15)  # Wait for follow-ups
        
    finally:
        agent.cleanup()

if __name__ == "__main__":
    main()