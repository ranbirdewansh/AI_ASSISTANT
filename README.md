# 🤖 AI Smart Personal Assistant

A Streamlit-based personal assistant powered by Google's Gemini AI API. This app helps you manage reminders, tasks, and get AI-powered assistance.

## Features

- ✨ AI-powered responses using Google Gemini
- 📝 Reminder management with natural language parsing
- 🗓️ Smart date/time handling
- 💾 Persistent reminder storage
- 🎯 Multi-purpose assistant capabilities

## Prerequisites

- Python 3.8 or higher
- Google Gemini API key

## Setup & Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/ranbirdewansh/AI_ASSISTANT.git
   cd AI_ASSISTANT
   ```

2. **Create a virtual environment** (optional but recommended)
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   # source venv/bin/activate  # On macOS/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up your Gemini API key**
   - Create a `.streamlit` folder if it doesn't exist
   - Create a `secrets.toml` file inside `.streamlit/`
   - Add your Gemini API key:
     ```toml
     GEMINI_API_KEY = "your-api-key-here"
     ```
   - Get your API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

5. **Run the app**
   ```bash
   streamlit run app.py
   ```

## Deployment on Streamlit Cloud

1. Push your code to GitHub
2. Go to [Streamlit Cloud](https://streamlit.io/cloud)
3. Deploy your app
4. In the app settings, add your Gemini API key as a secret:
   - Key: `GEMINI_API_KEY`
   - Value: Your actual API key

## Project Structure

```
AI_ASSISTANT/
├── app.py                 # Main Streamlit application
├── reminders.json         # Stored reminders data
├── requirements.txt       # Python dependencies
├── .gitignore            # Git ignore rules
└── .streamlit/
    └── secrets.toml      # API keys (not tracked by git)
```

## Dependencies

- **streamlit**: Web app framework
- **google-genai**: Google Gemini API client
- **dateparser**: Natural language date parsing
- **python-dateutil**: Date utilities

## Troubleshooting

### "google-genai is not installed"
This is expected if you haven't installed the package. Run:
```bash
pip install google-genai
```

### "GEMINI_API_KEY not found"
Make sure you have:
1. Created `.streamlit/secrets.toml` file
2. Added your API key with the correct key name

### ModuleNotFoundError for dateparser
Run: `pip install -r requirements.txt`

## License

MIT License - feel free to use this project as you wish!

## Author

ranbirdewansh
