# Meet2Sheet - Automated Meeting Transcript Processing

A complete system that processes meeting transcripts (VTT files), extracts task summaries using AI, and automatically logs time entries to Zoho People.

## 🏗️ Architecture

```
meet2sheet-complete/
├── flask-api/          # Python Flask API for transcript processing
├── orchestrator/       # Node.js service for Zoho integration
└── README.md          # This file
```

## 🚀 Features

- **VTT Transcript Processing**: Parse and clean meeting transcripts
- **AI-Powered Summarization**: Extract completed tasks using Groq API (OpenAI GPT-OSS-20B)
- **Zoho People Integration**: Automatically create time log entries
- **Frontend APIs**: CORS-enabled endpoints for UI integration
- **Speaker Recognition**: Extract and organize conversations by speaker

## 📋 Prerequisites

- **Python 3.9+** (for Flask API)
- **Node.js 16+** (for orchestrator)
- **Groq API Key** (for AI summarization)
- **Zoho People Account** with API access

## 🛠️ Installation & Setup

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd meet2sheet-complete
```

### 2. Flask API Setup

```bash
cd flask-api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

### 3. Orchestrator Setup

```bash
cd ../orchestrator

# Install dependencies
npm install

# Create .env file
cp .env.example .env
# Edit .env and add your Zoho credentials
```

### 4. Environment Configuration

#### Flask API (.env)
```env
GROQ_API_KEY=your_groq_api_key_here
```

#### Orchestrator (.env)
```env
ZOHO_CLIENT_ID=your_zoho_client_id
ZOHO_CLIENT_SECRET=your_zoho_client_secret
ZOHO_REFRESH_TOKEN=your_zoho_refresh_token
ZOHO_ORG_ID=your_zoho_org_id
```

## 🚀 Running the Application

### Start Flask API (Terminal 1)
```bash
cd flask-api
source venv/bin/activate
python app.py
```
Flask API will run on `http://localhost:5000`

### Test the Setup (Terminal 2)
```bash
cd orchestrator
node orchestrator.js /path/to/your/transcript.vtt
```

## 📡 API Endpoints

### Flask API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/api/view-transcript` | POST | View transcript with speakers and timestamps |
| `/api/process-transcript` | POST | Execute full workflow (Flask → Orchestrator → Zoho) |
| `/api/transcript-info` | POST | Get basic transcript file information |
| `/process-transcript` | POST | Process VTT file and return cleaned text |
| `/generate-summaries` | POST | Generate task summaries from transcript |
| `/process-and-summarize` | POST | Combined processing and summarization |

### Usage Examples

#### View Transcript
```bash
curl -X POST http://localhost:5000/api/view-transcript \
  -H "Content-Type: application/json" \
  -d '{"file_path": "/path/to/transcript.vtt"}'
```

#### Process Full Workflow
```bash
curl -X POST http://localhost:5000/api/process-transcript \
  -H "Content-Type: application/json" \
  -d '{"file_path": "/path/to/transcript.vtt"}'
```

## 🗂️ File Structure

```
flask-api/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
└── transcript_2025-08-14.vtt  # Sample transcript

orchestrator/
├── orchestrator.js       # Main Node.js orchestrator
├── package.json         # Node.js dependencies
├── .env.example         # Environment template
└── src/                 # Additional modules (if any)
```

## 🔧 Configuration

### Zoho People API Setup

1. **Create Zoho App**: Go to [Zoho Developer Console](https://api-console.zoho.com/)
2. **Get Credentials**: Note Client ID, Client Secret
3. **Generate Refresh Token**: Use OAuth flow to get refresh token
4. **Find Org ID**: Available in Zoho People settings

### Groq API Setup

1. **Sign up**: Visit [Groq](https://groq.com/)
2. **Get API Key**: Generate in your dashboard
3. **Add to .env**: Set `GROQ_API_KEY` in flask-api/.env

## 🔄 Workflow

1. **Upload VTT File**: Meeting transcript in VTT format
2. **Process Transcript**: Flask API cleans and parses speakers
3. **AI Summarization**: Groq extracts completed tasks per speaker
4. **Zoho Integration**: Orchestrator creates time log entries
5. **Return Results**: Success confirmation with created IDs

## 🎯 Sample Transcript Format

```vtt
WEBVTT

00:00:00.000 --> 00:00:04.000
<v PiriyaKumar Chandrasekaran> Good morning, everyone. Let's start our daily scrum.

00:00:04.000 --> 00:00:08.000
<v Uma Mahesh Padamati> Yesterday I completed the API integration for the dashboard.
```

## 🐛 Troubleshooting

### Common Issues

1. **"No user parameter specified"**: Check Zoho API parameter mapping
2. **Groq API errors**: Verify API key and rate limits
3. **File not found**: Ensure absolute paths to VTT files
4. **OAuth token expired**: Regenerate Zoho refresh token

### Debug Mode

Run Flask in debug mode:
```bash
export FLASK_ENV=development
python app.py
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
- Create GitHub issues for bugs
- Check existing issues before creating new ones
- Provide sample VTT files for reproduction

---

Built with ❤️ using Flask, Node.js, Groq AI, and Zoho APIs
