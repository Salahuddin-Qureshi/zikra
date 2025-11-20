# Sales Agent with Google ADK

A multi-threaded conversational sales agent built using Python that handles multiple lead interactions concurrently, collects information through a step-by-step conversational flow, and follows up with unresponsive leads.

## Features

- Multi-threaded conversation handling
- Lead information collection (age, country, interest)
- Automatic follow-up system for unresponsive leads
- CSV data persistence
- Thread-safe operations
- Comprehensive logging
- Google ADK integration for AI-powered responses

## Requirements

- Python 3.7+
- Google Cloud account with Vertex AI API enabled
- Required packages:
  - uuid
  - datetime
  - logging
  - csv
  - threading
  - queue
  - google-cloud-aiplatform
  - vertexai
  - python-dotenv

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd <repository-name>
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up Google Cloud:
   - Create a project in Google Cloud Console
   - Enable Vertex AI API
   - Create a service account and download credentials
   - Set up environment variables:
     ```bash
     # Copy the example env file
     cp .env.example .env
     
     # Edit .env with your settings
     GOOGLE_CLOUD_PROJECT=your-project-id
     GOOGLE_CLOUD_LOCATION=us-central1
     GOOGLE_APPLICATION_CREDENTIALS=path/to/your/credentials.json
     ```

## Usage

1. Run the sales agent:
```bash
python sales_agent.py
```

2. Enter the lead's name when prompted.

3. Follow the conversation flow:
   - The agent will ask for consent to collect information
   - If consented, it will collect:
     - Age
     - Country
     - Product/Service interest
   - If not consented, the conversation will end

4. The agent will automatically follow up if no response is received within 24 hours.

## Simulation

To test the agent's functionality without waiting 24 hours, use the simulation script:

```bash
python simulate_followup.py
```

The simulation script demonstrates:
- Multiple concurrent conversations
- Different response patterns
- Follow-up mechanism
- Error handling

The simulation includes three scenarios:
1. Complete conversation (John)
2. Partial conversation with delay (Sarah)
3. Unresponsive lead (Mike)

## Data Storage

All lead information is stored in `leads.csv` with the following columns:
- lead_id: Unique identifier for each lead
- name: Lead's name
- age: Lead's age
- country: Lead's country
- interest: Product/service of interest
- status: Current status (initiated, secured, no_response)
- last_interaction: Timestamp of last interaction

## Design Decisions

1. **Multi-threading Implementation**
   - Each lead conversation runs in its own thread
   - Thread-safe operations using locks
   - Background worker for follow-up checks

2. **State Management**
   - LeadData class for maintaining conversation state
   - CSV file for persistent storage
   - In-memory dictionary for active conversations

3. **Follow-up System**
   - Queue-based follow-up mechanism
   - 24-hour timeout for unresponsive leads
   - Automatic follow-up message generation

4. **Error Handling**
   - Comprehensive logging
   - Graceful error recovery
   - Resource cleanup on exit

5. **Google ADK Integration**
   - AI-powered responses using Gemini Pro
   - Fallback to basic responses if ADK is unavailable
   - Environment-based configuration

## Testing

To test the agent:

1. Run the script and enter a lead name
2. Test different response scenarios:
   - Consent/No consent
   - Valid/Invalid age inputs
   - Country and interest responses
3. Use the simulation script to test follow-up functionality

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Author

Salahuddin Qureshi

## Acknowledgments

- Google ADK for agent development framework
- Python threading library for concurrent operations 