import pytest
import os
import time
from datetime import datetime, timedelta
from sales_agent import SalesAgent, LeadData

@pytest.fixture
def agent():
    """Create a fresh agent instance for each test."""
    agent = SalesAgent()
    yield agent
    agent.cleanup()
    if os.path.exists("leads.csv"):
        os.remove("leads.csv")

def test_lead_creation(agent):
    """Test creating a new lead."""
    lead_id = agent.start_conversation("Test User")
    assert lead_id in agent.leads
    assert agent.leads[lead_id].name == "Test User"
    assert agent.leads[lead_id].status == "initiated"

def test_consent_handling(agent):
    """Test handling lead consent."""
    lead_id = agent.start_conversation("Test User")
    
    result = agent.handle_response(lead_id, "yes")
    assert result["status"] == "success"
    assert "What is your age?" in result["message"]
    
    lead_id = agent.start_conversation("Test User 2")
    result = agent.handle_response(lead_id, "no")
    assert result["status"] == "success"
    assert "Alright, no problem" in result["message"]
    assert agent.leads[lead_id].status == "no_response"

def test_age_validation(agent):
    """Test age input validation."""
    lead_id = agent.start_conversation("Test User")
    agent.handle_response(lead_id, "yes")
    
    result = agent.handle_response(lead_id, "25")
    assert result["status"] == "success"
    assert "Which country" in result["message"]
    
    lead_id = agent.start_conversation("Test User 2")
    agent.handle_response(lead_id, "yes")
    result = agent.handle_response(lead_id, "invalid")
    assert "Please enter a valid number" in result["message"]

def test_conversation_flow(agent):
    """Test complete conversation flow."""
    lead_id = agent.start_conversation("Test User")
    
    agent.handle_response(lead_id, "yes")
    agent.handle_response(lead_id, "25")
    agent.handle_response(lead_id, "USA")
    result = agent.handle_response(lead_id, "Software")
    
    assert result["status"] == "success"
    assert "Thank you" in result["message"]
    assert agent.leads[lead_id].status == "secured"

def test_follow_up_mechanism(agent):
    """Test follow-up mechanism."""
    lead_id = agent.start_conversation("Test User")
    lead = agent.leads[lead_id]
    
    lead.last_interaction = datetime.now() - timedelta(seconds=15)
    agent.follow_up_queue.put(lead_id)
    time.sleep(2)  # Increased wait time for thread processing
    
    assert lead.follow_up_sent
    assert lead.status == "no_response"

def test_csv_storage(agent):
    """Test CSV file storage."""
    lead_id = agent.start_conversation("Test User")
    
    agent.handle_response(lead_id, "yes")
    agent.handle_response(lead_id, "25")
    agent.handle_response(lead_id, "USA")
    agent.handle_response(lead_id, "Software")
    
    assert os.path.exists("leads.csv")
    with open("leads.csv", "r") as f:
        content = f.read()
        assert "Test User" in content
        assert "25" in content
        assert "USA" in content
        assert "Software" in content
        assert "secured" in content

def test_concurrent_conversations(agent):
    """Test handling multiple conversations."""
    lead_ids = [agent.start_conversation(f"Test User {i}") for i in range(3)]
    
    for lead_id in lead_ids:
        agent.handle_response(lead_id, "yes")
    
    for i, lead_id in enumerate(lead_ids):
        assert agent.leads[lead_id].current_question == "age"
        assert agent.leads[lead_id].name == f"Test User {i}"