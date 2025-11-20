from flask import Flask, request
from sales_agent import SalesAgent

app = Flask(__name__)
agent = SalesAgent()

@app.route("/lead", methods=["POST"])
def trigger_lead():
    try:
        data = request.json
        lead_name = data.get("name", "Unknown")
        lead_id = agent.start_conversation(lead_name)
        return {"lead_id": lead_id, "message": f"Conversation started for {lead_name}"}
    except Exception as e:
        return {"error": str(e)}, 500

if __name__ == "__main__":
    app.run(port=5000, debug=True)