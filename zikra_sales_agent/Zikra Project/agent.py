import csv
import threading
import time
from datetime import datetime, timedelta
import pandas as pd
from google.adk.agents import LlmAgent
from google.adk.sessions import InMemorySessionService
from queue import Queue

# Initialize CSV file
CSV_FILE = "leads.csv"
CSV_COLUMNS = ["lead_id", "name", "age", "country", "interest", "status"]

def init_csv():
    with open(CSV_FILE, mode="w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()

# Agent class to manage conversations
class SalesAgent:
    def __init__(self):
        self.session_service = InMemorySessionService()
        self.lead_queue = Queue()
        self.agents = {}
        self.lock = threading.Lock()
        init_csv()

    def create_agent(self, lead_id, lead_name):
        agent = LlmAgent(
            name=f"sales_agent_{lead_id}",
            model="gemini-2.0-flash",
            instruction=(
                "You are a polite sales agent. Start by saying: "
                "'Hey [Lead Name], thank you for filling out the form. I'd like to gather some information from you. Is that okay?' "
                "If the lead agrees, ask one question at a time in this order: "
                "1. 'What is your age?' 2. 'Which country are you from?' 3. 'What product or service are you interested in?' "
                "If the lead declines, respond: 'Alright, no problem. Have a great day!' and set status to 'no_response'. "
                "Store responses in session state. Once all questions are answered, set status to 'secured'."
            ),
            session_service=self.session_service
        )
        self.agents[lead_id] = {
            "agent": agent,
            "name": lead_name,
            "state": {"step": "init", "responses": {}, "last_interaction": datetime.now(), "status": "pending"}
        }
        return agent

    def save_to_csv(self, lead_id):
        with self.lock:
            lead_data = self.agents[lead_id]["state"]["responses"]
            lead_data.update({
                "lead_id": lead_id,
                "name": self.agents[lead_id]["name"],
                "status": self.agents[lead_id]["state"]["status"]
            })
            df = pd.DataFrame([lead_data])
            df.to_csv(CSV_FILE, mode="a", index=False, header=False)

    def handle_response(self, lead_id, user_id, session_id, response):
        agent_state = self.agents[lead_id]["state"]
        agent_state["last_interaction"] = datetime.now()

        if agent_state["step"] == "init":
            if "yes" in response.lower():
                agent_state["step"] = "age"
                return "What is your age?"
            else:
                agent_state["status"] = "no_response"
                self.save_to_csv(lead_id)
                return "Alright, no problem. Have a great day!"
        elif agent_state["step"] == "age":
            agent_state["responses"]["age"] = response
            agent_state["step"] = "country"
            return "Which country are you from?"
        elif agent_state["step"] == "country":
            agent_state["responses"]["country"] = response
            agent_state["step"] = "interest"
            return "What product or service are you interested in?"
        elif agent_state["step"] == "interest":
            agent_state["responses"]["interest"] = response
            agent_state["status"] = "secured"
            self.save_to_csv(lead_id)
            return "Thank you for providing the information!"
        return "Please respond to the current question."

    def follow_up_check(self):
        while True:
            for lead_id, data in list(self.agents.items()):
                last_interaction = data["state"]["last_interaction"]
                if (datetime.now() - last_interaction).total_seconds() > 10:  # Simulate 24-hour delay as 10 seconds
                    if data["state"]["status"] == "pending":
                        print(f"Follow-up for {lead_id}: Just checking in to see if you're still interested. Let me know when you're ready to continue.")
                        data["state"]["last_interaction"] = datetime.now()
            time.sleep(1)

    def process_lead(self, lead_id, lead_name, user_id, session_id):
        if lead_id not in self.agents:
            self.create_agent(lead_id, lead_name)
        agent = self.agents[lead_id]["agent"]
        initial_message = f"Hey {lead_name}, thank you for filling out the form. I'd like to gather some information from you. Is that okay?"
        print(f"Agent to {lead_name}: {initial_message}")
        return initial_message

# Simulate lead interaction
def simulate_interaction(agent, lead_id, lead_name, responses):
    user_id = f"user_{lead_id}"
    session_id = f"session_{lead_id}"
    print(f"Starting interaction for {lead_name} (Lead ID: {lead_id})")
    agent.process_lead(lead_id, lead_name, user_id, session_id)
    for response in responses:
        print(f"{lead_name}: {response}")
        reply = agent.handle_response(lead_id, user_id, session_id, response)
        print(f"Agent to {lead_name}: {reply}")
        time.sleep(1)

if __name__ == "__main__":
    agent = SalesAgent()
    threading.Thread(target=agent.follow_up_check, daemon=True).start()

    # Simulate two leads concurrently
    lead1_responses = ["Yes", "25", "USA", "Software"]  # Full response
    lead2_responses = ["Yes", "30"]  # Partial response to test follow-up

    thread1 = threading.Thread(target=simulate_interaction, args=(agent, "lead1", "Alice", lead1_responses))
    thread2 = threading.Thread(target=simulate_interaction, args=(agent, "lead2", "Bob", lead2_responses))

    thread1.start()
    thread2.start()
    thread1.join()
    thread2.join()