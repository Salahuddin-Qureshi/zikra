import time
from sales_agent import SalesAgent
import threading

def simulate_lead(agent, name, responses, delay=0):
    """Simulate a lead conversation with optional delay."""
    time.sleep(delay)  # Initial delay before starting conversation
    
    # Start conversation
    lead_id = agent.start_conversation(name)
    print(f"\nStarted conversation with {name}")
    
    # Simulate responses
    for response in responses:
        time.sleep(1)  # Small delay between responses
        result = agent.handle_response(lead_id, response)
        print(f"\n{name}'s response: {response}")
        print(f"Agent: {result['message']}")
    
    return lead_id

def main():
    """Run simulation with multiple leads."""
    agent = SalesAgent()
    
    try:
        # Simulate first lead
        lead1_id = simulate_lead(
            agent,
            "John",
            ["yes", "25", "USA", "Software"]
        )
        
        # Simulate second lead with delay
        lead2_id = simulate_lead(
            agent,
            "Sarah",
            ["yes", "30"],
            delay=2
        )
        
        # Simulate third lead who doesn't respond
        lead3_id = simulate_lead(
            agent,
            "Mike",
            ["yes"],
            delay=4
        )
        
        print("\nSimulation started. Press Ctrl+C to stop.")
        
        # Keep the main thread alive to see follow-ups
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping simulation...")
    finally:
        agent.cleanup()

if __name__ == "__main__":
    main() 