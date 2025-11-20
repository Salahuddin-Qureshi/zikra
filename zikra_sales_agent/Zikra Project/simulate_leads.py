from agent import SalesAgent
import threading

def simulate_form_submission(agent, lead_id, lead_name):
    user_id = f"user_{lead_id}"
    session_id = f"session_{lead_id}"
    print(f"Simulating form submission for {lead_name} (Lead ID: {lead_id})")
    agent.process_lead(lead_id, lead_name, user_id, session_id)

if __name__ == "__main__":
    agent = SalesAgent()
    threading.Thread(target=agent.follow_up_check, daemon=True).start()

    # Simulate multiple leads
    leads = [
        ("lead1", "Alice"),
        ("lead2", "Bob"),
        ("lead3", "Charlie")
    ]

    threads = []
    for lead_id, lead_name in leads:
        thread = threading.Thread(target=simulate_form_submission, args=(agent, lead_id, lead_name))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()